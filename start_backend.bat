@echo off
echo Starting neocGPT Backend Server...
echo.

REM Change to backend directory
cd /d "%~dp0backend"

REM Check if UV is installed
where uv >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: UV is not installed or not in PATH
    echo Please install UV first: https://docs.astral.sh/uv/
    echo.
    echo Falling back to python...
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
) else (
    echo Starting server with UV on http://127.0.0.1:8001
    echo Press Ctrl+C to stop the server
    echo.
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
)

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Server failed to start. Please check the errors above.
    pause
)