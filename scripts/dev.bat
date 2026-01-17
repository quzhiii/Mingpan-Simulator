@echo off
REM Xianxia World Engine - Development Server Startup
REM Starts both backend (FastAPI) and frontend (Vite) in development mode

setlocal enabledelayedexpansion

echo ===================================
echo Xianxia World Engine - Dev Server
echo ===================================
echo.

REM Check if Python is available
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python not found in PATH
    exit /b 1
)

REM Check if Node.js is available
node --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [WARNING] Node.js not found, frontend will not start
    echo [INFO] Install Node.js from https://nodejs.org/
    echo.
    echo Starting backend only...
    echo.
    cd /d "%~dp0..\backend"
    python -m pip install -q -r requirements.txt 2>nul
    python main.py
    exit /b 0
)

REM Get project root
set SCRIPT_DIR=%~dp0
set PROJECT_ROOT=%SCRIPT_DIR%..

REM Install backend dependencies
echo [1/2] Installing backend dependencies...
cd /d "%PROJECT_ROOT%\backend"
python -m pip install -q -r requirements.txt

REM Check if frontend exists
if not exist "%PROJECT_ROOT%\frontend" (
    echo [WARNING] Frontend directory not found
    echo.
    echo Starting backend only...
    echo.
    python main.py
    exit /b 0
)

REM Start both backend and frontend
echo [2/2] Starting development servers...
echo.
echo Backend: http://127.0.0.1:8000
echo API Docs: http://127.0.0.1:8000/docs
echo.
echo Press Ctrl+C to stop both servers
echo.

REM Start backend in background
start /B python main.py

REM Wait a bit for backend to start
timeout /t 2 /nobreak >nul

REM Start frontend
cd /d "%PROJECT_ROOT%\frontend"
if exist "package.json" (
    if not exist "node_modules" (
        echo Installing frontend dependencies...
        call npm install
    )
    echo.
    echo Frontend: http://127.0.0.1:5173
    echo.
    call npm run dev
) else (
    echo [WARNING] Frontend not initialized
    echo.
    echo Backend running at: http://127.0.0.1:8000
    echo.
    pause
)
