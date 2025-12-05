@echo off
REM Install dependencies for Hybrid AI Trading System (Windows)

echo ========================================
echo  Dependency Installation
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Upgrade pip
echo [1/3] Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies in order to avoid conflicts
echo.
echo [2/3] Installing core dependencies...
pip install pydantic>=2.5.3 pydantic-settings>=2.1.0
pip install aiofiles>=23.0.0
pip install python-dotenv>=1.0.0
pip install structlog>=24.1.0

echo.
echo [3/3] Installing all remaining dependencies...
pip install -r requirements.txt

echo.
echo ========================================
echo  Installation Complete!
echo ========================================
echo.

REM Test imports
echo Testing critical imports...
python -c "from pydantic_settings import BaseSettings; print('✓ pydantic-settings')" 2>nul && echo ✓ pydantic-settings || echo ❌ pydantic-settings failed
python -c "import anthropic; print('✓ anthropic')" 2>nul && echo ✓ anthropic || echo ❌ anthropic failed (this is OK for now)
python -c "import feedparser; print('✓ feedparser')" 2>nul && echo ✓ feedparser || echo ❌ feedparser failed
python -c "import aiofiles; print('✓ aiofiles')" 2>nul && echo ✓ aiofiles || echo ❌ aiofiles failed

echo.
pause
