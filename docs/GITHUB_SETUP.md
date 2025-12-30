# GitHub Setup Guide

Complete guide to push your Stock Market Trading Signals codebase to GitHub.

Repository: https://github.com/krishna11-dot/Stock-Market-Trading-Signals

---

## Prerequisites

**Check if Git is installed:**
```bash
git --version
```

If not installed, download from: https://git-scm.com/downloads

---

## Step 1: Configure Git (First Time Only)

**Set your name and email:**
```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"

# Verify configuration
git config --list
```

**What this does:**
- Sets your identity for commits
- Appears in commit history on GitHub
- Required before making commits

---

## Step 2: Initialize Local Repository

**Navigate to your project folder:**
```bash
cd c:\Users\krish\Downloads\stock-market-trading-signals
```

**Initialize Git repository:**
```bash
git init
```

**What this does:**
- Creates a `.git` folder (hidden)
- Makes this folder a Git repository
- Starts tracking changes

---

## Step 3: Create .gitignore File

**What is .gitignore:**
- Tells Git which files to ignore
- Prevents sensitive data from being uploaded
- Keeps repository clean (no temporary files)

**Create .gitignore file in project root:**
```
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
.venv/
ENV/
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
stock-market-trading-signals/
.venv/
venv/
ENV/

# Environment Variables (IMPORTANT - Contains passwords)
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Logs
*.log
logs/
backend/logs/

# Database
*.db
*.sqlite
*.sqlite3

# OS
.DS_Store
Thumbs.db

# Jupyter Notebook
.ipynb_checkpoints

# Test coverage
htmlcov/
.coverage
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover

# Model files (too large for GitHub)
*.pkl
*.h5
*.joblib

# Data files (optional - if data is large)
# data/*.csv
# data/*.json
```

**Why this is critical:**
- `.env` contains database password
- Never commit passwords to GitHub
- Virtual environment is huge (100+ MB)
- Logs contain sensitive information

---

## Step 4: Add Files to Git

**Check current status:**
```bash
git status
```

This shows:
- Files Git is tracking (green)
- Files Git is not tracking (red)
- Files changed but not committed

**Add all files to staging:**
```bash
git add .
```

The `.` means "add everything in current folder"

**Alternative - Add specific files:**
```bash
# Add specific file
git add README.md

# Add specific folder
git add backend/

# Add all Python files
git add *.py
```

**Verify what's staged:**
```bash
git status
```

Now files should be green (staged for commit)

---

## Step 5: Create First Commit

**Commit staged files:**
```bash
git commit -m "Initial commit: Stock Trading Signal System with ARIMA analysis"
```

**What `-m` means:**
- `-m` = message
- Commit message describes what changed
- Required for every commit

**Good commit messages:**
```bash
git commit -m "Add backend API with FastAPI"
git commit -m "Implement ARIMA model with walk-forward validation"
git commit -m "Fix database connection pooling issue"
git commit -m "Add comprehensive documentation for interviews"
```

**Bad commit messages:**
```bash
git commit -m "Update"
git commit -m "Fix"
git commit -m "Changes"
```

**Verify commit:**
```bash
git log
```

Shows commit history with:
- Commit hash (unique ID)
- Author name and email
- Date and time
- Commit message

---

## Step 6: Connect to GitHub Repository

**Add remote repository:**
```bash
git remote add origin https://github.com/krishna11-dot/Stock-Market-Trading-Signals.git
```

**What this does:**
- Links your local repo to GitHub repo
- `origin` is the default name for remote
- Now you can push/pull from GitHub

**Verify remote:**
```bash
git remote -v
```

Should show:
```
origin  https://github.com/krishna11-dot/Stock-Market-Trading-Signals.git (fetch)
origin  https://github.com/krishna11-dot/Stock-Market-Trading-Signals.git (push)
```

---

## Step 7: Push to GitHub

**Set default branch name (if needed):**
```bash
git branch -M main
```

**What this does:**
- Renames current branch to `main`
- GitHub uses `main` as default (not `master`)

**Push code to GitHub:**
```bash
git push -u origin main
```

**What `-u origin main` means:**
- `-u` = set upstream (remember this branch)
- `origin` = remote name
- `main` = branch name

After first push, you can just use:
```bash
git push
```

**Authentication:**
You'll be prompted for GitHub credentials:

**Option 1: Personal Access Token (Recommended)**
1. Go to GitHub.com → Settings → Developer settings
2. Personal access tokens → Tokens (classic)
3. Generate new token
4. Select scopes: `repo` (all permissions)
5. Copy token (save it somewhere - you can't see it again)
6. Use token as password when pushing

**Option 2: GitHub CLI**
```bash
gh auth login
```

Follow prompts to authenticate

---

## Step 8: Verify on GitHub

**Open your repository in browser:**
```
https://github.com/krishna11-dot/Stock-Market-Trading-Signals
```

You should see:
- All your files and folders
- README.md displayed on main page
- Commit history
- File tree

---

## Common Git Commands

### Daily Workflow

**1. Check status:**
```bash
git status
```

**2. Add changed files:**
```bash
# Add all changes
git add .

# Add specific file
git add backend/api.py
```

**3. Commit changes:**
```bash
git commit -m "Describe what you changed"
```

**4. Push to GitHub:**
```bash
git push
```

### Viewing History

**See commit log:**
```bash
git log

# Compact view
git log --oneline

# Last 5 commits
git log -5
```

**See what changed:**
```bash
# Changes not staged
git diff

# Changes staged for commit
git diff --staged
```

### Undoing Changes

**Discard changes in working directory:**
```bash
git checkout -- filename.py
```

**Unstage file (keep changes):**
```bash
git reset filename.py
```

**Undo last commit (keep changes):**
```bash
git reset --soft HEAD~1
```

**Undo last commit (discard changes):**
```bash
git reset --hard HEAD~1
```

### Branching

**Create new branch:**
```bash
git branch feature-name
```

**Switch to branch:**
```bash
git checkout feature-name
```

**Create and switch (shortcut):**
```bash
git checkout -b feature-name
```

**Merge branch to main:**
```bash
git checkout main
git merge feature-name
```

**Delete branch:**
```bash
git branch -d feature-name
```

---

## Complete Workflow Example

**Scenario: You added new documentation and want to push it**

```bash
# 1. Check what changed
git status

# Output:
# modified:   README.md
# new file:   docs/GITHUB_SETUP.md

# 2. Add changes
git add docs/GITHUB_SETUP.md README.md

# 3. Commit with descriptive message
git commit -m "Add GitHub setup guide with complete commands"

# 4. Push to GitHub
git push

# 5. Verify on GitHub
# Open https://github.com/krishna11-dot/Stock-Market-Trading-Signals
```

---

## Complete Setup for Your Project

**Run these commands in order:**

```bash
# Navigate to project
cd c:\Users\krish\Downloads\stock-market-trading-signals

# Initialize Git (if not done)
git init

# Add all files
git add .

# Create first commit
git commit -m "Initial commit: Complete Stock Trading Signal System

Features:
- ARIMA-based stock analysis
- FastAPI backend with PostgreSQL
- Automated daily scheduling
- Walk-forward validation
- Trading signal generation
- Comprehensive documentation"

# Add remote
git remote add origin https://github.com/krishna11-dot/Stock-Market-Trading-Signals.git

# Set branch to main
git branch -M main

# Push to GitHub
git push -u origin main
```

---

## Troubleshooting

### Error: "Repository not found"

**Problem:** Remote URL is wrong

**Fix:**
```bash
git remote set-url origin https://github.com/krishna11-dot/Stock-Market-Trading-Signals.git
```

### Error: "Permission denied"

**Problem:** Authentication failed

**Fix:** Use Personal Access Token instead of password

### Error: "Failed to push"

**Problem:** Remote has changes you don't have locally

**Fix:**
```bash
# Pull remote changes first
git pull origin main --rebase

# Then push
git push
```

### Error: "Large files"

**Problem:** Files too large for GitHub (over 100MB)

**Fix:** Add to .gitignore:
```
*.pkl
*.h5
data/*.csv
```

Then remove from Git:
```bash
git rm --cached large_file.pkl
git commit -m "Remove large file"
```

---

## Best Practices

**1. Commit often:**
- Small, focused commits
- Easier to find bugs
- Easier to undo specific changes

**2. Write clear commit messages:**
- Start with verb: "Add", "Fix", "Update"
- Be specific: What changed and why

**3. Use .gitignore:**
- Never commit passwords (.env)
- Never commit virtual environments
- Never commit large data files

**4. Pull before push:**
- Especially if multiple people working
- Avoids conflicts

**5. Use branches for features:**
```bash
# Create feature branch
git checkout -b add-new-indicator

# Work on feature
git add .
git commit -m "Add RSI indicator to analysis"

# Switch back to main
git checkout main

# Merge feature
git merge add-new-indicator
```

---

## Summary

**One-Time Setup:**
1. Install Git
2. Configure user name/email
3. Create .gitignore
4. Initialize repository
5. Connect to GitHub

**Daily Workflow:**
1. Make changes to code
2. `git add .`
3. `git commit -m "Description"`
4. `git push`

**Your Project is Now:**
- Backed up on GitHub
- Version controlled
- Ready to share
- Interview ready

Repository: https://github.com/krishna11-dot/Stock-Market-Trading-Signals
