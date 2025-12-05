@echo off
REM Quick script to run API verification with virtual environment activated

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Running API verification...
python verify_apis.py

echo.
pause
