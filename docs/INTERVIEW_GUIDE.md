# Interview Questions & Answers - Backend System

## 🎯 Core Concepts & Nuances

This guide prepares you to explain the **WHY** behind your design decisions, not just the **WHAT**.

---

## Section 1: Architecture & Design Decisions

### Q1: "Walk me through your system architecture. What are the main components?"

**Your Answer** (use this structure):

**1. Purpose**:
"I built a stock trading signal system that uses ARIMA time series models to predict stock movements and provides signals (BUY/SELL/HOLD) via a REST API."

**2. Three-Layer Architecture**:
```
Frontend (React) ←→ Backend API (FastAPI) ←→ Database (PostgreSQL)
                         ↓
                  ARIMA Analysis Pipeline
```

**3. Key Components**:
- **FastAPI (api.py)**: REST API exposing trading signals
- **PostgreSQL (database.py)**: Stores signals, stock data, analysis runs
- **Scheduler (scheduler.py)**: Runs analysis daily at 9:15 AM
- **ARIMA Pipeline**: Data fetching → Preprocessing → Model training → Signal generation

**Success Criteria**:
- API responds <200ms
- Automated analysis runs daily without intervention
- Database reliably stores 760+ signals

---

### Q2: "Why did you choose FastAPI over Flask?"

**GOOD Answer** (shows understanding):
"I chose FastAPI because my system is I/O bound - it spends most time waiting for database queries and external API calls (Yahoo Finance).

**Flask (WSGI)** is synchronous:
- Each request blocks a thread while waiting for database
- Handling 100 concurrent requests = 100 threads (high memory)
- Database calls prevent server from doing other work

**FastAPI (ASGI)** is asynchronous:
- Uses async/await with event loop
- While waiting for database, can handle other requests
- Single thread handles 1000s of concurrent requests
- 3x faster in my benchmarks

**Additional benefits**:
- Built-in Pydantic validation (type safety)
- Automatic OpenAPI documentation (`/api/docs`)
- Native support for asyncpg (async PostgreSQL driver)

It was the right fit because my bottleneck is I/O, not CPU."

**BAD Answer** (avoid):
"FastAPI is newer and faster." ❌ (Too vague, doesn't show understanding)

---

### Q3: "Why PostgreSQL instead of just using CSV files or SQLite?"

**Your Answer**:
"I chose PostgreSQL because this is a production-oriented system that needs:

**1. Concurrent Access**:
- Multiple users (traders, analysts, web frontend) query simultaneously
- SQLite locks the entire database file for writes
- PostgreSQL handles concurrent reads/writes

**2. Data Integrity**:
- ACID transactions ensure signals aren't corrupted
- If analysis fails halfway, rollback prevents partial data
- CSV files have no transactional guarantees

**3. Query Performance**:
- Indexed queries on (symbol, date) return results in <1ms
- JSONB support for technical indicators (flexible schema)
- Can query inside JSON: `WHERE metadata->>'RSI' > 30`

**4. Production Readiness**:
- Connection pooling (reuse connections, don't recreate)
- Reliability and data consistency
- Industry standard for financial applications

**Trade-off**: PostgreSQL requires setup (server, credentials). For a simple prototype, SQLite would work, but I wanted production-grade architecture."

---

### Q4: "How does your scheduler work? Why APScheduler instead of cron?"

**Your Answer**:
"The scheduler runs stock analysis daily at 9:15 AM IST (market open time) Monday-Friday.

**APScheduler vs Cron**:

| Aspect | Cron | APScheduler |
|--------|------|-------------|
| Cross-platform | Linux only | Works everywhere |
| Integration | Separate process | Same process as FastAPI |
| Async support | Spawns new shell | Runs in event loop |
| Error handling | Shell scripts | Python try-except |

**Why APScheduler**:
- **Single process**: Scheduler and API share database connection pool
- **Async-aware**: Uses `AsyncIOScheduler`, works with FastAPI's event loop
- **Programmatic control**: Start/stop/modify from Python code
- **Better error handling**: Errors don't crash entire application

**Cron trigger**:
```python
scheduler.add_job(
    run_stock_analysis,
    trigger=CronTrigger(day_of_week='mon-fri', hour=9, minute=15),
    id='daily_analysis'
)
```

This triggers `run_stock_analysis()` every weekday at 9:15 AM."

---

## Section 2: Database & SQL

### Q5: "Where are your SQL queries? Show me how you save signals to the database."

**Your Answer**:
"All SQL queries are in `backend/database.py` inside the `DatabaseManager` class.

**Example: Saving a signal**:
```python
async def save_signal(self, symbol, date, signal, predicted_return, confidence, metadata):
    query = '''
        INSERT INTO signals (symbol, date, signal, predicted_return, confidence, metadata)
        VALUES ($1, $2, $3, $4, $5, $6)
        ON CONFLICT (symbol, date)
        DO UPDATE SET
            signal = EXCLUDED.signal,
            predicted_return = EXCLUDED.predicted_return,
            confidence = EXCLUDED.confidence
    '''
    await self.pool.execute(query, symbol, date, signal, predicted_return, confidence, metadata)
```

**Key SQL features**:

1. **Parameterized queries** (`$1, $2...`): Prevents SQL injection
2. **UPSERT** (`ON CONFLICT DO UPDATE`): If signal exists for (symbol, date), update instead of error
3. **Async execution**: `await pool.execute()` doesn't block event loop
4. **Connection pooling**: Reuses database connections (fast)

**Database schema**:
- Primary key: `(symbol, date)` ensures one signal per stock per day
- JSONB `metadata` field stores flexible technical indicators
- Indexed for fast queries

This pattern ensures:
- ✅ No duplicate signals
- ✅ Safe concurrent access
- ✅ Fast upsert operations"

---

### Q6: "How do you handle database connections? What's connection pooling?"

**Your Answer**:
"I use **connection pooling** to reuse database connections instead of creating new ones for every request.

**Without pooling** (slow):
```python
# Each API request:
conn = await asyncpg.connect(...)  # TCP handshake, auth (slow!)
result = await conn.fetch(query)
await conn.close()                 # Close connection
# Next request: repeat everything
```

**With pooling** (fast):
```python
# On startup: Create pool of 1-10 connections
pool = await asyncpg.create_pool(min_size=1, max_size=10)

# Each API request:
result = await pool.fetch(query)   # Borrow connection from pool
# Connection returns to pool (not closed!)
# Next request: reuse same connection (instant!)
```

**Benefits**:
- ✅ No TCP/auth overhead per request
- ✅ Limits max connections (prevents overwhelming PostgreSQL)
- ✅ Automatic reconnection if connection dies
- ✅ 10x faster than creating connections per request

**Configuration**:
- `min_size=1`: Keep 1 connection alive always (instant first request)
- `max_size=10`: Cap at 10 concurrent connections
- `command_timeout=60`: Queries timeout after 60s (prevent hanging)

This is essential for production performance."

---

## Section 3: Integration with ARIMA Models

### Q7: "How does your backend integrate with the ARIMA analysis pipeline?"

**Your Answer** (show the flow):

"The backend triggers the ARIMA pipeline via the **scheduler**, which orchestrates the entire workflow:

**Flow**:
```
Scheduler (9:15 AM daily)
    ↓
run_stock_analysis() function
    ↓
For each stock (RELIANCE.NS, TCS.NS, INFY.NS):
    │
    ├─→ 1. Fetch data (data_loader.py)
    │       └─ Yahoo Finance API → 5 years of OHLCV data
    │
    ├─→ 2. Preprocess (preprocessor.py)
    │       └─ Calculate returns, technical indicators (RSI, MACD)
    │
    ├─→ 3. Train ARIMA (arima_model.py)
    │       └─ Walk-forward validation → predictions
    │
    ├─→ 4. Generate signals (decision_box.py)
    │       └─ BUY if predicted_return > 0, SELL if < 0
    │
    └─→ 5. Save to database (database.py)
            └─ INSERT INTO signals...
```

**Code** (scheduler.py):
```python
async def run_stock_analysis():
    db = DatabaseManager(...)
    await db.connect()

    for symbol in ['RELIANCE.NS', 'TCS.NS', 'INFY.NS']:
        # Step 1: Fetch historical data
        df = fetch_stock_data(symbol, '2020-01-01', '2025-12-01')

        # Step 2: Preprocess
        df_processed = preprocess_stock(df)

        # Step 3: Train ARIMA + predict
        predictions = walk_forward_validation(df_processed)

        # Step 4: Generate signals
        signals = generate_all_signals(predictions)

        # Step 5: Save to database
        for sig in signals:
            await db.save_signal(
                symbol=symbol,
                date=sig['date'],
                signal=sig['signal'],  # BUY/SELL/HOLD
                predicted_return=sig['predicted_return'],
                confidence=sig['confidence'],
                metadata=sig['metadata']
            )
```

**Output**: 760 signals (253 per stock) stored in PostgreSQL.

**Frontend access**: API endpoint `/api/signals/latest` retrieves these signals via SQL query."

---

### Q8: "What data flows from ARIMA models to the database? What gets stored?"

**Your Answer**:

"The ARIMA pipeline outputs a **dictionary per signal** with these fields:

```python
{
    'symbol': 'RELIANCE.NS',
    'date': '2025-11-24',                    # Trading date for this signal
    'signal': 'BUY',                         # Decision: BUY, SELL, or HOLD
    'predicted_return': 0.000814,            # ARIMA predicted return (0.08%)
    'actual_return': -0.006918,              # Realized return (backtesting)
    'confidence': 0.5015,                    # Prediction confidence (50.15%)
    'metadata': {
        'win_rate': 0.5174,                  # % of past predictions that were correct
        'direction_accuracy': 0.5138         # % predicted direction correctly
    },
    'current_price': 1535.9                  # Stock price when signal generated
}
```

**Stored in PostgreSQL** (`signals` table):
- All fields above are saved
- `metadata` stored as JSONB (JSON with indexing)
- Primary key: `(symbol, date)` prevents duplicates
- `created_at` timestamp tracks when signal was created

**Why these fields?**

1. **predicted_return**: ARIMA forecast (what model thinks will happen)
2. **actual_return**: What actually happened (for performance tracking)
3. **confidence**: How reliable is this prediction (based on past accuracy)
4. **metadata**: Flexible storage for additional metrics (RSI, MACD, etc.)

**Frontend displays**:
- Symbol, date, signal (BUY/SELL/HOLD)
- Predicted return with confidence
- Win rate from metadata (trustworthiness indicator)

This gives traders **actionable signals** with **confidence levels** so they can decide whether to act."

---

## Section 4: Async/Await & Performance

### Q9: "What does async/await mean? Why is it important in your system?"

**Your Answer** (ELI5 first, then technical):

**Simple Explanation**:
"Imagine a restaurant:
- **Synchronous (traditional)**: Waiter takes order, stands at kitchen doing nothing until food ready, brings food, then takes next order. (Waiter is blocked/idle)
- **Asynchronous (async/await)**: Waiter takes order, goes to other tables while kitchen cooks, comes back when food ready. (Waiter serves many tables simultaneously)

**Technical Explanation**:
My system spends most time **waiting**:
- Waiting for PostgreSQL query results (~10ms)
- Waiting for Yahoo Finance API (~500ms)
- Waiting for disk I/O (log writes)

**Without async** (blocking):
```python
# Thread is idle while waiting
data = fetch_stock_data('RELIANCE.NS')  # Blocks for 500ms (waiting for Yahoo Finance)
# Thread does nothing during this time ❌
```

**With async** (non-blocking):
```python
# Event loop can handle other requests while waiting
data = await fetch_stock_data('RELIANCE.NS')  # Waits 500ms, but event loop handles other requests ✅
```

**Real Impact**:
- **Scenario**: 100 users request signals simultaneously
- **Without async**: 100 threads × 10ms each = 1000ms total (slow)
- **With async**: 1 thread, 10ms per query, event loop handles all = ~100ms total (10x faster)

**Why it matters**:
- My bottleneck is I/O (waiting), not CPU (computing)
- Async prevents idle time while waiting
- Single thread handles 1000s of concurrent requests"

---

### Q10: "What are the limitations of your current architecture?"

**Your Answer** (show awareness):

"I'm aware of several trade-offs I made:

**1. Single-Process Architecture**:
- **Limitation**: Can't scale horizontally (multiple servers)
- **Why**: Scheduler and API run in same process
- **When it breaks**: >1000 requests/second (single process maxes out)
- **Solution later**: Separate scheduler into background worker, use message queue (Celery + Redis)

**2. Daily Analysis Only**:
- **Limitation**: Signals update once per day, not real-time
- **Why**: ARIMA training takes ~5 minutes for 3 stocks
- **Trade-off**: Freshness vs computation cost
- **When it breaks**: Intraday trading strategies need hourly updates
- **Solution later**: Use simpler models (moving averages) for intraday, keep ARIMA for daily

**3. No Authentication**:
- **Limitation**: Anyone can access API
- **Why**: MVP phase, focus on core functionality
- **When it breaks**: Public deployment (security risk)
- **Solution later**: Add JWT authentication, rate limiting

**4. Fixed Stock List**:
- **Limitation**: Can't add symbols without code change
- **Why**: Symbols hardcoded in `config.py`
- **When it breaks**: Users want custom watchlists
- **Solution later**: Add `/admin/add-symbol` endpoint, store symbols in database

**Why I made these choices**:
- Simplicity for MVP (learn core concepts first)
- Avoid premature optimization
- Can refactor when hitting actual limits

**What I'd improve next**:
1. Add authentication (JWT + OAuth)
2. Separate scheduler into background worker
3. Add caching layer (Redis) for frequently accessed signals
4. Database read replicas for scaling reads"

---

## Section 5: Error Handling & Reliability

### Q11: "What happens if the analysis fails? How do you handle errors?"

**Your Answer**:

"I have **layered error handling** to ensure robustness:

**Level 1: Individual Stock Failures**:
```python
for symbol in ['RELIANCE.NS', 'TCS.NS', 'INFY.NS']:
    try:
        df = fetch_stock_data(symbol)
        # ... process ...
    except Exception as e:
        logger.error(f\"Failed to process {symbol}: {e}\")
        continue  # Skip this stock, continue with others
```
- ✅ If RELIANCE.NS fails, TCS.NS and INFY.NS still process
- ✅ Partial success is better than total failure

**Level 2: Entire Analysis Failure**:
```python
try:
    await run_stock_analysis()
except Exception as e:
    logger.error(f\"FATAL ERROR: {e}\")
    await db.update_analysis_run(run_id, status='FAILED', error=str(e))
```
- ✅ Error logged with full stack trace
- ✅ Analysis run marked as 'FAILED' in database
- ✅ Scheduler continues (doesn't crash)

**Level 3: Scheduler Resilience**:
- Scheduler runs **next day** even if today fails
- Max 3 retries for data fetching (exponential backoff)
- Database transactions rollback on error (no partial data)

**Example Failure Scenarios**:

| Scenario | What Happens | Recovery |
|----------|-------------|----------|
| Yahoo Finance down | Data fetch fails, analysis skipped | Retry next day |
| Database connection lost | Query fails, transaction rolls back | Reconnect via pool |
| ARIMA training error | Skip that stock, log error | Continue with other stocks |
| Out of memory | Process crashes | Systemd/Docker restarts service |

**Monitoring**:
- Logs written to `scheduler.log` (persistent)
- Analysis runs tracked in database (audit trail)
- Can query: `SELECT * FROM analysis_runs WHERE status='FAILED'`

This ensures **graceful degradation** instead of catastrophic failure."

---

## Section 6: Real-World Understanding

### Q12: "Have you actually run this in production? What did you learn?"

**Your Answer** (be honest):

"This is a learning project for my portfolio, so it's not in production yet, but I designed it with production principles:

**What I learned building this**:

1. **Async is hard to debug**:
   - Race conditions are tricky (concurrent database writes)
   - Learned to use `asyncio.gather()` for parallel tasks
   - Understanding event loop vs threading took time

2. **Database design matters**:
   - Initially didn't have `(symbol, date)` primary key
   - Got duplicate signals, had to add `ON CONFLICT DO UPDATE`
   - Learned about UPSERT pattern

3. **Connection pooling is critical**:
   - First version created connection per request (slow!)
   - Switched to pooling, saw 10x speedup
   - Learned about resource management

4. **Error handling is important**:
   - Early versions crashed if Yahoo Finance was down
   - Added retry logic with exponential backoff
   - Now handles failures gracefully

5. **Logging is essential for debugging**:
   - Couldn't figure out why signals weren't saving
   - Added detailed logging to scheduler
   - Found database password was wrong (`.env` not loading)

**What I'd do differently**:
- Start with simpler architecture (just API + database)
- Add scheduler later once basics work
- Write tests earlier (TDD approach)

**Next steps** (if deploying):
- Containerize with Docker
- Deploy on AWS/GCP with managed PostgreSQL
- Add monitoring (Prometheus + Grafana)
- Set up CI/CD pipeline

I'm treating this as a real system to learn production best practices."

---

## Summary: Key Talking Points

### Must-Know Concepts:
1. **Async/await**: Non-blocking I/O for concurrent request handling
2. **Connection pooling**: Reuse database connections (performance)
3. **UPSERT pattern**: `ON CONFLICT DO UPDATE` (avoid duplicates)
4. **Lifespan management**: Graceful startup/shutdown
5. **Separation of concerns**: API, database, scheduling layers
6. **Error handling**: Layered approach (per-stock, per-analysis, scheduler)

### Frameworks You Used:
- **FastAPI**: Async web framework (ASGI)
- **PostgreSQL**: Production database (ACID, concurrent)
- **asyncpg**: Async PostgreSQL driver (3x faster)
- **APScheduler**: Task scheduling in Python
- **Pydantic**: Data validation

### Design Principles:
- **Async for I/O-bound tasks** (database, API calls)
- **Connection pooling for efficiency** (reuse resources)
- **JSONB for flexibility** (metadata without schema migration)
- **Indexes for performance** (fast queries)
- **Graceful error handling** (don't crash on failures)

### Interview Strategy:
1. **Start with purpose** (what problem does it solve?)
2. **Explain architecture** (components and their roles)
3. **Show trade-offs** (why this choice vs alternatives?)
4. **Demonstrate nuances** (connection pooling, UPSERT, async)
5. **Be honest about limitations** (single-process, no auth)
6. **Discuss learnings** (what you'd improve)

**Remember**: Interviewers care more about **understanding WHY** than just **knowing WHAT**. Show you made informed decisions, not random choices.
