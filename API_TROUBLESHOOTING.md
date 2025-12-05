# API Troubleshooting Guide

## CoinAPI Issues

### Error: 403 Forbidden

**What it means:** The API key doesn't have permission to access the requested data.

**Common Causes:**

1. **API Key Not Activated**
   - After signup, CoinAPI sends an activation email
   - Check your email and click the activation link
   - Wait 5-10 minutes after activation

2. **Free Tier Limitations**
   - Free tier: 100 requests/day
   - Some indexes (like CAPIVIX) may not be available on free tier
   - **Solution:** We'll use alternative volatility measures or upgrade later

3. **IP Restrictions**
   - If you set IP whitelisting in CoinAPI console, your current IP must match
   - Check: Console → API Keys → IP Restrictions
   - **Solution:** Remove IP restrictions for testing

**How to Fix:**

```bash
# Run the enhanced verification
python verify_apis_v2.py
```

The new version will:
- Test a simpler endpoint first (exchanges list)
- Check if CAPIVIX is accessible
- Provide fallback suggestions

**Alternative for Development:**
If CoinAPI doesn't work, we can use:
- ATR (Average True Range) from price data
- Realized volatility calculations
- Volume-based volatility proxies

---

## FRED API Issues

### Error: "not a 32 character alpha-numeric lower-case string"

**What it means:** Your FRED_API_KEY has formatting issues.

**Common Causes:**

1. **Extra Spaces**
   ```env
   # ❌ WRONG
   FRED_API_KEY= abc123...  # Space after =
   FRED_API_KEY =abc123...   # Space before =

   # ✅ CORRECT
   FRED_API_KEY=abc123def456ghi789jkl012mno345
   ```

2. **Key Split Across Lines**
   ```env
   # ❌ WRONG
   FRED_API_KEY=abcd1234efgh5678
   ijkl9012mnop3456

   # ✅ CORRECT (all on one line)
   FRED_API_KEY=abcd1234efgh5678ijkl9012mnop3456
   ```

3. **Quotes Around Key**
   ```env
   # ❌ WRONG
   FRED_API_KEY="abc123..."
   FRED_API_KEY='abc123...'

   # ✅ CORRECT
   FRED_API_KEY=abc123...
   ```

4. **Wrong Key**
   - Make sure you copied the API key, not your user ID
   - FRED keys are exactly 32 characters
   - All lowercase letters and numbers only

**How to Check Your Key:**

```bash
# Run the environment checker
python check_env.py
```

This will tell you:
- Exact character count
- If there are invalid characters
- If there are spaces

**How to Get a New Key:**

1. Go to: https://fred.stlouisfed.org/
2. Login
3. My Account → API Keys
4. Request API Key (if you don't have one)
5. Copy the 32-character key
6. Paste directly into .env with NO spaces

**Example of Correct Format:**
```env
FRED_API_KEY=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

---

## Anthropic API Issues

### Error: 404 Model Not Found

**Status:** ✅ FIXED in `verify_apis_v2.py`

Changed from incorrect model name to correct one:
- ❌ Old: `claude-haiku-4-5-20250929`
- ✅ New: `claude-3-5-haiku-20241022`

### Error: 401 Unauthorized

**Causes:**
1. Invalid API key
2. API key not activated
3. Payment method not added

**Solution:**
1. Go to: https://console.anthropic.com/
2. Settings → API Keys
3. Create new key or verify existing one
4. Add payment method (required even for $5 credit)
5. Copy key to .env (starts with `sk-ant-api03-`)

---

## Quick Diagnostic Steps

### 1. Check .env File Format

Run:
```bash
python check_env.py
```

Look for:
- ✓ All keys present
- ✓ Correct lengths (FRED: 32 chars)
- ✓ No extra spaces
- ❌ Any formatting issues

### 2. Test with Enhanced Verification

Run:
```bash
python verify_apis_v2.py
```

This provides:
- Better error messages
- Specific fix suggestions
- Fallback options

### 3. Check Individual Keys

**FRED:**
```python
python -c "from fredapi import Fred; f = Fred('YOUR_KEY_HERE'); print(f.get_series('GDP').tail())"
```

**CoinAPI:**
```bash
curl -H "X-CoinAPI-Key: YOUR_KEY_HERE" https://rest.coinapi.io/v1/exchanges
```

**Anthropic:**
```python
python -c "from anthropic import Anthropic; c = Anthropic(api_key='YOUR_KEY_HERE'); print(c.messages.create(model='claude-3-5-haiku-20241022', max_tokens=10, messages=[{'role':'user','content':'hi'}]))"
```

---

## Decision Matrix: Can I Proceed?

| Service | Status | Can Proceed with Phase 1? |
|---------|--------|---------------------------|
| FRED | ❌ Failed | ⚠ Maybe (limited econ awareness) |
| RSS Feeds | ✓ Working | ✅ Yes |
| CoinAPI | ❌ Failed | ✅ Yes (use ATR instead) |
| Anthropic | ❌ Failed | ⚠ Need for Phase 2 (AI layer) |
| Aster DEX | ✓ Reachable | ✅ Yes |

**Minimum for Phase 1:**
- ✅ RSS Feeds working (for news data structure)
- ⚠ FRED (can mock for now)
- ⚠ CoinAPI (can use ATR from price data)

**Critical for Phase 2:**
- ✅ Anthropic (required for AI classification)
- ✅ FRED (for economic calendar awareness)

---

## Alternative Solutions

### If CoinAPI Won't Work:

We can calculate volatility from price data:
```python
# Using pandas
returns = df['close'].pct_change()
volatility = returns.rolling(window=30).std() * np.sqrt(365)
```

This gives us:
- Historical volatility instead of implied volatility
- Free and always available
- Slightly different metric but still useful

### If FRED Won't Work:

We can:
1. Manually track economic calendar dates
2. Use alternative economic data APIs
3. Skip economic blackouts initially

### If Anthropic Won't Work:

Options:
1. Fix the API key (most common issue)
2. Use a different AI provider temporarily
3. Build Phase 1 (data layer) first, add AI later

---

## Common .env File Mistakes

### Mistake 1: Copying from Documentation
```env
# ❌ Don't copy the example value!
FRED_API_KEY=your_32_character_key_here

# ✅ Use your actual key
FRED_API_KEY=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6
```

### Mistake 2: Windows Line Endings
If you edited .env in Notepad, it might have `\r\n` endings.

**Fix:** Use VS Code, Notepad++, or run:
```bash
dos2unix .env
```

### Mistake 3: Hidden Characters
Copy-paste can add invisible characters.

**Fix:** Type the key manually or use:
```python
python check_env.py
```

---

## Testing Individual Components

### Test FRED Directly:
```python
import os
os.environ['FRED_API_KEY'] = 'YOUR_KEY_HERE'  # Replace with actual key

from fredapi import Fred
fred = Fred()
data = fred.get_series('GDP')
print(data.tail())
```

### Test CoinAPI Directly:
```python
import requests

headers = {'X-CoinAPI-Key': 'YOUR_KEY_HERE'}
response = requests.get('https://rest.coinapi.io/v1/exchanges', headers=headers)
print(f"Status: {response.status_code}")
print(f"Data: {response.json()[:2]}")  # First 2 exchanges
```

---

## Still Stuck?

1. **Check the log files:**
   ```bash
   type check_env.py.log
   ```

2. **Re-generate all keys:**
   - Sometimes keys get corrupted
   - Generate fresh keys from each service
   - Copy directly from browser (don't email yourself)

3. **Try different .env formats:**
   ```bash
   # Create new .env from scratch
   copy .env .env.backup
   del .env
   notepad .env
   # Manually type each line
   ```

4. **Verify network access:**
   ```bash
   # Can you reach the APIs?
   curl https://fred.stlouisfed.org
   curl https://rest.coinapi.io
   curl https://api.anthropic.com
   ```

---

**Next Steps After Fixing:**

1. Run `python verify_apis_v2.py`
2. Verify all critical services show ✓
3. Proceed with Phase 1 development
4. Add remaining API keys later as needed

---

**Last Updated:** December 5, 2024
