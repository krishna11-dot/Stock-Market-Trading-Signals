# Database Queries - SQL Reference

## 📋 Where Are SQL Queries Written?

**Location**: `backend/database.py`

All SQL queries are in the `DatabaseManager` class methods. Let me explain each one:

---

## Database Schema (Table Structure)

### 1. **signals** table - Trading Signals
```sql
CREATE TABLE IF NOT EXISTS signals (
    symbol VARCHAR(20) NOT NULL,           -- Stock ticker (RELIANCE.NS)
    date DATE NOT NULL,                    -- Trading date
    signal VARCHAR(10) NOT NULL,           -- BUY, SELL, or HOLD
    predicted_return DECIMAL(10,6),        -- ARIMA prediction (-0.001244 = -0.12%)
    actual_return DECIMAL(10,6),           -- Realized return (for backtesting)
    confidence DECIMAL(5,4),               -- Confidence score (0.3674 = 36.74%)
    metadata JSONB,                        -- Technical indicators {"win_rate": 0.47}
    current_price DECIMAL(10,2),           -- Stock price at signal time
    created_at TIMESTAMP DEFAULT NOW(),    -- When signal was created
    PRIMARY KEY (symbol, date)             -- One signal per stock per day
);
```

**Why JSONB for metadata?**
- Technical indicators vary (RSI, MACD, Bollinger Bands)
- Adding new indicators doesn't require schema migration
- PostgreSQL can query/index JSON: `WHERE metadata->>'RSI' > 30`

---

### 2. **stock_data** table - Historical Prices
```sql
CREATE TABLE IF NOT EXISTS stock_data (
    symbol VARCHAR(20) NOT NULL,           -- Stock ticker
    date DATE NOT NULL,                    -- Trading date
    open DECIMAL(10,2),                    -- Opening price
    high DECIMAL(10,2),                    -- Highest price
    low DECIMAL(10,2),                     -- Lowest price
    close DECIMAL(10,2),                   -- Closing price
    volume BIGINT,                         -- Trading volume
    returns DECIMAL(10,6),                 -- Daily return (close[t] - close[t-1])/close[t-1]
    PRIMARY KEY (symbol, date)             -- One row per stock per day
);
```

---

### 3. **analysis_runs** table - Execution Tracking
```sql
CREATE TABLE IF NOT EXISTS analysis_runs (
    run_id SERIAL PRIMARY KEY,             -- Auto-incrementing ID
    symbols TEXT[],                        -- List of analyzed stocks
    start_time TIMESTAMP,                  -- When analysis started
    end_time TIMESTAMP,                    -- When analysis finished
    status VARCHAR(20),                    -- RUNNING, COMPLETED, FAILED
    metrics JSONB,                         -- Performance metrics
    error_message TEXT                     -- Error details if failed
);
```

---

## SQL Queries Explained

### Query 1: **Save Signal** (INSERT/UPDATE)
**Location**: `database.py` → `save_signal()` method

```python
query = """
    INSERT INTO signals (symbol, date, signal, predicted_return,
                         actual_return, confidence, metadata, current_price)
    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
    ON CONFLICT (symbol, date)
    DO UPDATE SET
        signal = EXCLUDED.signal,
        predicted_return = EXCLUDED.predicted_return,
        actual_return = EXCLUDED.actual_return,
        confidence = EXCLUDED.confidence,
        metadata = EXCLUDED.metadata,
        current_price = EXCLUDED.current_price,
        created_at = NOW()
"""
```

**What It Does**:
- Inserts a new trading signal
- If signal already exists for that (symbol, date), **updates** it instead
- `$1, $2, $3...` are placeholders (prevents SQL injection)

**Example**:
```python
await db.save_signal(
    symbol='RELIANCE.NS',
    date='2025-11-24',
    signal='BUY',
    predicted_return=0.000814,
    confidence=0.5015,
    metadata={'win_rate': 0.51, 'direction_accuracy': 0.51}
)
```

**Result in Database**:
| symbol | date | signal | predicted_return | confidence | metadata | current_price |
|--------|------|--------|-----------------|-----------|----------|--------------|
| RELIANCE.NS | 2025-11-24 | BUY | 0.000814 | 0.5015 | {"win_rate": 0.51} | 1535.9 |

---

### Query 2: **Get Latest Signals** (SELECT with ORDER BY)
**Location**: `database.py` → `get_latest_signals()` method

```python
query = """
    SELECT symbol, date, signal, predicted_return, actual_return,
           confidence, metadata, current_price, created_at
    FROM signals
    ORDER BY date DESC, created_at DESC
    LIMIT $1
"""
```

**What It Does**:
- Gets most recent signals across all stocks
- Orders by **date** (trading day) descending, then **created_at** (insertion time)
- Limits results to prevent huge responses

**Example Call**:
```python
signals = await db.get_latest_signals(limit=10)
```

**Result**: Returns 10 most recent signals (e.g., Nov 24 for all stocks, then Nov 21, etc.)

---

### Query 3: **Get Signals by Symbol** (SELECT with WHERE)
**Location**: `database.py` → `get_signals_by_symbol()` method

```python
query = """
    SELECT symbol, date, signal, predicted_return, actual_return,
           confidence, metadata, current_price
    FROM signals
    WHERE symbol = $1
      AND ($2::date IS NULL OR date >= $2)
      AND ($3::date IS NULL OR date <= $3)
    ORDER BY date DESC
"""
```

**What It Does**:
- Gets signals for **one specific stock**
- Optionally filters by **date range** (start_date, end_date)
- `$2::date IS NULL OR date >= $2` means "if start_date is provided, filter by it"

**Example Call**:
```python
signals = await db.get_signals_by_symbol(
    symbol='RELIANCE.NS',
    start_date='2025-11-01',
    end_date='2025-11-30'
)
```

**Result**: Returns all RELIANCE.NS signals from November 2025

---

### Query 4: **Create Analysis Run** (INSERT with RETURNING)
**Location**: `database.py` → `create_analysis_run()` method

```python
query = """
    INSERT INTO analysis_runs (symbols, start_time, status)
    VALUES ($1, $2, 'RUNNING')
    RETURNING run_id
"""
```

**What It Does**:
- Creates a record tracking this analysis execution
- Sets status to 'RUNNING' initially
- **RETURNING run_id** gives us the auto-generated ID immediately

**Example**:
```python
run_id = await db.create_analysis_run(
    symbols=['RELIANCE.NS', 'TCS.NS', 'INFY.NS'],
    start_time=datetime.now()
)
# Returns: 5 (auto-generated ID)
```

**Result in Database**:
| run_id | symbols | start_time | status |
|--------|---------|------------|--------|
| 5 | {RELIANCE.NS,TCS.NS,INFY.NS} | 2025-12-30 20:13:58 | RUNNING |

---

### Query 5: **Update Analysis Run** (UPDATE)
**Location**: `database.py` → `update_analysis_run()` method

```python
query = """
    UPDATE analysis_runs
    SET end_time = $2,
        status = $3,
        metrics = $4,
        error_message = $5
    WHERE run_id = $1
"""
```

**What It Does**:
- Updates the analysis run when it completes (or fails)
- Sets end_time, status (COMPLETED/FAILED), metrics, errors

**Example**:
```python
await db.update_analysis_run(
    run_id=5,
    end_time=datetime.now(),
    status='COMPLETED',
    metrics={'duration': 120.5, 'stocks_processed': 3},
    error_message=None
)
```

**Result**: Updates run_id=5 to mark it as COMPLETED

---

## How Database Is Used in Backend

### Flow 1: **Saving Signals** (scheduler.py → database.py)

```python
# In scheduler.py (run_stock_analysis function):

# 1. Connect to database
db = DatabaseManager(
    host='localhost',
    database='trading_signals',
    user='postgres',
    password='admin'
)
await db.connect()  # Creates connection pool

# 2. Create analysis run tracking
run_id = await db.create_analysis_run(symbols=SYMBOLS)
# SQL: INSERT INTO analysis_runs... RETURNING run_id

# 3. For each stock, save signals
for symbol in ['RELIANCE.NS', 'TCS.NS', 'INFY.NS']:
    # ... fetch data, train model, generate signals ...

    await db.save_signal(
        symbol=symbol,
        date=signal_date,
        signal='BUY',  # or 'SELL', 'HOLD'
        predicted_return=0.0008,
        confidence=0.50,
        metadata={'win_rate': 0.51}
    )
    # SQL: INSERT INTO signals... ON CONFLICT DO UPDATE

# 4. Mark analysis complete
await db.update_analysis_run(run_id, status='COMPLETED')
# SQL: UPDATE analysis_runs SET status='COMPLETED' WHERE run_id=...

# 5. Close connection
await db.close()
```

---

### Flow 2: **Retrieving Signals** (api.py → database.py)

```python
# In api.py endpoint:

@app.get("/api/signals/latest")
async def get_latest_signals(
    limit: int = 100,
    db: DatabaseManager = Depends(get_db)  # Dependency injection
):
    # Query database
    signals = await db.get_latest_signals(limit=limit)
    # SQL: SELECT * FROM signals ORDER BY date DESC LIMIT 100

    # FastAPI automatically converts to JSON
    return signals
    # Response: [{"symbol": "INFY.NS", "signal": "SELL", ...}, ...]
```

**What Happens**:
1. User requests: `GET http://localhost:8001/api/signals/latest?limit=10`
2. FastAPI calls `get_latest_signals(limit=10, db=...)`
3. `db.get_latest_signals(10)` executes SQL query
4. PostgreSQL returns 10 rows
5. Pydantic validates data (SignalResponse model)
6. FastAPI serializes to JSON
7. User receives JSON response

---

## Connection Pooling Explained

**Problem**: Creating a new database connection for every request is slow (TCP handshake, authentication).

**Solution**: **Connection Pool** - Reuse connections.

```python
# In database.py:
async def connect(self):
    self.pool = await asyncpg.create_pool(
        host=self.host,
        database=self.database,
        user=self.user,
        password=self.password,
        min_size=1,    # Keep at least 1 connection alive
        max_size=10    # Maximum 10 concurrent connections
    )
```

**How It Works**:
1. On startup: Create pool with 1-10 connections
2. On API request: Borrow a connection from pool
3. Execute SQL query
4. Return connection to pool (don't close it!)
5. Next request: Reuse same connection (fast!)

**Benefits**:
- ✅ No connection overhead for each request
- ✅ Limits max connections (prevents exhausting PostgreSQL)
- ✅ Automatic reconnection if connection dies

---

## Indexes for Fast Queries

**Why Indexes?**
Without indexes, PostgreSQL scans **entire table** to find matching rows (slow for 760+ signals).

**Current Indexes**:
```sql
-- Composite primary key creates index on (symbol, date)
PRIMARY KEY (symbol, date)
```

**Query Performance**:
```sql
-- Fast (uses index on symbol, date)
SELECT * FROM signals WHERE symbol = 'RELIANCE.NS' AND date = '2025-11-24';
-- Execution time: ~1ms

-- Without index would be:
-- Execution time: ~100ms (full table scan)
```

**Additional Indexes** (if needed later):
```sql
-- Index on date alone (for ORDER BY date DESC)
CREATE INDEX idx_signals_date ON signals(date DESC);

-- Index on created_at (for "recently created signals")
CREATE INDEX idx_signals_created ON signals(created_at DESC);
```

---

## JSON Query Examples

**PostgreSQL JSONB** allows querying inside JSON fields:

```sql
-- Find signals with win_rate > 0.5
SELECT symbol, signal, metadata->>'win_rate' as win_rate
FROM signals
WHERE (metadata->>'win_rate')::float > 0.5;

-- Find signals with high direction_accuracy
SELECT symbol, date, signal
FROM signals
WHERE (metadata->>'direction_accuracy')::float > 0.55;
```

**In Python**:
```python
query = """
    SELECT * FROM signals
    WHERE (metadata->>'win_rate')::float > $1
"""
results = await conn.fetch(query, 0.5)
```

---

## Summary for Interviews

### Key Points:
1. **SQL queries are in** `database.py` → `DatabaseManager` class
2. **Three tables**: `signals` (predictions), `stock_data` (history), `analysis_runs` (tracking)
3. **UPSERT pattern**: `INSERT... ON CONFLICT DO UPDATE` prevents duplicates
4. **Connection pooling**: Reuse database connections (faster, efficient)
5. **JSONB**: Flexible storage for technical indicators without schema migrations
6. **Indexes**: Fast queries on (symbol, date) composite key

### Expected Questions:
**Q: "Where are your SQL queries?"**
A: In `backend/database.py`, inside the `DatabaseManager` class. Each method (`save_signal`, `get_latest_signals`) contains the SQL query.

**Q: "How do you prevent SQL injection?"**
A: Parameterized queries with placeholders (`$1, $2`). asyncpg handles escaping automatically.

**Q: "What happens if analysis runs twice for same date?"**
A: `ON CONFLICT DO UPDATE` clause updates existing signal instead of creating duplicate.

**Q: "How many database connections do you create?"**
A: Connection pool of 1-10 connections. Connections are reused, not recreated per request.

**Q: "Why PostgreSQL instead of just CSV files?"**
A: Concurrent access (multiple users), transactional safety (ACID), indexing for fast queries, and production-grade reliability.
