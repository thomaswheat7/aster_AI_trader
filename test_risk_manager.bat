@echo off
echo Running Risk Manager Test...
echo.

call venv\Scripts\activate.bat
python test_risk_manager.py

echo.
echo Test complete!
pause
