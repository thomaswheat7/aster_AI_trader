@echo off
echo ========================================
echo   Testing FRED Economic Calendar
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the test
python test_fred.py

REM Keep window open to see results
echo.
echo ========================================
pause
