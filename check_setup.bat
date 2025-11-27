@echo off
title neocGPT Setup Verification
color 0B
echo ========================================
echo    neocGPT Setup Verification
echo ========================================
echo.

echo Checking prerequisites...
echo.

REM Check UV
echo [1/4] Checking UV (Python package manager)...
where uv >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ UV not found. Please install from: https://docs.astral.sh/uv/
    set UV_STATUS=ERROR
) else (
    echo ✅ UV found
    set UV_STATUS=OK
)

REM Check Node.js
echo [2/4] Checking Node.js...
where node >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Node.js not found. Please install from: https://nodejs.org/
    set NODE_STATUS=ERROR
) else (
    for /f "tokens=*" %%i in ('node --version') do set NODE_VERSION=%%i
    echo ✅ Node.js found: %NODE_VERSION%
    set NODE_STATUS=OK
)

REM Check npm
echo [3/4] Checking npm...
where npm >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ npm not found. Please install Node.js first
    set NPM_STATUS=ERROR
) else (
    for /f "tokens=*" %%i in ('npm --version') do set NPM_VERSION=%%i
    echo ✅ npm found: %NPM_VERSION%
    set NPM_STATUS=OK
)

REM Check Python (via UV)
echo [4/4] Checking Python...
if "%UV_STATUS%"=="OK" (
    for /f "tokens=*" %%i in ('uv run python --version') do set PYTHON_VERSION=%%i
    echo ✅ Python found: %PYTHON_VERSION%
    set PYTHON_STATUS=OK
) else (
    echo ❌ Python check skipped (UV not available)
    set PYTHON_STATUS=ERROR
)

echo.
echo ========================================
echo           Setup Summary
echo ========================================
echo.

if "%UV_STATUS%"=="OK" if "%NODE_STATUS%"=="OK" if "%NPM_STATUS%"=="OK" if "%PYTHON_STATUS%"=="OK" (
    echo 🎉 All prerequisites are installed!
    echo.
    echo You can now start neocGPT by running:
    echo   start_neocGPT.bat
    echo.
    echo Or start individual servers:
    echo   start_backend.bat    (Backend server)
    echo   start_frontend.bat   (Frontend server)
    echo.
) else (
    echo ⚠️  Some prerequisites are missing. Please install them first.
    echo.
    if "%UV_STATUS%"=="ERROR" echo   • Install UV: https://docs.astral.sh/uv/
    if "%NODE_STATUS%"=="ERROR" echo   • Install Node.js: https://nodejs.org/
    if "%NPM_STATUS%"=="ERROR" echo   • Install Node.js (includes npm): https://nodejs.org/
    echo.
)

echo Press any key to exit...
pause >nul