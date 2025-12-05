"""Diagnose environment variable loading to find where FMP key is coming from."""
import os
from pathlib import Path

print("\n" + "="*70)
print("  Environment Variable Loading Diagnostics")
print("="*70 + "\n")

# 1. Check system environment variables BEFORE loading .env
print("1. System Environment Variables (before .env loading):")
print("-" * 70)
fred_sys = os.environ.get('FRED_API_KEY')
if fred_sys:
    print(f"   FRED_API_KEY found in system environment:")
    print(f"   Value: {fred_sys[:8]}...{fred_sys[-8:]} (length: {len(fred_sys)})")
    print(f"   ⚠ This is likely the FMP key you're seeing!")
else:
    print("   FRED_API_KEY not found in system environment")

print()

# 2. Read .env file directly
print("2. Contents of .env file:")
print("-" * 70)
env_path = Path(__file__).parent / '.env'

if env_path.exists():
    with open(env_path, 'r') as f:
        lines = f.readlines()

    for line in lines:
        line = line.strip()
        if line.startswith('FRED_API_KEY='):
            key_value = line.split('=', 1)[1]
            print(f"   Found in .env: {key_value[:8]}...{key_value[-8:]} (length: {len(key_value)})")
            break
else:
    print("   ⚠ .env file not found!")

print()

# 3. Test python-dotenv loading
print("3. After python-dotenv loads .env:")
print("-" * 70)

from dotenv import load_dotenv

# Try loading with override=True (should replace system vars)
load_dotenv(override=True)

fred_after = os.getenv('FRED_API_KEY')
if fred_after:
    print(f"   FRED_API_KEY after load_dotenv(override=True):")
    print(f"   Value: {fred_after[:8]}...{fred_after[-8:]} (length: {len(fred_after)})")
else:
    print("   FRED_API_KEY not found after loading")

print()

# 4. Compare values
print("4. Analysis:")
print("-" * 70)

if fred_sys and fred_after:
    if fred_sys == fred_after:
        print("   ❌ System environment variable is NOT being overridden!")
        print("   The FMP key from your system environment is persisting.")
        print()
        print("   CAUSE: Windows system environment variable is set to FMP key")
        print()
        print("   SOLUTION:")
        print("   1. Remove FRED_API_KEY from Windows environment variables:")
        print("      - Open Start → 'Environment Variables'")
        print("      - Look in both 'User variables' and 'System variables'")
        print("      - Delete FRED_API_KEY if it exists")
        print("      - Restart terminal/IDE")
        print()
        print("   2. OR force override in your code:")
        print("      In config/settings.py, after load_dotenv() call:")
        print("      os.environ['FRED_API_KEY'] = os.getenv('FRED_API_KEY_OVERRIDE')")
    else:
        print("   ✓ System variable was successfully overridden")
        print("   The .env file value is now loaded")
elif fred_sys and not fred_after:
    print("   ⚠ System variable existed but disappeared after load_dotenv")
elif not fred_sys and fred_after:
    print("   ✓ No system variable conflict, .env loaded correctly")
else:
    print("   ❌ No FRED_API_KEY found anywhere!")

print()

# 5. Check all environment variables for anything related to FRED or FMP
print("5. All FRED/FMP related environment variables:")
print("-" * 70)

for key, value in os.environ.items():
    if 'FRED' in key.upper() or 'FMP' in key.upper():
        print(f"   {key} = {value[:8]}...{value[-8:] if len(value) > 16 else ''} (length: {len(value)})")

print()

# 6. Test settings.py loading
print("6. Testing config/settings.py loading:")
print("-" * 70)

try:
    # Add project root to path
    import sys
    sys.path.insert(0, str(Path(__file__).parent))

    from config.settings import settings

    if settings.FRED_API_KEY:
        print(f"   settings.FRED_API_KEY: {settings.FRED_API_KEY[:8]}...{settings.FRED_API_KEY[-8:]} (length: {len(settings.FRED_API_KEY)})")
    else:
        print("   settings.FRED_API_KEY is empty")
except Exception as e:
    print(f"   ❌ Error loading settings: {e}")

print()
print("="*70)
print("  End of Diagnostics")
print("="*70)
print()
