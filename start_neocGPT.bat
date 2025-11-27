@echo off
title neocGPT - Disaster Management System
color 0A
echo ========================================
echo    neocGPT Disaster Management System
echo ========================================
echo.
echo Choose an option:
echo.
echo 1. Setup Ollama (Required first time)
echo 2. Diagnose Ollama Connection
echo 3. Start Backend Server
echo 4. Start Frontend Server
echo 5. Start Both Servers
echo 6. Exit
echo.
set /p choice="Enter your choice (1-6): "

if "%choice%"=="1" goto setup_ollama
if "%choice%"=="2" goto diagnose_ollama
if "%choice%"=="3" goto start_backend
if "%choice%"=="4" goto start_frontend
if "%choice%"=="5" goto start_both
if "%choice%"=="6" goto exit
goto invalid_choice

:setup_ollama
echo.
echo Setting up Ollama...
call setup_ollama.bat
goto end

:diagnose_ollama
echo.
echo Diagnosing Ollama connection...
call diagnose_ollama.bat
goto end

:start_backend
echo.
echo Starting Backend Server...
call start_backend.bat
goto end

:start_frontend
echo.
echo Starting Frontend Server...
call start_frontend.bat
goto end

:start_both
echo.
echo Starting Both Servers...
echo Starting Backend in new window...
start "neocGPT Backend" cmd /k call start_backend.bat
timeout /t 3 /nobreak >nul
echo Starting Frontend in new window...
start "neocGPT Frontend" cmd /k call start_frontend.bat
echo.
echo Both servers are starting in separate windows.
echo Backend: http://127.0.0.1:8001
echo Frontend: http://localhost:3000
echo.
pause
goto end

:invalid_choice
echo.
echo Invalid choice. Please try again.
pause
goto start

:exit
exit

:end
echo.
echo Operation completed.
pause