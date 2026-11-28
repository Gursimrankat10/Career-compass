import json
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from careers import (
    CAREERS,
    DIMENSION_LABELS,
    QUESTIONS,
    daily_tasks_for_career,
    tasks_for_career,
    video_recommendations,
)
from career_market import (
    COUNTRIES,
    PALETTES,
    RESEARCH_SOURCES,
    MetaAPIError,
    current_model_api_key,
    meta_mentor_reply,
    read_cached_insight,
    refresh_insights,
    refresh_stale_insights,
)
from learning_engine import build_learning_test, grade_learning_test
from mentor_engine import (
    classify_intent,
    mentor_reply,
    task_mentor_reply,
    test_review_reply,
)


BASE_DIR = Path(__file__).resolve().parent
DATABASE = Path(os.environ.get("DATABASE_PATH", str(BASE_DIR / "career_compass.db")))
SECRET_KEY_FILE = BASE_DIR / ".career_compass_secret"
LEGACY_TABLES = ("progress", "assessments", "task_completions", "mentor_messages")
CLOUDFLARE_WORKER = os.environ.get("CLOUDFLARE_WORKERS") == "1"


def load_secret_key(path=SECRET_KEY_FILE):
    configured_secret = os.environ.get("SECRET_KEY")
    if configured_secret:
        return configured_secret
    if os.environ.get("CLOUDFLARE_WORKERS") == "1":
        return "cloudflare-secret-is-set-per-request"
    try:
        secret = path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        secret = secrets.token_hex(32)
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            secret = path.read_text(encoding="ascii").strip()
        else:
            with os.fdopen(descriptor, "w", encoding="ascii") as secret_file:
                secret_file.write(secret)
                secret_file.write("\n")
    if len(secret) < 64:
        raise RuntimeError(f"The Flask session secret in {path} is invalid.")
    return secret


app = Flask(__name__)
app.config.update(
    SECRET_KEY=load_secret_key(),
    MAX_CONTENT_LENGTH=16 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(
        CLOUDFLARE_WORKER or os.environ.get("COOKIE_SECURE") == "1"
    ),
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)


AUTH_RATE_LIMIT = 12
AUTH_RATE_WINDOW_SECONDS = 15 * 60
USER_DATA_TABLES = (
    "career_feedback",
    "learning_tests",
    "mentor_messages",
    "daily_task_plans",
    "task_completions",
    "assessments",
    "user_progress",
)


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
    )
    response.headers.setdefault(
        "Content-Security-Policy",
        "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'",
    )
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "private, no-store"
    if CLOUDFLARE_WORKER or request.is_secure:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.before_request
def rate_limit_authentication():
    if request.endpoint not in {"register", "login"} or request.method != "POST":
        return None

    now = int(time.time())
    window_start = now - (now % AUTH_RATE_WINDOW_SECONDS)
    address = (
        request.headers.get("CF-Connecting-IP", "")
        if CLOUDFLARE_WORKER
        else (request.remote_addr or "local")
    )[:80]
    payload = f"{request.endpoint}:{address}:{window_start}".encode("utf-8")
    bucket_key = hmac.new(
        str(app.config["SECRET_KEY"]).encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()
    database = get_db()
    database.execute(
        "DELETE FROM auth_rate_limits WHERE window_started < ?",
        (window_start - 24 * 60 * 60,),
    )
    database.execute(
        """INSERT INTO auth_rate_limits (bucket_key, window_started, attempts)
           VALUES (?, ?, 1)
           ON CONFLICT(bucket_key) DO UPDATE SET attempts = attempts + 1""",
        (bucket_key, window_start),
    )
    attempts = database.execute(
        "SELECT attempts FROM auth_rate_limits WHERE bucket_key = ?", (bucket_key,)
    ).fetchone()["attempts"]
    if attempts > AUTH_RATE_LIMIT:
        abort(429, description="Too many sign-in attempts. Please try again in 15 minutes.")
    return None


def get_db():
    if "db" not in g:
        if CLOUDFLARE_WORKER:
            from cloudflare_d1 import D1Database

            environment = request.environ.get("workers.env")
            if environment is None:
                raise RuntimeError("The Cloudflare Worker environment is unavailable.")
            g.db = D1Database(environment.DB)
        else:
            g.db = sqlite3.connect(DATABASE)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    database = g.pop("db", None)
    if database is not None and not CLOUDFLARE_WORKER:
        database.close()


def table_exists(database, table_name):
    return database.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone() is not None


def init_db():
    database = get_db()
    for table in LEGACY_TABLES:
        if not table_exists(database, table):
            continue
        columns = {
            row["name"] for row in database.execute(f"PRAGMA table_info({table})")
        }
        legacy_name = f"legacy_{table}"
        if table == "progress" or "user_id" not in columns:
            if table_exists(database, legacy_name):
                raise RuntimeError(f"Both {table} and {legacy_name} exist; resolve the database migration manually.")
            database.execute(f"ALTER TABLE {table} RENAME TO {legacy_name}")

    database.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            display_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            theme TEXT NOT NULL DEFAULT 'dark' CHECK (theme IN ('dark', 'light')),
            accent_color TEXT NOT NULL DEFAULT 'green',
            market_country TEXT NOT NULL DEFAULT 'IN',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS user_progress (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            xp INTEGER NOT NULL DEFAULT 0,
            streak INTEGER NOT NULL DEFAULT 0,
            last_active TEXT,
            selected_career TEXT
        );
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            scores TEXT NOT NULL,
            answered_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS assessments_user_created
            ON assessments(user_id, created_at);
        CREATE TABLE IF NOT EXISTS task_completions (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            task_id TEXT NOT NULL,
            completed_on TEXT NOT NULL,
            PRIMARY KEY (user_id, task_id, completed_on)
        );
        CREATE TABLE IF NOT EXISTS daily_task_plans (
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            plan_date TEXT NOT NULL,
            task_ids TEXT NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (user_id, plan_date)
        );
        CREATE TABLE IF NOT EXISTS mentor_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            role TEXT NOT NULL CHECK (role IN ('user', 'mentor')),
            message TEXT NOT NULL,
            sources TEXT NOT NULL DEFAULT '[]',
            intent TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS mentor_messages_user_id ON mentor_messages(user_id, id);
        CREATE TABLE IF NOT EXISTS learning_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            career_id TEXT,
            level INTEGER NOT NULL,
            questions_json TEXT NOT NULL,
            answers_json TEXT NOT NULL DEFAULT '{}',
            score INTEGER,
            correct_count INTEGER,
            total_count INTEGER NOT NULL,
            started_at TEXT NOT NULL,
            submitted_at TEXT,
            timed_out INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS learning_tests_user_submitted
            ON learning_tests(user_id, submitted_at);
        CREATE TABLE IF NOT EXISTS career_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            career_id TEXT NOT NULL,
            reason TEXT NOT NULL,
            performance_json TEXT NOT NULL,
            recommendations_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS career_insights (
            career_id TEXT NOT NULL,
            country_code TEXT NOT NULL,
    -´ç]-¢G§²ÚîÆ­yĞ€€‰¥¹±Õ‘”ˆèl‰İ•‰}Í•…É¡}…±°¹É•ÍÕ±ÑÌ‰t°4(€€€€€€€€‰µ…á}½ÕÑÁÕÑ}Ñ½­•¹Ìˆèµ…á}½ÕÑÁÕÑ}Ñ½­•¹Ì°4(€€€ô4(€€€¥˜İ½É­•É}•¹Ù¥É½¹µ•¹Ğ¥Ì9½¹”è4(€€€€€€€É•ÑÕÉ¸}É•ÅÕ•ÍÑ}±½…°¡Á…å±½…°…Á¥}­•ä¤4(€€€É•ÑÕÉ¸}É•ÅÕ•ÍÑ}İ½É­•È¡Á…å±½…°…Á¥}­•ä¤4(4(4)‘•˜}É•ÅÕ•ÍÑ}±½…°¡Á…å±½…°…Á¥}­•ä¤è4(€€€‰½‘ä€ô©Í½¸¹‘ÕµÁÌ¡Á…å±½…¤¹•¹½‘” ‰ÕÑ˜´àˆ¤4(€€€É•ÅÕ•ÍĞ€ôUI1I•ÅÕ•ÍĞ 4(€€€€€€€5=1}A%}UI0°4(€€€€€€€‘…Ñ„õ‰½‘ä°4(€€€€€€€¡•…‘•ÉÌõì4(€€€€€€€€€€€€‰ÕÑ¡½É¥é…Ñ¥½¸ˆè˜‰	•…É•Èí…Á¥}­•åôˆ°4(€€€€€€€€€€€€‰½¹Ñ•¹ĞµQåÁ”ˆè€‰…ÁÁ±¥…Ñ¥½¸½©Í½¸ˆ°4(€€€€€€€ô°4(€€€€€€€µ•Ñ¡½ô‰A=MPˆ°4(€€€€¤4(€€€ÑÉäè4(€€€€€€€İ¥Ñ ÕÉ±½Á•¸¡É•ÅÕ•ÍĞ°Ñ¥µ•½ÕĞôØÀ¤…ÌÉ•ÍÁ½¹Í”è4(€€€€€€€€€€€É•ÍÕ±Ğ€ô©Í½¸¹±½…‘Ì¡É•ÍÁ½¹Í”¹É•… Å|ÀÀÁ|ÀÀÄ¤¹‘•½‘” ‰ÕÑ˜´àˆ¤¤4(€€€•á•ÁĞ!QQAÉÉ½È…Ì•ÉÉ½Èè4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È¡˜‰5•Ñ„5½‘•°A$É•ÑÕÉ¹•!QQ@í•ÉÉ½È¹½‘•ô¸ˆ¤™É½´•ÉÉ½È4(€€€•á•ÁĞ€¡UI1ÉÉ½È°Q¥µ•½ÕÑÉÉ½È°=MÉÉ½È¤…Ì•ÉÉ½Èè4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È ‰Q¡”5•Ñ„5½‘•°A$½Õ±¹½Ğ‰”É•…¡•¸ˆ¤™É½´•ÉÉ½È4(€€€•á•ÁĞ€¡U¹¥½‘••½‘•ÉÉ½È°©Í½¸¹)M=9•½‘•ÉÉ½È¤…Ì•ÉÉ½Èè4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È ‰Q¡”5•Ñ„5½‘•°A$É•ÑÕÉ¹•¥¹Ù…±¥)M=8¸ˆ¤™É½´•ÉÉ½È4(€€€É•ÑÕÉ¸}•áÑÉ…Ñ}…¹Íİ•È¡É•ÍÕ±Ğ¤4(4(4)‘•˜}É•ÅÕ•ÍÑ}İ½É­•È¡Á…å±½…°…Á¥}­•ä¤è4(€€€™É½´©Ì¥µÁ½ÉĞ=‰©•Ğ°™•Ñ 4(€€€™É½´Áå½‘¥‘”¹™™¤¥µÁ½ÉĞÉÕ¹}Íå¹Œ°Ñ½}©Ì4(4(€€€½ÁÑ¥½¹Ì€ôÑ½}©Ì 4(€€€€€€€ì4(€€€€€€€€€€€€‰µ•Ñ¡½ˆè€‰A=MPˆ°4(€€€€€€€€€€€€‰¡•…‘•ÉÌˆèì4(€€€€€€€€€€€€€€€€‰ÕÑ¡½É¥é…Ñ¥½¸ˆè˜‰	•…É•Èí…Á¥}­•åôˆ°4(€€€€€€€€€€€€€€€€‰½¹Ñ•¹ĞµQåÁ”ˆè€‰…ÁÁ±¥…Ñ¥½¸½©Í½¸ˆ°4(€€€€€€€€€€€ô°4(€€€€€€€€€€€€‰‰½‘äˆè©Í½¸¹‘ÕµÁÌ¡Á…å±½…¤°4(€€€€€€€ô°4(€€€€€€€‘¥Ñ}½¹Ù•ÉÑ•Èõ=‰©•Ğ¹™É½µ¹ÑÉ¥•Ì°4(€€€€¤4(€€€ÑÉäè4(€€€€€€€É•ÍÁ½¹Í”€ôÉÕ¹}Íå¹Œ¡™•Ñ ¡5=1}A%}UI0°½ÁÑ¥½¹Ì¤¤4(€€€€€€€¥˜¹½ĞÉ•ÍÁ½¹Í”¹½¬è4(€€€€€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È 4(€€€€€€€€€€€€€€€˜‰5•Ñ„5½‘•°A$É•ÑÕÉ¹•!QQ@íÉ•ÍÁ½¹Í”¹ÍÑ…ÑÕÍô¸ˆ4(€€€€€€€€€€€€¤4(€€€€€€€É•ÍÕ±Ğ€ôÉÕ¹}Íå¹Œ¡É•ÍÁ½¹Í”¹©Í½¸ ¤¤¹Ñ½}Áä ¤4(€€€•á•ÁĞ5•Ñ…A%ÉÉ½Èè4(€€€€€€€É…¥Í”4(€€€•á•ÁĞ€¡=MÉÉ½È°IÕ¹Ñ¥µ•ÉÉ½È°QåÁ•ÉÉ½È°Y…±Õ•ÉÉ½È¤…Ì•ÉÉ½Èè4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È ‰Q¡”5•Ñ„5½‘•°A$É•ÅÕ•ÍĞ™…¥±•¸ˆ¤™É½´•ÉÉ½È4(€€€É•ÑÕÉ¸}•áÑÉ…Ñ}…¹Íİ•È¡É•ÍÕ±Ğ¤4(4(4)‘•˜}•áÑÉ…Ñ}…¹Íİ•È¡É•ÍÕ±Ğ¤è4(€€€¥˜É•ÍÕ±Ğ¹•Ğ ‰ÍÑ…ÑÕÌˆ¤¹½Ğ¥¸€¡9½¹”°€‰½µÁ±•Ñ•ˆ¤è4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È ‰5•Ñ„5½‘•°A$‘¥¹½Ğ½µÁ±•Ñ”Ñ¡”É•Í•…É É•ÅÕ•ÍĞ¸ˆ¤4(€€€Ñ•áÑ}Á…ÉÑÌ€ômt4(€€€Í½ÕÉ•Ì€ômt4(€€€™½È¥Ñ•´¥¸É•ÍÕ±Ğ¹•Ğ ‰½ÕÑÁÕĞˆ°mt¤è4(€€€€€€€¥˜¥Ñ•´¹•Ğ ‰ÑåÁ”ˆ¤€ôô€‰µ•ÍÍ…”ˆè4(€€€€€€€€€€€™½È‰±½¬¥¸¥Ñ•´¹•Ğ ‰½¹Ñ•¹Ğˆ°mt¤è4(€€€€€€€€€€€€€€€¥˜‰±½¬¹•Ğ ‰ÑåÁ”ˆ¤€„ô€‰½ÕÑÁÕÑ}Ñ•áĞˆè4(€€€€€€€€€€€€€€€€€€€½¹Ñ¥¹Õ”4(€€€€€€€€€€€€€€€¥˜¥Í¥¹ÍÑ…¹”¡‰±½¬¹•Ğ ‰Ñ•áĞˆ¤°ÍÑÈ¤è4(€€€€€€€€€€€€€€€€€€€Ñ•áÑ}Á…ÉÑÌ¹…ÁÁ•¹¡‰±½­l‰Ñ•áĞ‰t¤4(€€€€€€€€€€€€€€€™½È…¹¹½Ñ…Ñ¥½¸¥¸‰±½¬¹•Ğ ‰…¹¹½Ñ…Ñ¥½¹Ìˆ°mt¤è4(€€€€€€€€€€€€€€€€€€€¥˜…¹¹½Ñ…Ñ¥½¸¹•Ğ ‰ÑåÁ”ˆ¤€ôô€‰ÕÉ±}¥Ñ…Ñ¥½¸ˆè4(€€€€€€€€€€€€€€€€€€€€€€€Í½ÕÉ”€ô}Í…™•}Í½ÕÉ” 4(€€€€€€€€€€€€€€€€€€€€€€€€€€€…¹¹½Ñ…Ñ¥½¸¹•Ğ ‰Ñ¥Ñ±”ˆ¤°…¹¹½Ñ…Ñ¥½¸¹•Ğ ‰ÕÉ°ˆ¤4(€€€€€€€€€€€€€€€€€€€€€€€€¤4(€€€€€€€€€€€€€€€€€€€€€€€¥˜Í½ÕÉ”è4(€€€€€€€€€€€€€€€€€€€€€€€€€€€Í½ÕÉ•Ì¹…ÁÁ•¹¡Í½ÕÉ”¤4(€€€€€€€¥˜¥Ñ•´¹•Ğ ‰ÑåÁ”ˆ¤€ôô€‰İ•‰}Í•…É¡}…±°ˆè4(€€€€€€€€€€€™½ÈÍ½ÕÉ•}É•ÍÕ±Ğ¥¸¥Ñ•´¹•Ğ ‰É•ÍÕ±ÑÌˆ°mt¤è4(€€€€€€€€€€€€€€€Í½ÕÉ”€ô}Í…™•}Í½ÕÉ” 4(€€€€€€€€€€€€€€€€€€€Í½ÕÉ•}É•ÍÕ±Ğ¹•Ğ ‰Ñ¥Ñ±”ˆ¤°Í½ÕÉ•}É•ÍÕ±Ğ¹•Ğ ‰ÕÉ°ˆ¤4(€€€€€€€€€€€€€€€€¤4(€€€€€€€€€€€€€€€¥˜Í½ÕÉ”è4(€€€€€€€€€€€€€€€€€€€Í½ÕÉ•Ì¹…ÁÁ•¹¡Í½ÕÉ”¤4(€€€…¹Íİ•È€ô€‰q¹q¸ˆ¹©½¥¸¡Ñ•áÑ}Á…ÉÑÌ¤¹ÍÑÉ¥À ¤4(€€€Õ¹¥ÅÕ•}Í½ÕÉ•Ì€ô±¥ÍĞ 4(€€€€€€€íÍ½ÕÉ•l‰ÕÉ°‰tèÍ½ÕÉ”™½ÈÍ½ÕÉ”¥¸Í½ÕÉ•Íô¹Ù…±Õ•Ì ¤4(€€€€¤4(€€€¥˜¹½Ğ…¹Íİ•Èè4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È ‰5•Ñ„5½‘•°A$É•ÑÕÉ¹•…¸•µÁÑä…¹Íİ•È¸ˆ¤4(€€€É•ÑÕÉ¸…¹Íİ•ÉlèÄÈÀÀÁt°Õ¹¥ÅÕ•}Í½ÕÉ•ÍlèÄÉt4(4(4)‘•˜}Í…™•}Í½ÕÉ”¡Ñ¥Ñ±”°ÕÉ°¤è4(€€€¥˜¹½Ğ¥Í¥¹ÍÑ…¹”¡Ñ¥Ñ±”°ÍÑÈ¤½È¹½Ğ¥Í¥¹ÍÑ…¹”¡ÕÉ°°ÍÑÈ¤è4(€€€€€€€É•ÑÕÉ¸9½¹”4(€€€Á…ÉÍ•€ôÕÉ±ÍÁ±¥Ğ¡ÕÉ°¤4(€€€¥˜Á…ÉÍ•¹Í¡•µ”€„ô€‰¡ÑÑÁÌˆ½È¹½ĞÁ…ÉÍ•¹¹•Ñ±½Œè4(€€€€€€€É•ÑÕÉ¸9½¹”4(€€€É•ÑÕÉ¸ì‰ÑåÁ”ˆè€‰ÕÉ±}¥Ñ…Ñ¥½¸ˆ°€‰Ñ¥Ñ±”ˆèÑ¥Ñ±•lèÈĞÁt°€‰ÕÉ°ˆèÕÉ±lèÄÔÀÁuô4(4(4)‘•˜…É••É}µ…É­•Ñ}ÁÉ½µÁĞ¡…É••È°½Õ¹ÑÉå}½‘”¤è4(€€€½Õ¹ÑÉå}¹…µ”€ô=U9QI%Mm½Õ¹ÑÉå}½‘•t4(€€€ÍÑÉ•¹Ñ¡Ì€ô€ˆ°€ˆ¹©½¥¸¡…É••È¹•Ğ ‰ÍÑÉ•¹Ñ¡Ìˆ°mt¤¤4(€€€É•ÑÕÉ¸€ 4(€€€€€€€˜‰I•Í•…É Ñ¡”ÕÉÉ•¹Ğ…É••È½ÕÑ±½½¬™½Èí…É••ÉlÑ¥Ñ±”uô€ˆ4(€€€€€€€˜ˆ¡…Ñ•½Éäèí…É••Él…Ñ•½Éäuô¤¸…É••È½µÁ…ÍÌ‘•ÍÉ¥‰•ÌÑ¡¥ÌÉ½±”…Ìè€ˆ4(€€€€€€€˜‰í…É••Él‘•ÍÉ¥ÁÑ¥½¸uôQ¡”É•±…Ñ•ÍÑÉ•¹Ñ¡Ì…É”íÍÑÉ•¹Ñ¡Ì½È€¹½ĞÍÁ•¥™¥•ô¸€ˆ4(€€€€€€€˜‰AÉ¥½É¥Ñ¥é”í½Õ¹ÑÉå}¹…µ•ô°Ñ¡•¸¥Ù”„Í•Á…É…Ñ•±ä±…‰•±•İ½É±‘İ¥‘”Ù¥•Ü¸€ˆ4(€€€€€€€€‰]É¥Ñ”„ÕÍ•™Õ°°ÍÁ•¥™¥ŒÉ•Á½ÉĞÕ¹‘•ÈÑ¡•Í”•á…Ğ¡•…‘¥¹Ìéq¸ˆ4(€€€€€€€€‰IHM=AƒŠPáÁ±…¥¸İ¡…ĞÑ¡”É½±”½Ù•ÉÌ°İ¡•É”Á•½Á±”‘¼Ñ¡¥Ìİ½É¬°€ˆ4(€€€€€€€€‰İ¡¥ ¥¹‘ÕÍÑÉ¥•Ì…¹É•¥½¹Ì•µÁ±½ä¥Ğ°…¹…¹äÉ•±¥…‰±”±½‰…°…¹€ˆ4(€€€€€€€˜‰í½Õ¹ÑÉå}¹…µ•ôµÍÁ•¥™¥Œİ½É­™½É”½È‘•µ…¹µ•…ÍÕÉ•Ì¸±•…É±äÍ•Á…É…Ñ”€ˆ4(€€€€€€€€‰ÕÉÉ•¹Ğ•µÁ±½åµ•¹Ğ™É½´™½É•…ÍÑÌ…¹¹…µ”•… µ•…ÍÕÉ”Ìå•…È…¹•½É…Á¡ä¹q¸ˆ4(€€€€€€€€‰I9%9LƒŠP¥Ù”ÕÉÉ•¹Ğ°Í½ÕÉ•Á…ä‘…Ñ„™½ÈÑ¡”Í•±•Ñ•½Õ¹ÑÉä°¥¹±Õ‘¥¹œ€ˆ4(€€€€€€€€‰ÕÉÉ•¹ä°å•…È°Á…äÁ•É¥½°…¹İ¡•Ñ¡•È•… ™¥ÕÉ”¥Ì„µ•‘¥…¸°…Ù•É…”°½È€ˆ4(€€€€€€€€‰É…¹”¸%¹±Õ‘”•¹ÑÉäµ±•Ù•°…¹•áÁ•É¥•¹•Á…ä½¹±äİ¡•¸Í½ÕÉ•Ì•áÁ±¥¥Ñ±ä€ˆ4(€€€€€€€€‰ÍÕÁÁ½ÉĞÑ¡”½µÁ…É¥Í½¸¸‘±½‰…°½µÁ…É¥Í½¹Ì½¹±äİ¡•¸µ•…ÍÕÉ•Ì…É”€ˆ4(€€€€€€€€‰•¹Õ¥¹•±ä½µÁ…É…‰±”¸áÁ±…¥¸µ…©½È™…Ñ½ÉÌ…™™•Ñ¥¹œ¥¹½µ”…¹Í…äİ¡•¸€ˆ4(€€€€€€€€‰É•±¥…‰±”™¥ÕÉ•Ì…É”Õ¹…Ù…¥±…‰±”ì¹•Ù•È•ÍÑ¥µ…Ñ”½È½¹Ù•ÉĞÕ¹ÍÕÁÁ½ÉÑ•Á…ä¹q¸ˆ4(€€€€€€€€‰]!PQ!]=I,%L1%-ƒŠP•ÍÉ¥‰”ÑåÁ¥…°‘ÕÑ¥•Ì°Ñ½½±Ì°½µµ½¸İ½É¬Í•ÑÑ¥¹Ì°€ˆ4(€€€€€€€€‰Ñ•…´¥¹Ñ•É…Ñ¥½¸°Í¡•‘Õ±”°ÑÉ…Ù•°°Á¡åÍ¥…°½È•µ½Ñ¥½¹…°‘•µ…¹‘Ì°…¹¡½Ü€ˆ4(€€€€€€€€‰Ñ¡•Í”Ù…Éä…É½ÍÌÍÁ•¥…±¥é…Ñ¥½¹Ì½È•µÁ±½å•ÉÌ¸¥ÍÑ¥¹Õ¥Í Í½ÕÉ•™…ÑÌ€ˆ4(€€€€€€€€‰™É½´•¹•É…°É½±”‘•ÍÉ¥ÁÑ¥½¹Ì¹q¸ˆ4(€€€€€€€€‰9QIdI=UQL9AI=IMM%=8ƒŠPáÁ±…¥¸ÑåÁ¥…°•‘Õ…Ñ¥½¸½ÈÑÉ…¥¹¥¹œ°€ˆ4(€€€€€€€€‰‰•¥¹¹•ÈÍ­¥±±Ì°•¹ÑÉäÉ½±•Ì°Á½ÉÑ™½±¥¼½È•áÁ•É¥•¹”•áÁ•Ñ…Ñ¥½¹Ì°…¹€ˆ4(€€€€€€€€‰½Õ¹ÑÉäµÍÁ•¥™¥Œ±¥•¹Í•Ì½È•ÉÑ¥™¥…Ñ¥½¹Ì¸%¹±Õ‘”…±Ñ•É¹…Ñ”É½ÕÑ•Ì…¹€ˆ4(€€€€€€€€‰Á½ÍÍ¥‰±”ÍÁ•¥…±¥é…Ñ¥½¹Ì½ÈÁÉ½É•ÍÍ¥½¸¸¥Ù”‘ÕÉ…Ñ¥½¹Ì½ÈÉ•ÅÕ¥É•µ•¹ÑÌ€ˆ4(€€€€€€€€‰½¹±äİ¡•¸…¸…ÕÑ¡½É¥Ñ…Ñ¥Ù”Í½ÕÉ”ÍÕÁÁ½ÉÑÌÑ¡•´¹q¸ˆ4(€€€€€€€€‰=UQ1==,9I%M-LƒŠPMÕµµ…É¥é”É••¹Ğ…¹ÁÉ½©•Ñ•¡¥É¥¹œ½ÈÍ•Ñ½È¡…¹”°€ˆ4(€€€€€€€€‰…ÕÑ½µ…Ñ¥½¸½ÈÑ•¡¹½±½ä•™™•ÑÌ°‰…ÉÉ¥•ÉÌ°…¹Õ¹•ÉÑ…¥¹Ñ¥•Ì°İ¥Ñ Í½ÕÉ”€ˆ4(€€€€€€€€‰å•…ÉÌ…¹•½É…Á¡ä¹q¸ˆ4(€€€€€€€€‰AIQ%09aPMQALƒŠP¥Ù”Ñ¡É•”É•…±¥ÍÑ¥Œİ…åÌ„‰•¥¹¹•È…¸¥¹Ù•ÍÑ¥…Ñ”€ˆ4(€€€€€€€€‰Ñ¡¥ÌÉ½±”¥¸Ñ¡”Í•±•Ñ•É•¥½¸İ¥Ñ¡½ÕĞ¥µÁ±å¥¹œ„©½ˆÕ…É…¹Ñ•”¹q¸ˆ4(€€€€€€€€‰UÍ”€Ø´ÄÀÕÉÉ•¹Ğ°É•ÁÕÑ…‰±”Í½ÕÉ•Ì°ÁÉ¥½É¥Ñ¥é¥¹œ¹…Ñ¥½¹…°ÍÑ…Ñ¥ÍÑ¥…°…¹€ˆ4(€€€€€€€€‰±…‰½È…•¹¥•Ì°%1<°=°½™™¥¥…°•‘Õ…Ñ¥½¸½È±¥•¹Í¥¹œ‰½‘¥•Ì°…¹€ˆ4(€€€€€€€€‰É•±•Ù…¹ĞÁÉ½™•ÍÍ¥½¹…°½É…¹¥é…Ñ¥½¹Ì¸ÑÑ… ¥Ñ…Ñ¥½¹ÌÑ¼™…ÑÕ…°±…¥µÌ¸€ˆ4(€€€€€€€€‰¼¹½Ğ¥¹Ù•¹ĞÍÑ…Ñ¥ÍÑ¥Ì°É…¹­¥¹Ì°É•‘•¹Ñ¥…±Ì°½ÈÉ•ÅÕ¥É•µ•¹ÑÌ¸%˜€ˆ4(€€€€€€€€‰±½‰…°‘…Ñ„…É”¹½Ğ½µÁ…É…‰±”½ÈÕ¹…Ù…¥±…‰±”°Í…äÍ¼Á±…¥¹±ä¥¹ÍÑ•…½˜€ˆ4(€€€€€€€€‰ÁÉ•Í•¹Ñ¥¹œ„±½…°™¥ÕÉ”…Ìİ½É±‘İ¥‘”¸-••ÀÑ¡”É•Á½ÉĞ‘•Ñ…¥±•‰ÕĞÉ•…‘…‰±”¸ˆ4(€€€€¤4(4(4)‘•˜µ•¹Ñ½É}ÁÉ½µÁĞ¡µ•ÍÍ…”°…É••È°½Õ¹ÑÉå}½‘”°µ…É­•Ñ}É•Á½ÉĞõ9½¹”°Ñ…Í­}½¹Ñ•áĞõ9½¹”¤è4(€€€¥˜…É••Èè4(€€€€€€€½¹Ñ•áĞ€ô˜‰…É••È‘¥É•Ñ¥½¸èí…É••ÉlÑ¥Ñ±”uô€¡í…É••Él…Ñ•½Éäuô¤¸€ˆ4(€€€•±Í”è4(€€€€€€€½¹Ñ•áĞ€ô€‰9¼…É••È¡…Ì‰••¸Í•±•Ñ•å•Ğì¥Ù”•¹•É…°…É••È•áÁ±½É…Ñ¥½¸Õ¥‘…¹”¸€ˆ4(€€€½¹Ñ•áĞ€¬ô˜‰UÍ•ÈµÍ•±•Ñ•µ…É­•Ğèí=U9QI%Mm½Õ¹ÑÉå}½‘•uôÁ±ÕÌ±½‰…°½¹Ñ•áĞ¸ˆ4(€€€¥˜µ…É­•Ñ}É•Á½ÉĞè4(€€€€€€€½¹Ñ•áĞ€¬ô€ 4(€€€€€€€€€€€€‰q¹I••¹Ñ±äÉ•ÑÉ¥•Ù•°¥Ñ•…É••Èµµ…É­•Ğ½¹Ñ•áĞ€¡¡•¬¥ÑÌ‘…Ñ”…¹€ˆ4(€€€€€€€€€€€€‰¥Ñ…Ñ¥½¹Ìì‘¼¹½Ğ•áÑ•¹¥ÑÌ¹Õµ•É¥Œ±…¥µÌ¤éq¸ˆ4(€€€€€€€€€€€€¬µ…É­•Ñ}É•Á½ÉÑlèØÀÀÁt4(€€€€€€€€¤4(€€€¥˜Ñ…Í­}½¹Ñ•áĞè4(€€€€€€€½¹Ñ•áĞ€¬ô€ 4(€€€€€€€€€€€€‰q¹ÕÉÉ•¹Ğ±•…É¹¥¹œÑ…Í¬éq¸ˆ4(€€€€€€€€€€€˜‰Q¥Ñ±”èíÑ…Í­}½¹Ñ•áÑlÑ¥Ñ±”ulèÈĞÁuõq¸ˆ4(€€€€€€€€€€€˜‰½…°èíÑ…Í­}½¹Ñ•áÑl‘•±¥Ù•É…‰±”ulèÄÀÀÁuôˆ4(€€€€€€€€¤4(€€€É•ÑÕÉ¸½¹Ñ•áĞ€¬€‰q¹q¹UÍ•ÈÌÕÉÉ•¹ĞÅÕ•ÍÑ¥½¸éq¸ˆ€¬µ•ÍÍ…•lèÔÀÁt4(4(4)‘•˜µ•Ñ…}µ•¹Ñ½É}É•Á±ä¡µ•ÍÍ…”°…É••È°½Õ¹ÑÉå}½‘”°…Á¥}­•ä°µ…É­•Ñ}É•Á½ÉĞõ9½¹”°4(€€€€€€€€€€€€€€€€€€€€€İ½É­•É}•¹Ù¥É½¹µ•¹Ğõ9½¹”°Ñ…Í­}½¹Ñ•áĞõ9½¹”¤è4(€€€É•ÑÕÉ¸}É•ÅÕ•ÍÑ}Á…å±½… 4(€€€€€€€µ•¹Ñ½É}ÁÉ½µÁĞ¡µ•ÍÍ…”°…É••È°½Õ¹ÑÉå}½‘”°µ…É­•Ñ}É•Á½ÉĞ°Ñ…Í­}½¹Ñ•áĞ¤°4(€€€€€€€…Á¥}­•ä°4(€€€€€€€İ½É­•É}•¹Ù¥É½¹µ•¹Ğ°4(€€€€€€€¥¹ÍÑÉÕÑ¥½¹Ìõ59Q=I}%9MQIUQ%=9L°4(€€€€¤4(4(4)‘•˜É•™É•Í¡}¥¹Í¥¡ÑÌ¡‘…Ñ…‰…Í”°…É••È°½Õ¹ÑÉå}½‘”°…Á¥}­•ä°İ½É­•É}•¹Ù¥É½¹µ•¹Ğõ9½¹”¤è4(€€€ÁÉ½µÁĞ€ô…É••É}µ…É­•Ñ}ÁÉ½µÁĞ¡…É••È°½Õ¹ÑÉå}½‘”¤4(€€€É•Á½ÉĞ°Í½ÕÉ•Ì€ô}É•ÅÕ•ÍÑ}Á…å±½… 4(€€€€€€€ÁÉ½µÁĞ°4(€€€€€€€…Á¥}­•ä°4(€€€€€€€İ½É­•É}•¹Ù¥É½¹µ•¹Ğ°4(€€€€€€€µ…á}½ÕÑÁÕÑ}Ñ½­•¹ÌôÈØÀÀ°4(€€€€¤4(€€€¥˜¹½ĞÍ½ÕÉ•Ìè4(€€€€€€€É…¥Í”5•Ñ…A%ÉÉ½È 4(€€€€€€€€€€€€‰5•Ñ„Ì±¥Ù”µÍ•…É É•ÍÁ½¹Í”‘¥¹½Ğ¥¹±Õ‘”Í½ÕÉ”¥Ñ…Ñ¥½¹Ìì¹¼ÍÑ…Ñ¥ÍÑ¥Ìİ•É”Í…Ù•¸ˆ4(€€€€€€€€¤4(€€€ÕÁ‘…Ñ•‘}…Ğ€ôÕÑ}¹½Ü ¤¹¥Í½™½Éµ…Ğ ¤4(€€€‘…Ñ…‰…Í”¹•á•ÕÑ” 4(€€€€€€€€ˆˆ‰%9MIP=HIA1%9Q<…É••É}¥¹Í¥¡ÑÌ4(€€€€€€€€€€€¡…É••É}¥°½Õ¹ÑÉå}½‘”°É•Á½ÉĞ°Í½ÕÉ•Í}©Í½¸°ÕÁ‘…Ñ•‘}…Ğ¤4(€€€€€€€€€€Y1UL€ ü°€ü°€ü°€ü°€ü¤ˆˆˆ°4(€€€€€€€€¡…É••Él‰¥‰t°½Õ¹ÑÉå}½‘”°É•Á½ÉĞ°©Í½¸¹‘ÕµÁÌ¡Í½ÕÉ•Ì¤°ÕÁ‘…Ñ•‘}…Ğ¤°4(€€€€¤4(€€€‘…Ñ…‰…Í”¹½µµ¥Ğ ¤4(€€€É•ÑÕÉ¸ì4(€€€€€€€€‰…É••É}¥ˆè…É••Él‰¥‰t°4(€€€€€€€€‰½Õ¹ÑÉå}½‘”ˆè½Õ¹ÑÉå}½‘”°4(€€€€€€€€‰É•Á½ÉĞˆèÉ•Á½ÉĞ°4(€€€€€€€€‰Í½ÕÉ•ÌˆèÍ½ÕÉ•Ì°4(€€€€€€€€‰ÕÁ‘…Ñ•‘}…ĞˆèÕÁ‘…Ñ•‘}…Ğ°4(€€€ô4(4(4)‘•˜É•™É•Í¡}ÍÑ…±•}¥¹Í¥¡ÑÌ¡‘…Ñ…‰…Í”°…Á¥}­•ä°…É••É}±½½­ÕÀ°İ½É­•É}•¹Ù¥É½¹µ•¹Ğõ9½¹”¤è4(€€€¥˜¹½Ğ…Á¥}­•äè4(€€€€€€€É•ÑÕÉ¸€À4(€€€ÕÑ½™˜€ô€¡ÕÑ}¹½Ü ¤€´%9M%!Q}QQ0¤¹¥Í½™½Éµ…Ğ ¤4(€€€ÍÑ…±•}É½İÌ€ô‘…Ñ…‰…Í”¹•á•ÕÑ” 4(€€€€€€€€ˆˆ‰M1P…É••É}¥°½Õ¹ÑÉå}½‘”I=4…É••É}¥¹Í¥¡ÑÌ4(€€€€€€€€€€]!IÕÁ‘…Ñ•‘}…Ğ€ğô€ü=IH	dÕÁ‘…Ñ•‘}…Ğ1%5%P€üˆˆˆ°4(€€€€€€€€¡ÕÑ½™˜°IIM!}	Q!}M%i¤°4(€€€€¤¹™•Ñ¡…±° ¤4(€€€É•™É•Í¡•€ô€À4(€€€™½ÈÉ½Ü¥¸ÍÑ…±•}É½İÌè4(€€€€€€€…É••È€ô…É••É}±½½­ÕÀ¡É½İl‰…É••É}¥‰t¤4(€€€€€€€¥˜…É••È¥Ì9½¹”½ÈÉ½İl‰½Õ¹ÑÉå}½‘”‰t¹½Ğ¥¸=U9QI%Lè4(€€€€€€€€€€€½¹Ñ¥¹Õ”4(€€€€€€€É•™É•Í¡}¥¹Í¥¡ÑÌ 4(€€€€€€€€€€€‘…Ñ…‰…Í”°…É••È°É½İl‰½Õ¹ÑÉå}½‘”‰t°…Á¥}­•ä°İ½É­•É}•¹Ù¥É½¹µ•¹Ğ4(€€€€€€€€¤4(€€€€€€€É•™É•Í¡•€¬ô€Ä4(€€€É•ÑÕÉ¸É•™É•Í¡•4(4(4)‘•˜É•…‘}…¡•‘}¥¹Í¥¡Ğ¡‘…Ñ…‰…Í”°…É••É}¥°½Õ¹ÑÉå}½‘”¤è4(€€€É½Ü€ô‘…Ñ…‰…Í”¹•á•ÕÑ” 4(€€€€€€€€ˆˆ‰M1PÉ•Á½ÉĞ°Í½ÕÉ•Í}©Í½¸°ÕÁ‘…Ñ•‘}…ĞI=4…É••É}¥¹Í¥¡ÑÌ4(€€€€€€€€€€]!I…É••É}¥€ô€ü9½Õ¹ÑÉå}½‘”€ô€üˆˆˆ°4(€€€€€€€€¡…É••É}¥°½Õ¹ÑÉå}½‘”¤°4(€€€€¤¹™•Ñ¡½¹” ¤4(€€€¥˜É½Ü¥Ì9½¹”è4(€€€€€€€É•ÑÕÉ¸9½¹”4(€€€É•ÑÕÉ¸ì4(€€€€€€€€‰É•Á½ÉĞˆèÉ½İl‰É•Á½ÉĞ‰t°4(€€€€€€€€‰Í½ÕÉ•Ìˆè©Í½¸¹±½…‘Ì¡É½İl‰Í½ÕÉ•Í}©Í½¸‰t¤°4(€€€€€€€€‰ÕÁ‘…Ñ•‘}…ĞˆèÉ½İl‰ÕÁ‘…Ñ•‘}…Ğ‰t°4(€€€€€€€€‰ÍÑ…±”ˆè…¡•‘}¥¹Í¥¡Ñ}¥Í}ÍÑ…±”¡É½İl‰ÕÁ‘…Ñ•‘}…Ğ‰t¤°4(€€€ô4(