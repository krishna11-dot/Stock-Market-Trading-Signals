# Backend Files - Quick Reference Guide

## 📁 Backend Directory Structure

```
backend/
├── api.py                 # FastAPI REST API endpoints
├── database.py            # PostgreSQL operations
├── scheduler.py           # Automated daily analysis
├── main.py               # Application entry point
├── requirements.txt      # Python dependencies
└── logs/                 # Log files
    └── scheduler.log     # Scheduler execution logs
```

---

## File-by-File Breakdown

### 1. **api.py** (REST API Layer)
**Purpose**: Expose trading signals via HTTP endpoints

**What it does**:
- Defines API endpoints (`GET /signals`, `POST /analysis/trigger`)
- Validates requests/responses with Pydantic models
- Manages database connections via dependency injection
- Handles CORS for frontend communication

**Key Components**:

#### **Pydantic Models** (Data Validation)
```python
class SignalResponse(BaseModel):
    symbol: str                    # "RELIANCE.NS"
    date: date                     # "2025-11-24"
    signal: SignalType             # BUY/SELL/HOLD
    predicted_return: float        # 0.000814
    confidence: float              # 0.5015
    metadata: Optional[dict]       # {"win_rate": 0.51}
```

**Why Pydantic?**
- Automatic validation (rejects invalid data)
- Type safety (IDE autocomplete)
- Auto-generated API documentation

#### **Lifespan Management** (Startup/Shutdown)
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize resources
    db_manager = DatabaseManager(...)
    await db_manager.connect()
    scheduler = AnalysisScheduler()
    await scheduler.start()

    yield  # App runs

    # Shutdown: Clean up
    await scheduler.shutdown()
    await db_manager.close()
```

**Why lifespan?**
- Connection pool created once (not per request)
- Graceful shutdown prevents resource leaks
- Database connections closed properly

#### **Main Endpoints**

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/` | Health check |
| GET | `/api/signals/latest` | Get recent signals (all stocks) |
| GET | `/api/signals/{symbol}` | Get signals for specific stock |
| GET | `/api/signals/symbol/{symbol}/latest` | Get most recent signal for stock |
| POST | `/api/analysis/trigger` | Manually trigger stock analysis |
| GET | `/api/stocks/{symbol}` | Get historical stock data |
| GET | `/api/analysis/runs` | Get analysis execution history |

#### **Dependency Injection**
```python
async def get_db() -> DatabaseManager:
    if db_manager is None:
        raise HTTPException(500, "Database not initialized")
    return db_manager

@app.get("/api/signals/latest")
async def get_latest_signals(
    limit: int = 100,
    db: DatabaseManager = Depends(get_db)  # Auto-injected
):
    signals = await db.get_latest_signals(limit)
    return signals
```

**Why dependency injection?**
- Single source of truth (one `db_manager` instance)
- Easy testing (can mock database)
- Clear error handling (fails if database not ready)

**Logs**: None (uses uvicorn's access logs)

**Success Criteria**:
- ✅ All endpoints respond <200ms
- ✅ Pydantic validates all responses (no malformed JSON)
- ✅ Database dependency prevents accessing uninitialized connections

---

### 2. **database.py** (Data Persistence Layer)
**Purpose**: Manage all PostgreSQL operations with connection pooling

**What it does**:
- Connects to PostgreSQL database
- Creates tables (schema initialization)
- Saves/retrieves trading signals
- Manages connection pool (reuses connections)

**Key Components**:

#### **DatabaseManager Class**
```python
class DatabaseManager:
    def __init__(self, host, port, database, user, password):
        self.pool = None  # Connection pool (created in connect())

    async def connect(self):
        # Create connection pool (1-10 connections)
        self.pool = await asyncpg.create_pool(
            host=self.host,
            database=self.database,
            min_size=1,    # Keep 1 connection alive
            max_size=10    # Max 10 concurrent connections
        )

    async def close(self):
        # Close all connections gracefully
        await self.pool.close()
```

#### **Main Methods**

| Method | Purpose | SQL Query |
|--------|---------|-----------|
| `initialize_schema()` | Create tables if don't exist | `CREATE TABLE IF NOT EXISTS signals...` |
| `save_signal()` | Insert/update signal | `INSERT... ON CONFLICT DO UPDATE` |
| `get_latest_signals()` | Get recent signals | `SELECT * FROM signals ORDER BY date DESC` |
| `get_signals_by_symbol()` | Get signals for one stock | `SELECT * FROM signals WHERE symbol = $1` |
| `create_analysis_run()` | Track analysis execution | `INSERT INTO analysis_runs... RETURNING run_id` |
| `update_analysis_run()` | Mark analysis complete | `UPDATE analysis_runs SET status = 'COMPLETED'` |

#### **Connection Pooling** (Performance Critical)
```python
# Without pooling (slow):
for request in requests:
    conn = await asyncpg.connect(...)  # TCP handshake + auth (slow!)
    result = await conn.fetch(query)
    await conn.close()

# With pooling (fast):
pool = await asyncpg.create_pool(...)  # Create once on startup
for request in requests:
    result = await pool.fetch(query)   # Reuse connection (instant!)
```

**Benefits**:
- ✅ 10x faster than creating connections per request
- ✅ Limits max connections (prevents overwhelming PostgreSQL)
- ✅ Automatic reconnection if connection dies

**Logs**: Database connection success/errors (`[DB] Connected...`)

**Success Criteria**:
- ✅ Connection pool prevents connection leaks
- ✅ Transactions ensure data consistency
- ✅ UPSERT prevents duplicate signals

---

### 3. **scheduler.py** (Automated Task Runner)
**Purpose**: Run stock analysis daily at 9:15 AM IST without manual intervention

**What it does**:
- Schedules analysis to run at market open (9:15 AM Mon-Fri)
- Executes the entire ARIMA pipeline (fetch → preprocess → train → generate signals)
- Saves signals to database
- Tracks execution in `analysis_runs` table

**Key Components**:

#### **AnalysisScheduler Class**
```python
class AnalysisScheduler:
    def __init__(self):
        # AsyncIOScheduler (works with FastAPI's event loop)
        self.scheduler = AsyncIOScheduler()

    def configure_jobs(self):
        # Schedule analysis at 9:15 AM Mon-Fri
        self.scheduler.add_job(
            run_stock_analysis,  # Function to execute
            trigger=CronTrigger(
                day_of_week='mon-fri',
                hour=9,
                minute=15,
                timezone='Asia/Kolkata'
            ),
            id='daily_stock_analysis'
        )

    async def start(self):
        self.scheduler.start()
```

#### **run_stock_analysis() Function** (Main Workflow)
```python
async def run_stock_analysis():
    # 1. Connect to database
    db = DatabaseManager(
        host=os.getenv('DB_HOST', 'localhost'),
        database='trading_signals',
        user='postgres',
        password=os.getenv('DB_PASSWORD')
    )
    await db.connect()

    # 2. Create analysis run record (tracking)
    run_id = await db.create_analysis_run(
        symbols=['RELIANCE.NS', 'TCS.NS', 'INFY.NS'],
        start_time=datetime.now()
    )

    # 3. For each stock symbol:
    for symbol in ['RELIANCE.NS', 'TCS.NS', 'INFY.NS']:
        try:
            # a. Fetch historical data from Yahoo Finance
            df = fetch_stock_data(symbol, START_DATE, END_DATE)
            # Returns: DataFrame with 5 years of OHLCV data

            # b. Preprocess (calculate returns, technical indicators)
            df_processed = preprocess_stock(df)
            # Adds: returns, SMA, RSI, MACD, etc.

            # c. Train ARIMA model and predict
            predictions = walk_forward_validation(df_processed)
            # Returns: DataFrame with predicted returns

            # d. Generate BUY/SELL/HOLD signals
            signals = generate_all_signals(predictions)
            # Returns: List of signals (BUY if return > 0, SELL if < 0)

            # e. Save signals to database
            for sig in signals:
                await db.save_signal(
                    symbol=symbol,
                    date=sig['date'],
                    signal=sig['signal'],
                    predicted_return=sig['predicted_return'],
                    confidence=sig['confidence'],
                    metadata=sig['metadata']
                )

        except Exception as e:
            logger.error(f"Failed to process {symbol}: {e}")
            continue  # Skip this stock, process others

    # 4. Mark analysis complete
    await db.update_analysis_run(
        run_id,
        end_time=datetime.now(),
        status='COMPLETED',
        metrics={'stocks_processed': 3}
    )

    # 5. Close database connection
    await db.close()
```

**Execution Flow**:
```
9:15 AM (Mon-Fri) → Cron Trigger
    ↓
run_stock_analysis()
    ↓
For each stock (RELIANCE.NS, TCS.NS, INFY.NS):
    ├─ Fetch data (Yahoo Finance) → ~5 years of prices
    ├─ Preprocess → Calculate returns, technical indicators
    ├─ Train ARIMA → Walk-forward validation
    ├─ Generate signals → BUY/SELL/HOLD
    └─ Save to database → INSERT INTO signals...
    ↓
Mark analysis complete in database
    ↓
Logs written to scheduler.log
```

**Error Handling**:
- Individual stock failures don't stop entire analysis
- Errors logged with full stack trace
- Analysis run marked as 'FAILED' if critical error
- Scheduler continues next day (doesn't crash)

**Logs**: Written to `logs/scheduler.log`

```
2025-12-30 09:15:00 [INFO] SCHEDULED STOCK ANALYSIS STARTED
2025-12-30 09:15:01 [INFO] Processing RELIANCE.NS
2025-12-30 09:15:03 [INFO] [OK] RELIANCE.NS: 1200 rows fetched
2025-12-30 09:16:30 [INFO] Analysis run ID: 1
2025-12-30 09:18:45 [INFO] ANALYSIS COMPLETE - Duration: 225s - Stocks: 3/3
```

**Success Criteria**:
- ✅ Runs daily at 9:15 AM (Mon-Fri only)
- ✅ Errors don't crash scheduler (continues next day)
- ✅ Each run tracked in database (audit trail)

---

### 4. **main.py** (Application Entry Point)
**Purpose**: Bootstrap the FastAPI application

**What it does**:
- Imports the configured app from `api.py`
- Starts Uvicorn server
- That's it! (All logic is in `api.py`)

**Code** (entire file):
```python
# Import the fully configured FastAPI app
from api import app

# The app includes:
# - All API endpoints
# - Database initialization (via lifespan)
# - Scheduler initialization (via lifespan)
# - CORS middleware

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",      # Listen on all interfaces
        port=8001,           # Port 8001
        reload=True,         # Auto-reload on code changes
        log_level="info"     # Show info logs
    )
```

**Why so simple?**
- **Separation of concerns**: `main.py` = entry point, `api.py` = logic
- All startup/shutdown handled by `api.py`'s lifespan
- Uvicorn detects code changes and auto-reloads

**Logs**: None (this file just starts server)

**Success Criteria**:
- ✅ Server starts on port 8001
- ✅ Auto-reload works on code changes
- ✅ Graceful shutdown on Ctrl+C

---

## How Files Work Together

### Startup Sequence:
```
1. User runs: python start_backend.py
   ↓
2. start_backend.py → imports main.py → runs uvicorn
   ↓
3. Uvicorn loads app from main.py (from api import app)
   ↓
4. FastAPI calls api.py's lifespan function:
   ├─ database.py: Create connection pool to PostgreSQL
   ├─ scheduler.py: Start APScheduler (cron: 9:15 AM Mon-Fri)
   └─ CORS middleware added
   ↓
5. Server ready at http://localhost:8001
```

### Request Flow (User queries signals):
```
User → GET /api/signals/latest
  ↓
FastAPI (api.py) → calls get_latest_signals(db)
  ↓
Dependency injection → get_db() returns db_manager
  ↓
database.py → db_manager.get_latest_signals()
  ↓
PostgreSQL → SELECT * FROM signals ORDER BY date DESC LIMIT 100
  ↓
Pydantic → Validates data (SignalResponse model)
  ↓
FastAPI → Serializes to JSON
  ↓
User ← JSON response (signals)
```

### Scheduled Analysis Flow (Daily 9:15 AM):
```
9:15 AM → APScheduler timer triggers
  ↓
scheduler.py → run_stock_analysis()
  ↓
For each stock:
  ├─ data_loader.py → Fetch from Yahoo Finance
  ├─ preprocessor.py → Calculate returns, indicators
  ├─ arima_model.py → Train model, predict
  ├─ decision_box.py → Generate BUY/SELL/HOLD
  └─ database.py → save_signal() → INSERT INTO signals
  ↓
scheduler.py → update_analysis_run(status='COMPLETED')
  ↓
Logs written to scheduler.log
```

---

## Environment Variables (.env file)

**Location**: Project root (`.env`)

```bash
DB_HOST=localhost
DB_PORT=5432
DB_NAME=trading_signals
DB_USER=postgres
DB_PASSWORD=admin
```

**Loaded by**:
- `database.py` (reads credentials)
- `scheduler.py` (reads credentials for analysis runs)

**Why .env file?**
- ✅ Secrets not hardcoded in code
- ✅ Easy to change credentials without code changes
- ✅ Can have different .env for dev/production

---

## Logs

### 1. **scheduler.log** (Automated Analysis Logs)
**Location**: `backend/logs/scheduler.log`

**Contains**:
- Analysis start/end times
- Data fetching progress
- ARIMA training status
- Errors/exceptions
- Final results (stocks processed, duration)

**Example**:
```
2025-12-30 09:15:00 [INFO] SCHEDULED STOCK ANALYSIS STARTED
2025-12-30 09:15:01 [INFO] Processing RELIANCE.NS
2025-12-30 09:15:03 [INFO] [OK] RELIANCE.NS: 1200 rows fetched
2025-12-30 09:18:45 [INFO] ANALYSIS COMPLETE - Duration: 225s
```

### 2. **Uvicorn Access Logs** (API Requests)
**Location**: Terminal stdout

**Contains**:
- HTTP requests (method, path, status code)
- Response times
- Client IPs

**Example**:
```
INFO: 127.0.0.1:54321 - "GET /api/signals/latest HTTP/1.1" 200 OK
INFO: 127.0.0.1:54322 - "POST /api/analysis/trigger HTTP/1.1" 200 OK
```

### 3. **Database Logs** (Connection Status)
**Location**: Terminal stdout

**Contains**:
- Connection pool creation
- Schema initialization
- Connection errors

**Example**:
```
[DB] Connected to PostgreSQL at localhost:5432/trading_signals
[DB] Schema initialized successfully
[DB] Connection pool closed
```

---

## Summary: File Responsibilities

| File | Responsibility | Key Functions | Outputs |
|------|----------------|---------------|---------|
| **api.py** | REST API layer | Define endpoints, validate data | JSON responses |
| **database.py** | Data persistence | Save/retrieve signals, connection pooling | Database rows |
| **scheduler.py** | Automation | Schedule analysis, orchestrate pipeline | Logs, database updates |
| **main.py** | Entry point | Start server | Running server |

**Data Flow**:
```
Scheduler → Database (write signals)
API → Database (read signals)
Frontend → API (query signals)
```

**Key Concept**: **Single Responsibility Principle**
- Each file has ONE job
- Easy to understand, test, modify
- Clear separation of concerns
