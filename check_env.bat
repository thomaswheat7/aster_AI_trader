@echo off
echo Checking .env file format...
echo.

call venv\Scripts\activate.bat
python check_env.py

echo.
pause
