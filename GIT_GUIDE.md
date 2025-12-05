# Git Quick Reference Guide

## Your Repository Setup

**Status**: ✅ Git initialized and first commit created
**Branch**: main
**Remote**: origin (already configured)
**Latest Commit**: Phase 0 foundation with Git workflow

---

## Essential Git Commands

### Checking Status

```bash
# See what files have changed
git status

# See a brief summary
git status --short

# See what files are being tracked
git ls-files
```

### Making Commits (After Each Phase Milestone)

```bash
# 1. Check what changed
git status

# 2. Stage files you want to commit
git add <file>                    # Add specific file
git add .                         # Add all changes (use carefully!)
git add config/ src/              # Add specific directories

# 3. Review what you're about to commit
git diff --staged

# 4. Create commit with message
git commit -m "[Phase X.Y] Brief description

- What was added/changed
- What was validated
- Any important notes"

# Or for multiline messages (easier):
git commit
# This opens your default editor
```

### Viewing History

```bash
# See recent commits
git log

# See last commit with changes
git log -1 --stat

# See just commit messages
git log --oneline

# See changes in a specific commit
git show <commit-hash>
```

### Working with Remote Repository

```bash
# Push your commits to GitHub/GitLab
git push

# Pull latest changes (if collaborating)
git pull

# See remote URL
git remote -v
```

### Undoing Changes (Use with Caution!)

```bash
# Discard changes in a file (before staging)
git restore <file>

# Unstage a file (keep changes)
git restore --staged <file>

# Undo last commit but keep changes
git reset --soft HEAD~1

# See what would be ignored
git check-ignore -v <file>
```

---

## Your Commit Workflow

### After Completing a Phase Milestone:

1. **Run verification scripts** to confirm everything works
   ```bash
   # Example for Phase 1A:
   python verify_aster_client.py
   ```

2. **Check what changed**
   ```bash
   git status
   ```

3. **Stage the changes**
   ```bash
   git add src/data/aster_client.py
   git add src/data/aster_websocket.py
   git add tests/test_aster_client.py
   # etc...
   ```

4. **Create the commit** following the format in docs/Architect.md
   ```bash
   git commit -m "[Phase 1A] Aster DEX connector operational

   - REST client with HMAC SHA256 authentication
   - WebSocket client with auto-reconnect
   - OHLCV data fetching validated (5m, 1h, 4h, 1d)
   - Funding rate fetcher working
   - Data stored to SQLite market_data.db"
   ```

5. **Push to remote** (optional, for backup)
   ```bash
   git push
   ```

---

## Important Files (Already Configured)

### .gitignore
Prevents committing sensitive/generated files:
- ✅ `.env` (API keys) - **NEVER commit this!**
- ✅ `venv/` (virtual environment)
- ✅ `*.db` (database files)
- ✅ `state/*.json` (runtime state)
- ✅ `logs/` (log files)
- ✅ `__pycache__/` (Python cache)

### .env
Contains your API keys - **stays local only**

To verify it's ignored:
```bash
git check-ignore .env
# Should output: .env
```

---

## Commit Schedule (Per Architect.md)

| Phase | Commit Point |
|-------|-------------|
| **Phase 0** | ✅ Done - Foundation complete, APIs verified |
| **Phase 1A** | After Aster DEX connector validated |
| **Phase 1B** | After CAPIVIX integration validated |
| **Phase 1C** | After FRED calendar fetching releases |
| **Phase 1D** | After RSS pipeline functional |
| **Phase 2A** | After context bridge validated |
| **Phase 2B** | After Haiku Scout operational |
| **Phase 2C** | After Sonnet tactical adjustments validated |
| **Phase 2D** | After Opus strategic forecasting operational |
| **Phase 2E** | After escalation flow tested |
| **Phase 3A** | After exchange adapter validated |
| **Phase 3B** | After strategy logic complete |
| **Phase 3C** | After risk management validated |
| **Phase 4** | After full integration and paper trading |
| **Phase 5** | After 7-day dry-run and live deployment |

---

## Troubleshooting

### "Nothing added to commit"
You forgot to stage files:
```bash
git add <files>
```

### "Your branch is ahead of 'origin/main'"
You have local commits not pushed:
```bash
git push
```

### "LF will be replaced by CRLF" warning
Normal on Windows, Git auto-converts line endings. Ignore this.

### Committed .env file by accident!
**URGENT FIX:**
```bash
# Remove from this commit (if you haven't pushed yet)
git reset --soft HEAD~1
git restore --staged .env
git commit -m "Your message"

# If already pushed to GitHub - ROTATE YOUR API KEYS IMMEDIATELY
# Then:
git rm --cached .env
git commit -m "Remove .env from tracking"
git push
```

### Want to see what's in .gitignore
```bash
cat .gitignore
```

---

## Next Steps

1. ✅ Phase 0 complete and committed
2. **Ready for Phase 1A**: Build Aster DEX client
3. After Phase 1A validation, create next commit
4. Continue this cycle for each phase

---

## Getting Help

- Git basics: `git help <command>`
- Your workflow: See `docs/Architect.md` Section 6
- Common issues: See `TROUBLESHOOTING.md`

**Remember**: Commit after validation, not during development!
