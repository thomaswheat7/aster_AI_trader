"""Check .env file for common formatting issues."""
import os
from pathlib import Path

print("=" * 50)
print("  .env File Checker")
print("=" * 50)
print()

env_path = Path(".env")

if not env_path.exists():
    print("❌ .env file not found!")
    print("   Please create it from .env.example")
    exit(1)

print("✓ .env file exists")
print()

# Read the file
with open(env_path, 'r') as f:
    lines = f.readlines()

issues = []
keys_found = {}

for i, line in enumerate(lines, 1):
    line = line.rstrip('\n\r')

    # Skip comments and empty lines
    if not line or line.startswith('#'):
        continue

    # Check for key=value format
    if '=' not in line:
        issues.append(f"Line {i}: No '=' sign found")
        continue

    key, value = line.split('=', 1)

    # Check for spaces around =
    if key != key.strip():
        issues.append(f"Line {i}: Spaces before '=' in {key}")
    if value != value.strip():
        issues.append(f"Line {i}: Spaces around value in {key}")

    key = key.strip()
    value = value.strip()

    # Store for checking
    keys_found[key] = value

    # Check specific keys
    if key == "FRED_API_KEY" and value:
        if len(value) != 32:
            issues.append(f"Line {i}: FRED_API_KEY must be exactly 32 characters (found {len(value)})")
        if not value.islower() or not value.isalnum():
            issues.append(f"Line {i}: FRED_API_KEY must be lowercase alphanumeric only")

    if key == "ANTHROPIC_API_KEY" and value:
        if not value.startswith('sk-ant-'):
            issues.append(f"Line {i}: ANTHROPIC_API_KEY should start with 'sk-ant-'")

    if key == "COINAPI_API_KEY" and value:
        if len(value) < 20:
            issues.append(f"Line {i}: COINAPI_API_KEY seems too short ({len(value)} chars)")

print("Checking required keys...")
print()

required_keys = {
    "ANTHROPIC_API_KEY": "Anthropic API",
    "COINAPI_API_KEY": "CoinAPI",
    "FRED_API_KEY": "FRED API",
}

for key, name in required_keys.items():
    value = keys_found.get(key, "")
    if not value:
        print(f"⚠ {name:20} NOT SET")
    else:
        # Mask the key
        if len(value) > 8:
            masked = value[:4] + "*" * (len(value) - 8) + value[-4:]
        else:
            masked = "*" * len(value)
        print(f"✓ {name:20} {masked} ({len(value)} chars)")

print()

if issues:
    print("❌ Issues found:")
    print()
    for issue in issues:
        print(f"  • {issue}")
else:
    print("✓ No formatting issues found!")

print()
print("=" * 50)

# Try loading with python-dotenv
try:
    from dotenv import load_dotenv
    load_dotenv()

    print()
    print("Testing if keys load correctly...")
    print()

    for key, name in required_keys.items():
        env_value = os.getenv(key)
        if env_value:
            if len(env_value) > 8:
                masked = env_value[:4] + "*" * (len(env_value) - 8) + env_value[-4:]
            else:
                masked = "*" * len(env_value)
            print(f"✓ {name:20} loads as: {masked}")
        else:
            print(f"❌ {name:20} NOT LOADED")

except ImportError:
    print("⚠ python-dotenv not installed, skipping load test")

print()
