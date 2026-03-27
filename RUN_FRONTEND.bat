@echo off
REM Start Place Verification System - FastAPI Backend + Professional Frontend
REM This script starts the FastAPI backend on port 8000

echo ═══════════════════════════════════════════════════════════
echo Place Verification System - Startup
echo ═══════════════════════════════════════════════════════════
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

echo ✓ Python found
echo.

REM Check if required packages are installed
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install requirements
        echo Please check requirements.txt and try again
        pause
        exit /b 1
    )
)

echo ✓ Dependencies verified
echo.

echo Starting FastAPI Backend...
echo http://localhost:8000/frontend/
echo.

REM Start the server
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload

pause
