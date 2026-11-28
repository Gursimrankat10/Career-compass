import json
import os
import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import app as app_module

TEST_DATABASE = Path(tempfile.gettempdir()) / f"career-compass-tests-{os.getpid()}.db"
os.environ["DATABASE_PATH"] = str(TEST_DATABASE)

from app import app, daily_task_plan, get_db, init_db, load_secret_key, test_performance
from careers import CAREERS, QUESTIONS, daily_tasks_for_career
from learning_engine import build_learning_test
from mentor_engine import classify_intent


app.config.update(TESTING=True, SECRET_KEY="career-compass-test-secret")
app_module.DATABASE = TEST_DATABASE


def remove_test_database():
    for suffix in ("", "-wal", "-shm"):
        Path(f"{TEST_DATABASE}{suffix}").unlink(missing_ok=True)


class CareerCompassTests(unittest.TestCase):
    def setUp(self):
        remove_test_database()
        with app.app_context():
            init_db()
        self.client = app.test_client()

    def tearDown(self):
        remove_test_database()

    def csrf_token(self):
        with self.client.session_transaction() as state:
            return state.get("csrf_token")

    def register(self, client, name, email):
        client.get("/register")
        with client.session_transaction() as state:
            token = state["csrf_token"]
        response = client.post(
            "/register",
            data={
                "csrf_token": token,
                "name": name,
                "email": email,
                "password": "Correct-Horse-42!",
                "confirm_password": "Correct-Horse-42!",
            },
        )
        self.assertEqual(response.status_code, 302)

    def test_guest_requires_an_account(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        self.assertEqual(self.client.get("/login").status_code, 200)

    def test_new_account_dashboard_and_mentor_work_without_a_selected_career(self):
        self.register(self.client, "Avery Explorer", "avery@example.test")
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/tasks").status_code, 200)
        self.assertEqual(self.client.get("/profile").status_code, 200)
        self.assertEqual(self.client.get("/progress").status_code, 200)

        response = self.client.get("/mentor")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Career Compass", response.data)

        response = self.client.post(
            "/mentor",
            data={
                "csrf_token": self.csrf_token(),
                "message": "I feel overwhelmed about choosing a career",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(b"whole future today", self.client.get("/mentor").data)

    def test_existing_database_drops_the_removed_mentor_preference(self):
        with app.app_context():
            get_db().execute(
                "ALTER TABLE users ADD COLUMN meta_ai_enabled INTEGER NOT NULL DEFAULT 0"
            )
            get_db().commit()
            init_db()
            columns = {
                row["name"] for row in get_db().execute("PRAGMA table_info(users)")
            }
        self.assertNotIn("meta_ai_enabled", columns)

    def test_remembered_login_survives_browser_restart_and_logout_is_available(self):
        self.register(self.client, "Avery Explorer", "avery@example.test")
        self.assertEqual(self.client.get("/login").status_code, 302)
        cookie = self.client.get_cookie("session")
        self.assertIsNotNone(cookie)
        self.assertIsNotNone(cookie.expires)

        reopened_browser = app.test_client()
        reopened_browser.set_cookie("session", cookie.value)
        self.assertEqual(reopened_browser.get("/").status_code, 200)
        self.assertEqual(reopened_browser.get("/profile").status_code, 200)
        with reopened_browser.session_transaction() as state:
            csrf_token = state["csrf_token"]
        response = reopened_browser.post(
            "/logout", data={"csrf_token": csrf_token}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(reopened_browser.get("/").status_code, 302)
        self.assertEqual(reopened_browser.get("/login").status_code, 200)

    def test_session_secret_is_stable_across_application_restarts(self):
        secret_file = TEST_DATABASE.with_suffix(".secret")
        secret_file.unlink(missing_ok=True)
        try:
            with patch.dict(os.environ, {}, clear=True):
                first_secret = load_secret_key(secret_file)
                restarted_secret = load_secret_key(secret_file)
            self.assertEqual(first_secret, restarted_secret)
            self.assertEqual(len(first_secret), 64)
        finally:
            secret_file.unlink(missing_ok=True)

    def test_assessment_and_career_catalog(self):
        self.register(self.client, "Avery Explorer", "avery@example.test")
        self.assertEqual(len(QUESTIONS), 25)
        self.assertGreaterEqual(len(CAREERS), 35)

        data = {"csrf_token": self.csrf_token()}
        data.update({question["id"]: "5" for question in QUESTIONS[:10]})
        response = self.client.post("/assessment", data=data)
        self.assertEqual(response.status_code, 302)
        results = self.client.get("/results")
        self.assertEqual(results.status_code, 200)
        self.assertIn(b"STRONGEST STARTING MATCH", results.data)
        self.assertIn(b"Rough compatibility", results.data)
        self.assertIn(b"rough compatibility estimate", results.data)
        self.assertEqual(self.client.get("/roadmap").status_code, 200)
        self.assertIn(b"Environmental Scientist", self.client.get("/careers?q=environment").data)

    def test_assessment_requires_ten_but_accepts_any_ten_of_twenty_five(self):
        self.register(self.client, "Avery Explorer", "avery@example.test")
        insufficient = {"csrf_token": self.csrf_token()}
        insufficient.update({question["id"]: "4" for question in QUESTIONS[:9]})
        response = self.client.post("/assessment", data=insufficient)
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Answer at least 10 questions", response.data)
        with app.app_context():
            saved_count = get_db().execute(
                "SELECT COUNT(*) AS count FROM assessments"
            ).fetchone()["count"]
        self.assertEqual(saved_count, 0)

        sufficient = {"csrf_token": self.csrf_token()}
        sufficient.update({question["id"]: "4" for question in QUESTIONS[5:15]})
        self.assertEqual(self.client.post("/assessment", data=sufficient).status_code, 302)
        with app.app_context():
            assessment = get_db().execute(
                "SELECT answered_count, scores FROM assessments"
            ).fetchone()
        self.assertEqual(assessment["answered_count"], 10)
        self.assertGreaterEqual(len(json.loads(assessment["scores"])), 5)

    def test_learning_test_saves_analysis_and_adapts_to_progress(self):
        self.register(self.client, "Avery Explorer", "avery@example.test")
        answers = {"csrf_token": self.csrf_token()}
        answers.update({question["id"]: "4" for question in QUESTIONS[:10]})
        self.client.post("/assessment", data=answers)

        response = self.client.post(
            "/tests/start", data={"csrf_token": self.csrf_token()}
        )
        test_id = int(response.location.rsplit("/", 1)[1])
        page = self.client.get(response.location)
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.data.count(b'type="radio"'), 40)
        self.assertIn(b"20:00", page.data)

        submission = {"csrf_token": self.csrf_token()}
        with app.app_context():
            saved_questions = json.loads(
                get_db().execute(
                    "SELECT questions_json FROM learning_tests WHERE id = ?",
                    (test_id,),
                ).fetchone()["questions_json"]
            )
        submission.update(
            {
                f"question_{index}": str(question["answer"])
                for index, question in enumerate(saved_questions)
            }
        )
        submission["question_0"] = str((saved_questions[0]["answer"] + 1) % 4)
        response = self.client.post(
            f"/tests/{test_id}/submit", data=submission
        )
        self.assertEqual(response.status_code, 302)
        analysis = self.client.get(response.location)
        self.assertEqual(analysis.status_code, 200)
        self.assertIn(b"90%", analysis.data)
        self.assertIn(b"Suggested answer:", analysis.data)
        self.assertIn(b"mentor", analysis.data.lower())
        self.assertEqual(self.client.get("/tests").status_code, 200)
        self.assertEqual(self.client.get("/progress").status_code, 200)
        with app.app_context():
            user_id = get_db().execute(
                "SELECT id FROM users WHERE email = ?", ("avery@example.test",)
            ).fetchone()["id"]
            performance = test_performance(user_id)
        self.assertEqual(performance["average"], 90)
        next_test = build_learning_test(
            CAREERS[0], completed_task_count=0, previous_average=90, attempt_id=912
        )
        self.assertEqual(next_test["level"], 3)
        self.assertIn(3, {question["level"] for question in next_test["questions"]})
        self.assertTrue(
            any(
                question.get("track") == "technology"
                for question in next_test["questions"]
            )
        )

    def test_test_attempt_expires_at_twenty_minutes_and_is_private(self):
        self.register(self.client, "Avery Explorer", "avery@example.test")
        answers = {"csrf_token": self.csrf_token()}
        answers.update({question["id"]: "4" for question in QUESTIONS[:10]})
        self.client.post("/assessment", data=answers)
        response = self.client.post(
            "/tests/start", data={"csrf_token": self.csrf_token()}
        )
        test_id = int(response.location.rsplit("/", 1)[1])
        with app.app_context():
            get_db().execute(
               ïß:¶‰Ëkºwµç@€€€€€€€€€€}•áÑÉ…Ñ}…¹Íİ•È¡ì‰ÍÑ…ÑÕÌˆè€‰¥¹}ÁÉ½É•ÍÌˆ°€‰½ÕÑÁÕĞˆèmuô¤4(€€€€€€€İ¥Ñ Á…Ñ  ‰…É••É}µ…É­•Ğ¹}É•ÅÕ•ÍÑ}Á…å±½…ˆ°É•ÑÕÉ¹}Ù…±Õ”ô ‰U¹¥Ñ•É•Á½ÉĞ¸ˆ°mt¤¤è4(€€€€€€€€€€€İ¥Ñ Í•±˜¹…ÍÍ•ÉÑI…¥Í•Ì¡5•Ñ…A%ÉÉ½È¤è4(€€€€€€€€€€€€€€€É•™É•Í¡}¥¹Í¥¡ÑÌ 4(€€€€€€€€€€€€€€€€€€€Í•±˜¹‘…Ñ…‰…Í”°4(€€€€€€€€€€€€€€€€€€€IIMlÁt°4(€€€€€€€€€€€€€€€€€€€€‰%8ˆ°4(€€€€€€€€€€€€€€€€€€€€‰Ñ•ÍĞµ­•äˆ°4(€€€€€€€€€€€€€€€€¤4(4(€€€‘•˜Ñ•ÍÑ}É•™É•Í¡}Í…Ù•Í}¥Ñ•‘}É•Á½ÉÑ}…¹‘}µ…É­Í}¥Ñ}™É•Í ¡Í•±˜¤è4(€€€€€€€Í½ÕÉ•Ì€ôl4(€€€€€€€€€€€ì4(€€€€€€€€€€€€€€€€‰ÑåÁ”ˆè€‰ÕÉ±}¥Ñ…Ñ¥½¸ˆ°4(€€€€€€€€€€€€€€€€‰Ñ¥Ñ±”ˆè€‰=™™¥¥…°Í½ÕÉ”ˆ°4(€€€€€€€€€€€€€€€€‰ÕÉ°ˆè€‰¡ÑÑÁÌè¼½•á…µÁ±”¹Ñ•ÍĞ½É•Á½ÉĞˆ°4(€€€€€€€€€€€ô4(€€€€€€€t4(€€€€€€€İ¥Ñ Á…Ñ  4(€€€€€€€€€€€€‰…É••É}µ…É­•Ğ¹}É•ÅÕ•ÍÑ}Á…å±½…ˆ°4(€€€€€€€€€€€É•ÑÕÉ¹}Ù…±Õ”ô ‰ÕÉÉ•¹Ğ°Í½ÕÉ•É•Á½ÉĞ¸ˆ°Í½ÕÉ•Ì¤°4(€€€€€€€€¤…ÌÉ•ÅÕ•ÍĞè4(€€€€€€€€€€€Í…Ù•€ôÉ•™É•Í¡}¥¹Í¥¡ÑÌ¡Í•±˜¹‘…Ñ…‰…Í”°IIMlÁt°€‰%8ˆ°€‰Ñ•ÍĞµ­•äˆ¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑÅÕ…°¡É•ÅÕ•ÍĞ¹…±±}…ÉÌ¹­İ…ÉÍl‰µ…á}½ÕÑÁÕÑ}Ñ½­•¹Ì‰t°€ÈØÀÀ¤4(€€€€€€€…¡•€ôÉ•…‘}…¡•‘}¥¹Í¥¡Ğ¡Í•±˜¹‘…Ñ…‰…Í”°IIMlÁul‰¥‰t°€‰%8ˆ¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑÅÕ…°¡Í…Ù•‘l‰É•Á½ÉĞ‰t°€‰ÕÉÉ•¹Ğ°Í½ÕÉ•É•Á½ÉĞ¸ˆ¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑÅÕ…°¡…¡•‘l‰Í½ÕÉ•Ì‰t°Í½ÕÉ•Ì¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑ…±Í”¡…¡•‘l‰ÍÑ…±”‰t¤4(4(€€€‘•˜Ñ•ÍÑ}Í¡•‘Õ±•‘}É•™É•Í¡}¥Í}‰½Õ¹‘•‘}Ñ½}Ñ¡É••}•áÁ¥É•‘}É•Á½ÉÑÌ¡Í•±˜¤è4(€€€€€€€½±€ô€ˆÈÀÈÀ´ÀÄ´ÀÅPÀÀèÀÀèÀÀ¬ÀÀèÀÀˆ4(€€€€€€€Í•±˜¹‘…Ñ…‰…Í”¹•á•ÕÑ•µ…¹ä 4(€€€€€€€€€€€€ˆˆ‰%9MIP%9Q<…É••É}¥¹Í¥¡ÑÌ4(€€€€€€€€€€€€€€€¡…É••É}¥°½Õ¹ÑÉå}½‘”°É•Á½ÉĞ°Í½ÕÉ•Í}©Í½¸°ÕÁ‘…Ñ•‘}…Ğ¤4(€€€€€€€€€€€€€€Y1UL€ ü°€ü°€ü°€ü°€ü¤ˆˆˆ°4(€€€€€€€€€€€l4(€€€€€€€€€€€€€€€€¡IIMlÁul‰¥‰t°½Õ¹ÑÉä°€‰=±É•Á½ÉĞˆ°€‰mtˆ°½±¤4(€€€€€€€€€€€€€€€™½È½Õ¹ÑÉä¥¸€ ‰%8ˆ°€‰ULˆ°€‰ˆ°€‰ˆ¤4(€€€€€€€€€€€t°4(€€€€€€€€¤4(€€€€€€€Í•±˜¹‘…Ñ…‰…Í”¹½µµ¥Ğ ¤4(€€€€€€€İ¥Ñ Á…Ñ  ‰…É••É}µ…É­•Ğ¹É•™É•Í¡}¥¹Í¥¡ÑÌˆ¤…ÌÉ•™É•Í è4(€€€€€€€€€€€½Õ¹Ğ€ôÉ•™É•Í¡}ÍÑ…±•}¥¹Í¥¡ÑÌ 4(€€€€€€€€€€€€€€€Í•±˜¹‘…Ñ…‰…Í”°4(€€€€€€€€€€€€€€€€‰Ñ•ÍĞµ­•äˆ°4(€€€€€€€€€€€€€€€±…µ‰‘„…É••É}¥èIIMlÁt¥˜…É••É}¥€ôôIIMlÁul‰¥‰t•±Í”9½¹”°4(€€€€€€€€€€€€¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑÅÕ…°¡½Õ¹Ğ°€Ì¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑÅÕ…°¡É•™É•Í ¹…±±}½Õ¹Ğ°€Ì¤4(4(€€€‘•˜Ñ•ÍÑ}…¡•}•áÁ¥Éå}¥Í}Í•Ù•¹}‘…åÍ}…¹‘}¥¹Ù…±¥‘}‘…Ñ•Í}…É•}ÍÑ…±”¡Í•±˜¤è4(€€€€€€€¹½Ü€ô‘…Ñ•Ñ¥µ” ÈÀÈØ°€ÄÄ°€ÈÈ°Ñé¥¹™¼õÑ¥µ•é½¹”¹ÕÑŒ¤4(€€€€€€€Í¥á}‘…åÍ}½±€ô€¡¹½Ü€´Ñ¥µ•‘•±Ñ„¡‘…åÌôØ¤¤¹¥Í½™½Éµ…Ğ ¤4(€€€€€€€•¥¡Ñ}‘…åÍ}½±€ô€¡¹½Ü€´Ñ¥µ•‘•±Ñ„¡‘…åÌôà¤¤¹¥Í½™½Éµ…Ğ ¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑ…±Í”¡…¡•‘}¥¹Í¥¡Ñ}¥Í}ÍÑ…±”¡Í¥á}‘…åÍ}½±°¹½Ü¤¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑQÉÕ”¡…¡•‘}¥¹Í¥¡Ñ}¥Í}ÍÑ…±”¡•¥¡Ñ}‘…åÍ}½±°¹½Ü¤¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑQÉÕ”¡…¡•‘}¥¹Í¥¡Ñ}¥Í}ÍÑ…±” ‰¹½Ğ„‘…Ñ”ˆ°¹½Ü¤¤4(€€€€€€€Í•±˜¹…ÍÍ•ÉÑQÉÕ”¡…¡•‘}¥¹Í¥¡Ñ}¥Í}ÍÑ…±”¡9½¹”°¹½Ü¤¤4(4(4)¥˜}}¹…µ•}|€ôô€‰}}µ…¥¹}|ˆè4(€€€Õ¹¥ÑÑ•ÍĞ¹µ…¥¸ ¤4