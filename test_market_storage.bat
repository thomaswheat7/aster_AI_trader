@echo off
echo ========================================
echo   Testing Market Data Storage
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the test
python test_market_storage.py

REM Keep window open to see results
echo.
echo ========================================
pause
