# Quick Fix Guide - Start Here! 🚀

## Problem

You're seeing: `ModuleNotFoundError: No module named 'pydantic_settings'`

This means the dependencies didn't install properly.

---

## Solution (Choose One)

### ⚡ FASTEST: Run Quick Fix Script

**Just double-click this file:**
```
quick_fix.bat
```

This will:
1. ✅ Activate virtual environment
2. ✅ Install missing packages (pydantic-settings, aiofiles, feedparser)
3. ✅ Initialize databases
4. ✅ Test everything works

**Duration:** 2-3 minutes

---

### 🔧 THOROUGH: Complete Reinstall

If quick fix doesn't work, do a clean reinstall:

**1. Delete the old virtual environment:**
```powershell
Remove-Item -Recurse -Force venv
```

**2. Run setup again:**
```
setup.bat
```

**3. After it finishes, check it worked:**
```
check_venv.bat
```

---

## How to Verify It's Fixed

### Test 1: Check Virtual Environment

Run:
```
check_venv.bat
```

You should see:
```
✓ pydantic_settings is installed
✓ aiofiles is installed
✓ feedparser is installed
```

### Test 2: Run API Verification

Run:
```
run_verify.bat
```

This will test all your API connections.

---

## Understanding Virtual Environments

### What is a Virtual Environment?

A virtual environment (venv) is an isolated Python environment that keeps this project's packages separate from your system Python.

### How to Know It's Activated

**Before activation:**
```
PS C:\Users\Treemolo\Desktop\Crypto_Bot>
```

**After activation:**
```
(venv) PS C:\Users\Treemolo\Desktop\Crypto_Bot>
```

Notice the `(venv)` at the beginning!

### How to Activate Manually

**In PowerShell:**
```powershell
venv\Scripts\Activate.ps1
```

**In CMD:**
```cmd
venv\Scripts\activate.bat
```

**In Git Bash:**
```bash
source venv/Scripts/activate
```

If you get an execution policy error in PowerShell:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Common Issues

### Issue: "Cannot be loaded because running scripts is disabled"

**Solution:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try activating again.

### Issue: "pip is not recognized"

**Solution:**
```cmd
python -m pip install --upgrade pip
```

### Issue: Virtual environment folder is huge (>500MB)

This is normal! Virtual environments include a copy of Python and all packages.

---

## Step-by-Step Manual Fix

If scripts don't work, here's the manual process:

**1. Open Command Prompt (CMD) as Administrator**

**2. Navigate to project:**
```cmd
cd C:\Users\Treemolo\Desktop\Crypto_Bot
```

**3. Activate virtual environment:**
```cmd
venv\Scripts\activate.bat
```

You should see `(venv)` appear.

**4. Upgrade pip:**
```cmd
python -m pip install --upgrade pip
```

**5. Install critical packages:**
```cmd
pip install pydantic>=2.5.3
pip install pydantic-settings>=2.1.0
pip install aiofiles>=23.0.0
pip install python-dotenv>=1.0.0
pip install feedparser>=6.0.11
pip install fredapi>=0.5.2
pip install anthropic>=0.40.0
```

**6. Initialize databases:**
```cmd
python src\utils\init_databases.py
```

**7. Test it worked:**
```cmd
python -c "from pydantic_settings import BaseSettings; print('Success!')"
```

---

## After Everything Works

1. **Edit `.env` file** with your API keys:
   - `ANTHROPIC_API_KEY`
   - `ASTER_API_KEY` + `ASTER_API_SECRET`
   - `COINAPI_API_KEY`
   - `FRED_API_KEY`

2. **Run API verification:**
   ```
   run_verify.bat
   ```

3. **You're ready for Phase 1!** 🎉

---

## Quick Reference: Batch Files

| File | What It Does |
|------|--------------|
| `setup.bat` | Full setup (clean install) |
| `quick_fix.bat` | ⚡ Install missing dependencies (FASTEST) |
| `check_venv.bat` | Check if venv is working |
| `run_verify.bat` | Test API connections |
| `install_dependencies.bat` | Install all packages |

---

## Still Stuck?

1. Check `TROUBLESHOOTING.md` for detailed solutions
2. Make sure Python 3.11+ is installed: `python --version`
3. Try running CMD as Administrator
4. Check antivirus isn't blocking pip

---

**TL;DR: Just run `quick_fix.bat` and you should be good to go!** ⚡
