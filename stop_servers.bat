@echo off
echo Stopping neocGPT Servers...
echo.

REM Stop backend server (running on port 8001)
echo Stopping backend server on port 8001...
for /f "tokens=5" %%a in ('netstat -aon ^| find ":8001" ^| find "LISTENING"') do (
    echo Killing process %%a...
    taskkill /F /PID %%a >nul 2>&1
)

REM Stop frontend server (running on port 3000)
echo Stopping frontend server on port 3000...
for /f "tokens=5" %%a in ('netstat -aon ^| find ":3000" ^| find "LISTENING"') do (
    echo Killing process %%a...
    taskkill /F /PID %%a >nul 2>&1
)

echo.
echo All neocGPT servers stopped successfully!
timeout /t 2 /nobreak >nul