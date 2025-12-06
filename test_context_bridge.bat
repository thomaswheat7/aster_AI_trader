@echo off
echo Running Context Bridge Test...
echo.

call venv\Scripts\activate.bat
python test_context_bridge.py

echo.
echo Test complete!
pause
