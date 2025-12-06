@echo off
echo ========================================
echo   Testing CoinAPI BTC Indexes
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the test
python test_coinapi_simple.py

REM Keep window open to see results
echo.
echo ========================================
pause
