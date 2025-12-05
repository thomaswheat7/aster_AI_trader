@echo off
echo ========================================
echo   Testing Aster DEX Connector
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the test
python test_aster_connector.py

REM Keep window open to see results
echo.
echo ========================================
pause
