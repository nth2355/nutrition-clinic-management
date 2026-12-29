@echo off
setlocal

cd /d "%~dp0frontend"

if not exist "node_modules" (
    echo Installing frontend dependencies...
    call npm.cmd install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        pause
        exit /b 1
    )
)

echo Starting NurtureCare frontend at http://127.0.0.1:8443
call npm.cmd run dev -- --host 127.0.0.1 --port 8443

if errorlevel 1 pause
