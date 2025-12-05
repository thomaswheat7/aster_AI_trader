@echo off
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Running environment diagnostics...
python diagnose_env_loading.py

echo.
echo Press any key to exit...
pause > nul
