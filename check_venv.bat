@echo off
echo ========================================
echo  Virtual Environment Check
echo ========================================
echo.

REM Check if venv exists
if not exist venv (
    echo ERROR: Virtual environment not found!
    echo Please run setup.bat first.
    pause
    exit /b 1
)

echo [1/4] Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo [2/4] Checking Python location...
where python
echo.

echo [3/4] Testing critical imports...
python -c "import sys; print('Python version:', sys.version)"
echo.

python -c "from pydantic_settings import BaseSettings; print('✓ pydantic_settings imported')" 2>nul && (
    echo ✓ pydantic_settings is installed
) || (
    echo ❌ pydantic_settings NOT installed
    echo.
    echo Installing pydantic-settings...
    pip install pydantic-settings>=2.1.0
)

python -c "import aiofiles; print('✓ aiofiles imported')" 2>nul && (
    echo ✓ aiofiles is installed
) || (
    echo ❌ aiofiles NOT installed
    echo.
    echo Installing aiofiles...
    pip install aiofiles>=23.0.0
)

python -c "import feedparser; print('✓ feedparser imported')" 2>nul && (
    echo ✓ feedparser is installed
) || (
    echo ❌ feedparser NOT installed
)

echo.
echo [4/4] Listing installed packages...
pip list | findstr "pydantic anthropic feedparser aiofiles"

echo.
echo ========================================
echo  Check Complete
echo ========================================
echo.
echo If you see errors above, run:
echo   install_dependencies.bat
echo.
pause
