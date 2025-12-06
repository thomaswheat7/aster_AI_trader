@echo off
echo Running Opus Strategist Test...
echo.

call venv\Scripts\activate.bat
python test_opus_strategist.py

echo.
echo Test complete!
pause
