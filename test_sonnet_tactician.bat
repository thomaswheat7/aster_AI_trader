@echo off
echo Running Sonnet Tactician Test...
echo.

call venv\Scripts\activate.bat
python test_sonnet_tactician.py

echo.
echo Test complete!
pause
