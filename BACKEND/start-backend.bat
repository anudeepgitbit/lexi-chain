@echo off
REM Quick startup script for LexiChain Backend
REM Checks if MongoDB is running and starts backend

setlocal enabledelayedexpansion

cls
echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   LexiChain Backend Quick Start                         ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python or activate your virtual environment.
    pause
    exit /b 1
)

REM Run the diagnostic
echo 🔍 Checking services...
python check_services.py
echo.

REM Start the backend
echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   Starting Backend Server                               ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo 🚀 Starting FastAPI server on http://localhost:8000
echo    📚 API Docs:  http://localhost:8000/docs
echo    📖 ReDoc:     http://localhost:8000/redoc
echo.

python run.py

pause
