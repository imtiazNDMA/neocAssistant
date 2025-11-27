@echo off
title Ollama Setup for neocGPT
color 0E
echo ========================================
echo    Ollama Setup for neocGPT
echo ========================================
echo.

echo Checking Ollama installation...
where ollama >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Ollama not found in PATH
    echo.
    echo Please install Ollama first:
    echo 1. Download from: https://ollama.com/download
    echo 2. Run the installer
    echo 3. Restart your command prompt
    echo.
    echo After installation, run this script again.
    pause
    exit /b 1
) else (
    echo ✅ Ollama found
)

echo.
echo Checking if Ollama is running...
ollama list >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Ollama is not running
    echo.
    echo Starting Ollama...
    start ollama serve
    echo Waiting for Ollama to start...
    timeout /t 10 /nobreak >nul
    
    REM Check again
    ollama list >nul 2>&1
    if %ERRORLEVEL% NEQ 0 (
        echo ❌ Failed to start Ollama automatically
        echo Please start Ollama manually:
        echo   1. Open Command Prompt as Administrator
        echo   2. Run: ollama serve
        echo   3. Keep it running in the background
        echo.
        pause
        exit /b 1
    ) else (
        echo ✅ Ollama is now running
    )
) else (
    echo ✅ Ollama is already running
)

echo.
echo Checking for required models...
echo Looking for GPT-OSS 120B or compatible models...
ollama list | findstr /i "gpt-oss" >nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ GPT-OSS 120B model not found
    echo.
    echo Downloading a compatible model...
    echo This may take several minutes and requires several GB of space...
    echo.
    
    REM Try to pull a suitable model
    echo Attempting to pull llama3.2:3b (smaller, faster for testing)...
    ollama pull llama3.2:3b
    
    if %ERRORLEVEL% EQU 0 (
        echo ✅ Successfully downloaded llama3.2:3b
        echo.
        echo NOTE: For production use, consider downloading larger models:
        echo   ollama pull llama3.2:8b
        echo   ollama pull llama3.1:8b
        echo   ollama pull qwen2.5:7b
    ) else (
        echo ❌ Failed to download model
        echo Please run manually: ollama pull llama3.2:3b
    )
) else (
    echo ✅ GPT-OSS model found
)

echo.
echo ========================================
echo           Setup Complete!
echo ========================================
echo.
echo Ollama is ready for neocGPT!
echo.
echo Available models:
ollama list
echo.
echo You can now start neocGPT:
echo   start_neocGPT.bat
echo.
pause