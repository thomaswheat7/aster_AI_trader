@echo off
echo ========================================
echo  Quick Fix - Install Missing Dependencies
echo ========================================
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if activation worked
python -c "import sys; print('Using Python from:', sys.executable)"
echo.

REM Install critical packages that are often missing
echo Installing critical dependencies...
pip install pydantic>=2.5.3
pip install pydantic-settings>=2.1.0
pip install aiofiles>=23.0.0
pip install python-dotenv>=1.0.0
pip install feedparser>=6.0.11

echo.
echo ========================================
echo  Testing Installation
echo ========================================
echo.

python -c "from pydantic_settings import BaseSettings; print('✓ pydantic_settings works')"
python -c "import aiofiles; print('✓ aiofiles works')"
python -c "import feedparser; print('✓ feedparser works')"
python -c "from dotenv import load_dotenv; print('✓ python-dotenv works')"

echo.
echo ========================================
echo  Initializing Databases
echo ========================================
echo.

python src\utils\init_databases.py

echo.
echo ========================================
echo  Fix Complete!
echo ========================================
echo.
echo Now try running:
echo   run_verify.bat
echo.
pause
