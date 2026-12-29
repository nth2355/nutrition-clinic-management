@echo off
setlocal

cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Backend virtual environment not found: backend\.venv
    echo Create it with: py -3.12 -m venv .venv
    echo Then install dependencies with: .venv\Scripts\python.exe -m pip install -e ".[test]"
    pause
    exit /b 1
)

if not exist ".env" (
    echo [ERROR] backend\.env not found.
    echo Copy backend\.env.example to backend\.env and configure DATABASE_URL.
    pause
    exit /b 1
)

echo Starting NurtureCare backend at http://127.0.0.1:8100
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8100 --reload

if errorlevel 1 pause
