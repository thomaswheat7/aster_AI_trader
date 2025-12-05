@echo off
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Testing CoinAPI Indexes endpoint...
python test_coinapi_indexes.py

echo.
echo Press any key to exit...
pause > nul
