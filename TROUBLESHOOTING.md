# Troubleshooting Guide

## Common Setup Issues

### 1. Dependency Conflicts

**Symptom:**
```
ERROR: Cannot install -r requirements.txt because these package versions have conflicting dependencies
```

**Solution:**
```bash
# Use the updated setup script
setup.bat

# Or manually:
rmdir /s /q venv
python -m venv venv
venv\Scripts\activate
install_dependencies.bat
```

See `DEPENDENCY_FIX.md` for details.

---

### 2. ModuleNotFoundError: pydantic_settings

**Symptom:**
```
ModuleNotFoundError: No module named 'pydantic_settings'
```

**Solution:**
```bash
venv\Scripts\activate
pip install pydantic-settings>=2.1.0
```

---

### 3. TA-Lib Installation Failed (Windows)

**Symptom:**
```
ERROR: Could not build wheels for TA-Lib
```

**Solution:**

**Option A: Use pre-built wheel**
1. Download from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
2. Choose file matching your Python version (e.g., `TA_Lib‑0.4.28‑cp312‑cp312‑win_amd64.whl` for Python 3.12)
3. Install:
```bash
pip install path\to\downloaded\TA_Lib-0.4.28-cp312-cp312-win_amd64.whl
```

**Option B: Skip TA-Lib for now**
Edit `requirements.txt` and comment out:
```txt
# TA-Lib>=0.4.28  # Install manually later
```

Then run `pip install -r requirements.txt`

---

### 4. Python Not Found

**Symptom:**
```
'python' is not recognized as an internal or external command
```

**Solution:**
1. Install Python 3.11+ from https://www.python.org/downloads/
2. During installation, **check "Add Python to PATH"**
3. Restart terminal
4. Verify: `python --version`

---

### 5. pip Install Hanging

**Symptom:**
Installation seems stuck on "Looking at multiple versions..."

**Solution:**
```bash
# Clear pip cache
pip cache purge

# Upgrade pip
python -m pip install --upgrade pip

# Try again
pip install -r requirements.txt
```

---

### 6. Database Initialization Failed

**Symptom:**
```
Traceback during init_databases.py
```

**Solution:**
```bash
# Ensure pydantic-settings is installed
venv\Scripts\activate
pip install pydantic-settings>=2.1.0 python-dotenv>=1.0.0

# Try again
python src\utils\init_databases.py
```

---

### 7. Permission Denied (data/ directory)

**Symptom:**
```
PermissionError: [Errno 13] Permission denied: 'data/market_data.db'
```

**Solution:**
```bash
# Close any database viewers/connections
# Then:
rmdir /s /q data
mkdir data
python src\utils\init_databases.py
```

---

### 8. API Verification Fails

**Symptom:**
```
❌ Anthropic API failed: Invalid API key
```

**Solution:**
1. Check `.env` file has correct API key
2. Ensure no extra spaces around `=` sign
3. Verify key is valid at https://console.anthropic.com/

**Correct format:**
```env
ANTHROPIC_API_KEY=sk-ant-api03-...
```

**Incorrect format:**
```env
ANTHROPIC_API_KEY = sk-ant-api03-...  # Extra spaces!
ANTHROPIC_API_KEY="sk-ant-api03-..."  # No quotes needed!
```

---

### 9. Virtual Environment Not Activating

**Symptom:**
```
'venv' is not recognized...
```

**Solution:**

**Windows:**
```bash
venv\Scripts\activate.bat
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

**PowerShell (Windows):**
```powershell
venv\Scripts\Activate.ps1
# If execution policy error:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

### 10. Import Errors After Installation

**Symptom:**
```
ModuleNotFoundError: No module named 'anthropic'
```

**Solution:**
```bash
# Ensure virtual environment is activated
venv\Scripts\activate

# Reinstall package
pip install anthropic>=0.40.0

# Verify
python -c "import anthropic; print('OK')"
```

---

## Quick Fixes

### Reset Everything

If nothing works, nuclear option:

```bash
# Backup .env if you've edited it
copy .env .env.backup

# Clean everything
rmdir /s /q venv
rmdir /s /q data
del .env

# Start fresh
setup.bat

# Restore your API keys
# (Edit .env with keys from .env.backup)
```

---

### Check Installation Status

```bash
# Activate venv
venv\Scripts\activate

# Check Python version
python --version
# Should be 3.11 or higher

# Check pip version
pip --version

# List installed packages
pip list

# Check critical imports
python -c "from pydantic_settings import BaseSettings; print('✓ pydantic-settings')"
python -c "import anthropic; print('✓ anthropic')"
python -c "import feedparser; print('✓ feedparser')"
python -c "import aiofiles; print('✓ aiofiles')"
python -c "from fredapi import Fred; print('✓ fredapi')"
```

---

### Database Issues

```bash
# Check if databases exist
dir data\*.db

# Should show:
# market_data.db
# sentiment.db
# econ.db
# performance.db

# If missing, reinitialize:
python src\utils\init_databases.py

# View database contents (requires sqlite3):
sqlite3 data\market_data.db "SELECT name FROM sqlite_master WHERE type='table';"
```

---

## Getting Help

If you're still stuck:

1. **Check Logs:** `logs/system.log`
2. **Check Error Message:** Copy full error text
3. **Check Documentation:**
   - `QUICK_START.md` - Setup guide
   - `DEPENDENCY_FIX.md` - Version conflicts
   - `TODO_USER.md` - User checklist

4. **Common Issues Checklist:**
   - [ ] Python 3.11+ installed
   - [ ] Virtual environment activated
   - [ ] pip upgraded (`python -m pip install --upgrade pip`)
   - [ ] `.env` file exists with API keys
   - [ ] No extra spaces in `.env` file
   - [ ] All dependencies installed (`pip list | grep pydantic`)
   - [ ] Databases initialized (4 .db files in `data/`)

---

## Platform-Specific Notes

### Windows
- Use `venv\Scripts\activate.bat`
- Use backslashes in paths (`data\market_data.db`)
- May need to disable antivirus briefly during pip install

### Linux/Mac
- Use `source venv/bin/activate`
- Use forward slashes in paths (`data/market_data.db`)
- May need `sudo` for certain installations

### Python Version Check

**Windows:**
```bash
python --version
where python
```

**Linux/Mac:**
```bash
python3 --version
which python3
```

If you have multiple Python versions, use specific version:
```bash
python3.11 -m venv venv
```

---

**Last Updated:** December 5, 2024
