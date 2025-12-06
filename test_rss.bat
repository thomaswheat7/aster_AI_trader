@echo off
echo ========================================
echo   Testing RSS News Feed Client
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run the test
python test_rss.py

REM Keep window open to see results
echo.
echo ========================================
pause
