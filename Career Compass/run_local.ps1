$ErrorActionPreference = 'Stop'

$projectRoot = $PSScriptRoot
$desktopPython = Join-Path $env:USERPROFILE 'Desktop\Career Compass\.venv\Scripts\python.exe'
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
$pythonPath = $null

foreach ($candidate in @($projectPython, $desktopPython)) {
    if (Test-Path -LiteralPath $candidate) {
        & $candidate -c 'import flask' *> $null
        if ($LASTEXITCODE -eq 0) {
            $pythonPath = $candidate
            break
        }
    }
}

if (-not $pythonPath) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        & $launcher.Source -3 -c 'import flask' *> $null
        if ($LASTEXITCODE -eq 0) {
            Push-Location $projectRoot
            try {
                & $launcher.Source -3 app.py
                exit $LASTEXITCODE
            }
            finally {
                Pop-Location
            }
        }
    }

    throw 'Python with Flask was not found. Follow the Python setup steps in README.md, then run this script again.'
}

if (-not $env:PORT) {
    $env:PORT = '5050'
}

Push-Location $projectRoot
try {
    & $pythonPath app.py
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
