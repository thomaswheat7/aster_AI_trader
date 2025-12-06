@echo off
echo Running Escalation Coordinator Test...
echo.

call venv\Scripts\activate.bat
python test_escalation_coordinator.py

echo.
echo Test complete!
pause
