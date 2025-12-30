# Debugging Journey - What Actually Happened

This document shows the REAL problems we faced while building the backend and how we fixed them. This is exactly what happened during development.

---

## Problem 1: Packages Not Found in Virtual Environment

**What Happened:**
```bash
# Started backend
python start_backend.py

# Got error
ModuleNotFoundError: No module named 'fastapi'
```

**Why This Happened:**
The virtual environment was activated `(stock-market-trading-signals)` but packages were installed in global Python, not inside the virtual environment.

**What We Learned:**
A virtual environment is like a separate Python installation. When you activate it, you need to install packages INSIDE it, not in your system Python.

**The Fix:**
```bash
# Install packages in the virtual environment
uv pip install -r backend\requirements.txt

# Output showed packages installing correctly
Successfully installed fastapi-0.115.6 uvicorn-0.34.0 asyncpg-0.30.0 ...
```

**Command Explanation:**
- `uv pip install` = Install packages using uv package manager
- `-r backend\requirements.txt` = Read package list from requirements.txt file
- Packages now installed in venv at: `c:\Users\krish\Downloads\stock-market-trading-signals\.venv\`

---

## Problem 2: Database Not Initialized (Zombie Processes)

**What Happened:**
```bash
# API endpoint returned
{"status": "unhealthy", "database_connected": false, "error": "Database manager not initialized"}
```

**Why This Happened:**
Old backend processes were still running on port 8000 from previous attempts. They were "zombie processes" blocking the port.

**How We Found This:**
```bash
# Checked what was using port 8000
netstat -ano | findstr :8000

# Output showed multiple Python processes
TCP    0.0.0.0:8000    0.0.0.0:0    LISTENING    10180
TCP    0.0.0.0:8000    0.0.0.0:0    LISTENING    27396
```

**What We Tried (That Didn't Work):**
```bash
# Tried to kill process 10180
taskkill /PID 10180 /F

# Error: Process wouldn't die
ERROR: The process "10180" not found.
```

**The Fix:**
Instead of fighting zombie processes, we changed the backend to use a different port.

```python
# In start_backend.py - Changed port from 8000 to 8001
uvicorn.run(
    "main:app",
    host="0.0.0.0",
    port=8001,  # Changed this
    reload=True
)
```

**Result:**
Backend started successfully on port 8001, avoiding the zombie processes entirely.

**What We Learned:**
Sometimes it's easier to work around a problem than fix it directly. Port conflicts can be avoided by using a different port.

---

## Problem 3: Database Password Wrong

**What Happened:**
```bash
# Triggered analysis
POST http://localhost:8001/api/analysis/trigger

# Got error in logs
asyncpg.exceptions.InvalidPasswordError: password authentication failed for user "postgres"
```

**Why This Happened:**
The `scheduler.py` file was creating a `DatabaseManager` without passing the password. It used the default password "password" instead of reading from `.env` file where we had set password as "admin".

**Code That Caused Problem:**
```python
# In scheduler.py - WRONG
db = DatabaseManager()  # No password provided, uses default "password"
```

**The Fix:**
```python
# Added at top of scheduler.py
from dotenv import load_dotenv
import os
load_dotenv()  # Load .env file

# Fixed database connection
db = DatabaseManager(
    host=os.getenv('DB_HOST', 'localhost'),
    port=int(os.getenv('DB_PORT', 5432)),
    database=os.getenv('DB_NAME', 'trading_signals'),
    user=os.getenv('DB_USER', 'postgres'),
    password=os.getenv('DB_PASSWORD', 'password')  # Now reads from .env
)
```

**What We Learned:**
Environment variables must be explicitly loaded using `load_dotenv()`. Just having a `.env` file is not enough.

---

## Problem 4: yfinance Date Error

**What Happened:**
```bash
# Analysis running, then crashed
TypeError: unsupported operand type(s) for -: 'datetime.datetime' and 'str'
```

**Full Error Context:**
```
Processing RELIANCE.NS
Error processing RELIANCE.NS: unsupported operand type(s) for -: 'datetime.datetime' and 'str'

Processing TCS.NS
No timezone found, symbol may be delisted
```

**Why This Happened:**
The `yfinance` library version 0.2.33 had bugs with:
1. Date handling - it expected datetime objects but we passed strings
2. Timezone detection - it failed for Indian stocks (`.NS` suffix)

**The Fix - Part 1: Convert String Dates**
```python
# In data_loader.py - BEFORE (didn't work)
df = yf.download(symbol, start='2020-11-24', end='2025-11-24')

# AFTER (works)
from datetime import datetime

# Convert string to datetime object
if isinstance(start_date, str):
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
else:
    start_dt = start_date

df = yf.download(symbol, start=start_dt, end=end_dt)
```

**The Fix - Part 2: Upgrade yfinance**
```bash
# Upgrade to latest version
uv pip install --upgrade yfinance

# Before: 0.2.33
# After: 0.2.52 (fixed timezone bugs)
```

**What We Learned:**
Libraries have bugs. Sometimes you need to:
1. Work around the bug (convert data types)
2. Upgrade to a newer version that fixed the bug

---

## Problem 5: Numpy Binary Incompatibility

**What Happened:**
```bash
# After upgrading yfinance, got new error
RuntimeWarning: numpy.dtype size changed, may indicate binary incompatibility.
Expected 96 from C header, got 88 from PyObject
```

**Why This Happened:**
When we upgraded `yfinance`, it also upgraded `numpy` to a newer version. But `statsmodels` (used for ARIMA) was compiled against the OLD numpy version. This created a version mismatch.

**Think of it like:**
- statsmodels was built expecting numpy's "box" to be 96cm wide
- numpy updated and the "box" became 88cm wide
- statsmodels couldn't fit anymore

**The Fix:**
```bash
# Force reinstall all data science packages together
uv pip install --force-reinstall numpy pandas statsmodels scikit-learn

# This rebuilds everything with matching versions
```

**What `--force-reinstall` does:**
- Uninstalls current versions
- Downloads fresh copies
- Compiles them together (ensures compatibility)

**Result:**
All packages now compatible, analysis runs successfully.

**What We Learned:**
When upgrading one package, sometimes you need to rebuild related packages to ensure binary compatibility.

---

## Problem 6: Pydantic Validation Error

**What Happened:**
```bash
# Analysis completed successfully
ANALYSIS COMPLETE - Duration: 304.08s - Stocks: 3/3 - Signals: 760

# But API returned error
GET http://localhost:8001/api/signals/latest
500 Internal Server Error
```

**Full Error:**
```
ResponseValidationError: 3 validation errors for Response
response -> 0 -> conf_lower
  Field required [type=missing, loc=('response', 0, 'conf_lower')]
response -> 0 -> conf_upper
  Field required [type=missing, loc=('response', 0, 'conf_upper')]
response -> 0 -> metadata
  value is not a valid dict [type=type_error.dict, input_value='{"win_rate": 0.47}']
```

**Why This Happened:**
The `SignalResponse` Pydantic model expected:
1. `conf_lower` and `conf_upper` fields (confidence intervals)
2. `metadata` to be a dict

But our ARIMA model didn't save `conf_lower` and `conf_upper`, and PostgreSQL stored `metadata` as a JSON string, not a dict.

**The Fix:**
```python
# In api.py - BEFORE (strict)
class SignalResponse(BaseModel):
    conf_lower: float  # Required field
    conf_upper: float  # Required field
    metadata: dict     # Expected dict

# AFTER (flexible)
class SignalResponse(BaseModel):
    conf_lower: Optional[float] = Field(None)  # Optional, default None
    conf_upper: Optional[float] = Field(None)  # Optional, default None
    metadata: Optional[dict] = Field(None)

    @validator('metadata', pre=True)
    def parse_metadata(cls, v):
        """Convert JSON string to dict if needed."""
        if isinstance(v, str):
            import json
            return json.loads(v)  # Parse string to dict
        return v
```

**What This Does:**
1. `Optional[float]` = Field can be missing or None
2. `@validator` = Custom function that runs before validation
3. `pre=True` = Run BEFORE Pydantic's validation
4. If metadata is a string, parse it to dict first

**Result:**
API now returns signals successfully without validation errors.

**What We Learned:**
Pydantic models should match your actual data, not your ideal data. Use `Optional` for fields that might be missing. Use validators to transform data before validation.

---

## Commands We Used During Debugging

**Virtual Environment:**
```bash
# Activate virtual environment
.venv\Scripts\activate

# Install packages
uv pip install -r backend\requirements.txt
```

**Backend Management:**
```bash
# Start backend
python start_backend.py

# Stop backend
Ctrl + C

# Check if backend is running
curl http://localhost:8001/
```

**Process Management:**
```bash
# Find what's using port 8000
netstat -ano | findstr :8000

# Kill a process (Windows)
taskkill /PID <process_id> /F

# Example
taskkill /PID 10180 /F
```

**Package Management:**
```bash
# Install package
uv pip install <package_name>

# Upgrade package
uv pip install --upgrade <package_name>

# Force reinstall (rebuild)
uv pip install --force-reinstall <package_name>

# Install from requirements.txt
uv pip install -r backend\requirements.txt

# List installed packages
uv pip list
```

**Database Verification:**
```bash
# Check database connection (health check)
curl http://localhost:8001/

# Get latest signals
curl http://localhost:8001/api/signals/latest?limit=10

# Trigger analysis manually
curl -X POST http://localhost:8001/api/analysis/trigger
```

**Logs:**
```bash
# Backend logs appear in terminal where you ran start_backend.py

# Scheduler logs saved to file
cat backend\logs\scheduler.log
```

---

## How Long Each Part Took

**When Things Were FAILING:**
- Analysis would crash after 30 seconds
- Each stock would fail with errors
- No signals saved to database

**When Things Were WORKING:**
- Analysis ran for ~5 minutes (304 seconds)
- Successfully processed all 3 stocks
- Saved 760 signals to database
- API returned signals correctly

**This tells us:**
A working analysis takes much longer because it's actually doing the work (fetching data, training ARIMA models, generating predictions).

---

## Key Takeaways

1. **Virtual environments are isolated** - Packages installed in venv stay in venv
2. **Zombie processes can block ports** - Sometimes easier to use different port
3. **Environment variables must be loaded** - Use `load_dotenv()`
4. **Library bugs exist** - Sometimes upgrade, sometimes work around
5. **Binary compatibility matters** - Reinstall packages together when upgrading
6. **Pydantic validates strictly** - Use `Optional` and validators for flexibility
7. **Success looks different than failure** - Working analysis takes longer (5 min vs 30 sec)

This debugging journey shows that building software is iterative. You hit problems, understand why they happen, fix them, and learn. Each error makes you understand the system better.
