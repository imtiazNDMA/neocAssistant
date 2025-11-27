@echo off
title Ollama Diagnostics
color 0C
echo ========================================
echo    Ollama Connection Diagnostics
echo ========================================
echo.

echo [Step 1] Checking if Ollama is installed...
where ollama >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Ollama NOT found in PATH
    echo.
    echo Please install Ollama first:
    echo 1. Go to https://ollama.com/download
    echo 2. Download and run the installer
    echo 3. Restart your computer
    echo 4. Run this script again
    echo.
    pause
    exit /b 1
) else (
    echo ✅ Ollama found in PATH
    for /f "tokens=*" %%i in ('ollama --version') do echo    Version: %%i
)

echo.
echo [Step 2] Checking if Ollama service is running...
netstat -an | findstr :11434 >nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Ollama service is NOT running on port 11434
    echo.
    echo Starting Ollama service...
    start "Ollama Service" ollama serve
    echo Waiting 10 seconds for service to start...
    timeout /t 10 /nobreak >nul
    
    REM Check again
    netstat -an | findstr :11434 >nul
    if %ERRORLEVEL% NEQ 0 (
        echo ❌ Ollama service failed to start
        echo.
        echo Manual steps:
        echo 1. Open Command Prompt as Administrator
        echo 2. Run: ollama serve
        echo 3. Keep that window open
        echo 4. Run this script again in another window
        echo.
        pause
        exit /b 1
    ) else (
        echo ✅ Ollama service is now running
    )
) else (
    echo ✅ Ollama service is running on port 11434
)

echo.
echo [Step 3] Testing Ollama connection...
ollama list >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Cannot connect to Ollama API
    echo.
    echo Troubleshooting:
    echo - Check if Ollama service is running (see Step 2)
    echo - Try restarting Ollama service
    echo - Check firewall/antivirus blocking port 11434
    echo - Restart computer if recently installed
    echo.
    pause
    exit /b 1
) else (
    echo ✅ Ollama API is responding
)

echo.
echo [Step 4] Checking available models...
echo Available models:
ollama list
echo.

echo [Step 5] Testing model download...
ollama list | findstr "llama3.2:3b" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ llama3.2:3b model not found
    echo Downloading llama3.2:3b (this may take several minutes)...
    echo.
    ollama pull llama3.2:3b
    if %ERRORLEVEL% NEQ 0 (
        echo ❌ Failed to download model
        echo.
        echo Try manually:
        echo   ollama pull llama3.2:3b
        echo.
        pause
        exit /b 1
    ) else (
        echo ✅ Successfully downloaded llama3.2:3b
    )
) else (
    echo ✅ llama3.2:3b model is available
)

echo.
echo [Step 6] Testing model functionality...
echo Testing model with a simple prompt...
ollama run llama3.2:3b "Say hello" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Model test failed
    echo.
    echo This could indicate:
    echo - Model corruption
    echo - Insufficient RAM
    echo - Ollama service issues
    echo.
    pause
    exit /b 1
) else (
    echo ✅ Model is working correctly
)

echo.
echo ========================================
echo           ALL CHECKS PASSED!
echo ========================================
echo.
echo Ollama is fully configured and ready!
echo.
echo You can now:
echo 1. Run: start_neocGPT.bat
echo 2. Choose option 4 (Start Both Servers)
echo 3. Access neocGPT at http://localhost:3000
echo.
echo If you still get connection errors:
echo - Make sure Ollama service stays running
echo - Check Windows Firewall settings
echo - Try running as Administrator
echo.
pause