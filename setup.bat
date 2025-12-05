@echo off
REM Setup script for Hybrid AI Trading System (Windows)

echo ========================================
echo  Hybrid AI Trading System - Setup
echo ========================================
echo.

REM Check Python version
python --version
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.11 or higher.
    pause
    exit /b 1
)

REM Create virtual environment
echo [1/4] Creating virtual environment...
if exist venv (
    echo Virtual environment already exists. Removing old one...
    rmdir /s /q venv
)
python -m venv venv

REM Activate virtual environment
echo.
echo [2/4] Installing dependencies...
call install_dependencies.bat

REM Initialize databases
echo.
echo [3/4] Initializing databases...
call venv\Scripts\activate.bat
python src\utils\init_databases.py

REM Create .env if it doesn't exist
echo.
echo [4/4] Creating configuration...
if not exist .env (
    echo Creating .env file from template...
    copy .env.example .env
    echo.
    echo ⚠ WARNING: Please edit .env and add your API keys
) else (
    echo .env file already exists (not overwriting)
)

echo.
echo ========================================
echo  Setup Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Edit .env and add your API keys
echo 2. Run: venv\Scripts\activate
echo 3. Run: python verify_apis.py
echo 4. Start development!
echo.
pause
