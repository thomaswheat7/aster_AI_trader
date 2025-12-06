@echo off
echo Running Haiku Scout Test...
echo.

call venv\Scripts\activate.bat
python test_haiku_scout.py

echo.
echo Test complete!
pause
