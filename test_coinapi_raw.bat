@echo off
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Running raw CoinAPI test...
python test_coinapi_raw.py

echo.
echo Press any key to exit...
pause > nul
