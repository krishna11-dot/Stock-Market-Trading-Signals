# Backend Commands Reference

All commands used to set up, run, and debug the backend system.

---

## Virtual Environment Commands

**Activate Virtual Environment:**
```bash
# Windows
.venv\Scripts\activate

# You'll see (stock-market-trading-signals) in your terminal
```

**Deactivate Virtual Environment:**
```bash
deactivate
```

**Check Which Python You're Using:**
```bash
# Should show path inside .venv folder
which python
# or
where python
```

---

## Package Installation Commands

**Install All Backend Requirements:**
```bash
# From project root
uv pip install -r backend\requirements.txt
```

**Install Individual Package:**
```bash
uv pip install <package_name>

# Examples
uv pip install fastapi
uv pip install uvicorn
uv pip install asyncpg
```

**Upgrade a Package:**
```bash
uv pip install --upgrade <package_name>

# Example (what we used to fix yfinance)
uv pip install --upgrade yfinance
```

**Force Reinstall Packages:**
```bash
# When you have version conflicts
uv pip install --force-reinstall <package_name>

# Example (what we used to fix numpy compatibility)
uv pip install --force-reinstall numpy pandas statsmodels scikit-learn
```

**List Installed Packages:**
```bash
uv pip list
```

**Check Specific Package Version:**
```bash
uv pip show <package_name>

# Example
uv pip show yfinance
# Shows: Version: 0.2.52
```

---

## Backend Server Commands

**Start Backend:**
```bash
# From project root
python start_backend.py

# Backend runs on http://localhost:8001
```

**Stop Backend:**
```
Press Ctrl + C in the terminal
```

**Start with Custom Port:**
```python
# Edit start_backend.py, change port number
uvicorn.run(
    "main:app",
    port=8001  # Change this
)
```

---

## Database Commands

**PostgreSQL Commands (pgAdmin or psql):**

**Connect to Database:**
```sql
-- In pgAdmin: Right-click database -> Query Tool

-- Or use psql command line
psql -U postgres -d trading_signals
```

**Check Tables:**
```sql
-- See all tables
\dt

-- Or
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public';
```

**Count Signals:**
```sql
SELECT COUNT(*) FROM signals;
-- Result: 760
```

**View Recent Signals:**
```sql
SELECT symbol, date, signal, predicted_return, confidence
FROM signals
ORDER BY date DESC
LIMIT 10;
```

**Check Signals Per Stock:**
```sql
SELECT symbol, COUNT(*) as signal_count
FROM signals
GROUP BY symbol;

-- Result:
-- RELIANCE.NS: 253
-- TCS.NS: 253
-- INFY.NS: 253
```

**Delete All Signals (if needed):**
```sql
TRUNCATE TABLE signals;
```

**View Analysis Runs:**
```sql
SELECT run_id, status, start_time, end_time
FROM analysis_runs
ORDER BY run_id DESC;
```

---

## API Testing Commands

**Health Check:**
```bash
# Check if backend is running
curl http://localhost:8001/

# Response:
# {"status": "healthy", "database_connected": true}
```

**Get Latest Signals:**
```bash
# Get 10 most recent signals
curl http://localhost:8001/api/signals/latest?limit=10

# Get 100 signals
curl http://localhost:8001/api/signals/latest?limit=100
```

**Get Signals for Specific Stock:**
```bash
# RELIANCE.NS signals
curl http://localhost:8001/api/signals/RELIANCE.NS

# TCS.NS signals
curl http://localhost:8001/api/signals/TCS.NS
```

**Get Most Recent Signal for a Stock:**
```bash
curl http://localhost:8001/api/signals/symbol/RELIANCE.NS/latest
```

**Trigger Analysis Manually:**
```bash
# POST request to trigger analysis
curl -X POST http://localhost:8001/api/analysis/trigger

# Response:
# {"status": "Analysis triggered", "message": "Stock analysis started in background"}
```

**View API Documentation:**
```bash
# Open in browser
http://localhost:8001/api/docs

# This shows interactive API documentation (Swagger UI)
# You can test endpoints directly from browser
```

---

## Process Management Commands

**Check What's Using a Port:**
```bash
# Windows
netstat -ano | findstr :8001

# Linux/Mac
lsof -i :8001
```

**Kill Process by PID (Process ID):**
```bash
# Windows
taskkill /PID <process_id> /F

# Example
taskkill /PID 10180 /F

# Linux/Mac
kill -9 <process_id>
```

**Find All Python Processes:**
```bash
# Windows
tasklist | findstr python

# Linux/Mac
ps aux | grep python
```

---

## Log Commands

**View Scheduler Logs:**
```bash
# Windows
type backend\logs\scheduler.log

# Linux/Mac
cat backend/logs/scheduler.log

# View last 20 lines
tail -20 backend/logs/scheduler.log

# Follow logs in real-time
tail -f backend/logs/scheduler.log
```

**View Backend Server Logs:**
```bash
# Logs appear in terminal where you ran start_backend.py
# To save logs to file:
python start_backend.py > backend_logs.txt 2>&1
```

---

## Testing Commands

**Test Database Connection:**
```python
# Create test file: test_db.py
import asyncio
from backend.database import DatabaseManager
import os
from dotenv import load_dotenv

load_dotenv()

async def test_connection():
    db = DatabaseManager(
        host=os.getenv('DB_HOST', 'localhost'),
        password=os.getenv('DB_PASSWORD', 'password')
    )
    await db.connect()
    print("Database connected successfully!")

    # Get signal count
    count = await db.pool.fetchval("SELECT COUNT(*) FROM signals")
    print(f"Total signals: {count}")

    await db.close()

asyncio.run(test_connection())
```

Run test:
```bash
python test_db.py
```

**Test ARIMA Analysis Locally:**
```python
# Test individual stock
python -c "
from data.data_loader import fetch_stock_data
from data.preprocessor import preprocess_stock
from models.arima_model import walk_forward_validation

symbol = 'RELIANCE.NS'
df = fetch_stock_data(symbol, '2020-11-24', '2025-11-24')
df_processed = preprocess_stock(df)
predictions = walk_forward_validation(df_processed)
print(f'Generated {len(predictions)} predictions')
"
```

---

## Development Workflow

**Typical Development Session:**

1. **Activate Virtual Environment:**
   ```bash
   .venv\Scripts\activate
   ```

2. **Start Backend:**
   ```bash
   python start_backend.py
   ```

3. **In Another Terminal - Test API:**
   ```bash
   curl http://localhost:8001/api/signals/latest?limit=5
   ```

4. **Make Code Changes:**
   - Edit files in `backend/` folder
   - Uvicorn auto-reloads (reload=True)
   - No need to restart manually

5. **View Logs:**
   - Check terminal for backend logs
   - Check `backend/logs/scheduler.log` for analysis logs

6. **Stop Backend:**
   ```
   Ctrl + C
   ```

---

## Troubleshooting Commands

**Problem: "Database not initialized"**
```bash
# Check database connection debug endpoint
curl http://localhost:8001/api/debug/db-manager-state

# Check environment variables
echo $DB_HOST
echo $DB_PASSWORD  # Windows: echo %DB_PASSWORD%
```

**Problem: Port already in use**
```bash
# Find what's using the port
netstat -ano | findstr :8001

# Kill the process
taskkill /PID <process_id> /F

# Or change port in start_backend.py
```

**Problem: Import errors**
```bash
# Make sure you're in virtual environment
where python
# Should show: C:\Users\...\stock-market-trading-signals\.venv\Scripts\python.exe

# Reinstall requirements
uv pip install -r backend\requirements.txt
```

**Problem: Analysis fails**
```bash
# Check scheduler logs
type backend\logs\scheduler.log

# Manually trigger to see error in terminal
curl -X POST http://localhost:8001/api/analysis/trigger
# Watch terminal for errors
```

---

## Environment Variables (.env file)

**Create .env file in project root:**
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=trading_signals
DB_USER=postgres
DB_PASSWORD=admin
```

**Load environment variables in code:**
```python
from dotenv import load_dotenv
import os

load_dotenv()  # Load .env file

# Access variables
db_host = os.getenv('DB_HOST', 'localhost')  # Default: 'localhost'
db_password = os.getenv('DB_PASSWORD', 'password')
```

---

## Quick Reference

| Task | Command |
|------|---------|
| Start backend | `python start_backend.py` |
| Stop backend | `Ctrl + C` |
| Install packages | `uv pip install -r backend\requirements.txt` |
| Check health | `curl http://localhost:8001/` |
| Get signals | `curl http://localhost:8001/api/signals/latest` |
| Trigger analysis | `curl -X POST http://localhost:8001/api/analysis/trigger` |
| View API docs | Open `http://localhost:8001/api/docs` |
| View logs | `type backend\logs\scheduler.log` |
| Check port usage | `netstat -ano | findstr :8001` |
| Kill process | `taskkill /PID <id> /F` |

---

## What Each Command Does (Simple Explanations)

**uv pip install**
- Downloads and installs Python packages
- Like installing apps on your phone

**python start_backend.py**
- Starts the web server
- Makes API available at http://localhost:8001

**curl**
- Command line tool to make HTTP requests
- Like clicking a link in browser, but from terminal

**netstat**
- Shows network connections and which ports are in use
- Helps find what's blocking a port

**taskkill**
- Forcefully stops a program
- Use when program won't close normally

**load_dotenv()**
- Reads variables from .env file
- Keeps passwords out of code

**asyncio.run()**
- Runs async Python code
- Needed for database operations (async/await)

This reference covers all commands you'll need for backend development, testing, and debugging.
