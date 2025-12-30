# Backend Service - Stock Trading Signal System

Complete backend implementation with FastAPI REST API, PostgreSQL database, and automated scheduling.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND SERVICE                           │
│                   (Single Process)                           │
└─────────────────────────────────────────────────────────────┘
          │                                    │
          │                                    │
          ▼                                    ▼
┌──────────────────────┐           ┌──────────────────────┐
│   FastAPI Server     │           │   APScheduler        │
│   (Port 8000)        │           │   (Background)       │
│                      │           │                      │
│ - REST API endpoints │           │ - Cron jobs          │
│ - OpenAPI docs       │           │ - Run at 9:15 AM     │
│ - CORS enabled       │           │ - Stock analysis     │
└──────────┬───────────┘           └──────────┬───────────┘
           │                                   │
           │         Shared Connection Pool    │
           └──────────────┬────────────────────┘
                          │
                          ▼
                ┌──────────────────────┐
                │   PostgreSQL         │
                │   Database           │
                │                      │
                │ - stock_data         │
                │ - signals            │
                │ - analysis_runs      │
                └──────────────────────┘
```

## Components

### 1. database.py
PostgreSQL database operations using asyncpg.

**Key Features:**
- Async connection pooling (efficient resource usage)
- Three-table schema (stock_data, signals, analysis_runs)
- ACID transactions (data integrity)
- Upsert operations (idempotent inserts)
- Comprehensive error handling

**Why PostgreSQL:**
- ACID compliance (reliable transactions)
- JSON support (flexible metadata storage)
- Time-series optimization (indexed date columns)
- Concurrent access (multiple API clients)
- Production-ready (scalability, replication)

### 2. api.py
FastAPI REST API server.

**Key Features:**
- Async endpoints (non-blocking I/O)
- Automatic OpenAPI documentation
- Pydantic validation (type-safe requests/responses)
- CORS middleware (frontend integration)
- Health check endpoints

**API Endpoints:**
- `GET /` - Health check
- `GET /api/signals/latest` - Recent signals across all stocks
- `GET /api/signals/{symbol}` - Signals for specific stock
- `GET /api/admin/trigger-analysis` - Manual analysis trigger
- `GET /api/admin/scheduler/status` - Scheduler status
- `GET /api/admin/database/status` - Database health

### 3. scheduler.py
Automated stock analysis scheduling using APScheduler.

**Key Features:**
- Cron-based scheduling (specific times)
- Async job execution (non-blocking)
- Error handling (jobs don't crash scheduler)
- Misfire handling (late execution tolerance)
- Concurrent execution prevention (max_instances=1)

**Schedule:**
- Daily at 9:15 AM (weekdays only)
- Market open analysis
- Fetches data, runs ARIMA, generates signals
- Stores results in database

### 4. main.py
Integrated service entry point.

**Key Features:**
- Unified FastAPI + Scheduler process
- Lifespan management (startup/shutdown)
- Shared database pool
- Comprehensive logging
- Admin endpoints

## Prerequisites

### Required Software

1. **Python 3.10.11**
   ```bash
   python --version
   # Should output: Python 3.10.11
   ```

2. **PostgreSQL 14+**
   - Download: https://www.postgresql.org/download/
   - Verify: `psql --version`

3. **pip or uv** (Python package manager)
   ```bash
   pip --version
   # or
   uv --version
   ```

## Installation

### Step 1: Install PostgreSQL

#### Windows:
1. Download installer from https://www.postgresql.org/download/windows/
2. Run installer
3. Set password for postgres user (remember this)
4. Default port: 5432 (keep default)
5. Complete installation

#### Linux (Ubuntu/Debian):
```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### macOS:
```bash
brew install postgresql@14
brew services start postgresql@14
```

### Step 2: Create Database

```bash
# Connect to PostgreSQL
psql -U postgres

# In psql console:
CREATE DATABASE trading_signals;

# Create dedicated user (recommended for production)
CREATE USER trading_user WITH PASSWORD 'your_strong_password';
GRANT ALL PRIVILEGES ON DATABASE trading_signals TO trading_user;

# Exit psql
\q
```

**Verify database created:**
```bash
psql -U postgres -d trading_signals -c "SELECT version();"
```

### Step 3: Install Python Dependencies

```bash
# Navigate to project root
cd stock-market-trading-signals

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install backend dependencies
pip install -r backend/requirements.txt

# Verify installation
pip list
```

### Step 4: Configure Environment

Create `.env` file in project root:

```bash
# Create .env file
touch .env  # Linux/Mac
# or
echo. > .env  # Windows
```

Add to `.env`:
```env
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=trading_signals
DB_USER=postgres
DB_PASSWORD=your_password_here

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Logging
LOG_LEVEL=INFO

# Stock Symbols (comma-separated)
SYMBOLS=RELIANCE.NS,TCS.NS,INFY.NS
```

**SECURITY NOTE:** Never commit `.env` to git. Add to `.gitignore`:
```bash
echo ".env" >> .gitignore
```

## Running the Backend

### Development Mode

```bash
# Ensure virtual environment is activated
# From project root:

python backend/main.py
```

**Output:**
```
[INFO] BACKEND SERVICE STARTING
[INFO] Timestamp: 2025-01-15 09:00:00
[INFO] [1/2] Initializing database connection...
[INFO] [OK] Database initialized
[INFO] [2/2] Starting analysis scheduler...
[INFO] Configured job: Daily Stock Analysis at 9:15 AM (Mon-Fri)
[INFO] [OK] Scheduler started
[INFO] BACKEND SERVICE READY
[INFO] API: http://localhost:8000
[INFO] Docs: http://localhost:8000/api/docs
```

**Access:**
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/api/docs
- Alternative Docs: http://localhost:8000/api/redoc

### Production Mode

```bash
# Install gunicorn first
pip install gunicorn

# Run with gunicorn
gunicorn backend.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --access-logfile logs/access.log \
    --error-logfile logs/error.log
```

**Why gunicorn in production:**
- Process management (auto-restart on crash)
- Multiple workers (utilize CPU cores)
- Graceful reloads (zero downtime)
- Better logging
- Battle-tested

### Standalone Scheduler (No API)

If you only want to run the scheduler without API:

```bash
python backend/scheduler.py
```

**Use case:**
- Separate API and worker processes
- Testing scheduler independently
- Dedicated analysis server

## Testing

### 1. Test Database Connection

```bash
python backend/database.py
```

**Expected output:**
```
Testing database connection...
Initializing schema...
Testing stock data insert...
[DB] Saved 1 rows of stock data for TEST.NS
Testing signal insert...
Testing signal retrieval...
Retrieved 1 signals

[SUCCESS] All database tests passed
```

### 2. Test API Endpoints

```bash
# Start backend
python backend/main.py

# In another terminal:

# Health check
curl http://localhost:8000/

# Latest signals
curl http://localhost:8000/api/signals/latest

# Specific stock
curl http://localhost:8000/api/signals/RELIANCE.NS

# Trigger manual analysis
curl http://localhost:8000/api/admin/trigger-analysis

# Scheduler status
curl http://localhost:8000/api/admin/scheduler/status
```

### 3. Test Scheduler

```bash
# Trigger analysis immediately (don't wait for schedule)
curl -X GET http://localhost:8000/api/admin/trigger-analysis

# Check logs
tail -f logs/backend.log
```

## API Documentation

### Interactive Documentation

Visit http://localhost:8000/api/docs

**Features:**
- Try out endpoints directly in browser
- See request/response schemas
- View example responses
- Download OpenAPI spec

### Key Endpoints

#### Get Latest Signals
```http
GET /api/signals/latest?limit=100
```

**Response:**
```json
[
  {
    "symbol": "RELIANCE.NS",
    "date": "2025-01-15",
    "signal": "BUY",
    "predicted_return": 0.015,
    "actual_return": 0.012,
    "confidence": 0.85,
    "conf_lower": 0.005,
    "conf_upper": 0.025,
    "metadata": {"RSI": 45, "MACD": 0.5},
    "current_price": 2530.0
  }
]
```

#### Get Signals by Symbol
```http
GET /api/signals/RELIANCE.NS?start_date=2025-01-01&end_date=2025-01-31
```

#### Trigger Manual Analysis
```http
GET /api/admin/trigger-analysis
```

**Response:**
```json
{
  "message": "Analysis job triggered successfully",
  "status": "running",
  "timestamp": "2025-01-15T09:00:00"
}
```

## Monitoring and Logs

### Log Files

Logs stored in `logs/` directory:
- `backend.log` - Main application logs
- `scheduler.log` - Scheduler-specific logs

### View Logs

```bash
# Real-time monitoring
tail -f logs/backend.log

# Search logs
grep "ERROR" logs/backend.log

# Last 100 lines
tail -n 100 logs/backend.log
```

### Monitoring Endpoints

#### Health Check
```bash
curl http://localhost:8000/
```

#### Database Status
```bash
curl http://localhost:8000/api/admin/database/status
```

**Response:**
```json
{
  "connected": true,
  "latency_ms": 2.45,
  "pool_size": 10,
  "pool_free": 8
}
```

#### Scheduler Status
```bash
curl http://localhost:8000/api/admin/scheduler/status
```

**Response:**
```json
{
  "running": true,
  "jobs": [
    {
      "id": "daily_morning_analysis",
      "name": "Daily Stock Analysis (Market Open)",
      "next_run": "2025-01-16T09:15:00",
      "trigger": "cron[day_of_week='mon-fri', hour='9', minute='15']"
    }
  ],
  "current_time": "2025-01-15T10:30:00"
}
```

## Troubleshooting

### Database Connection Errors

**Error:** `Connection refused`

**Solution:**
1. Check PostgreSQL is running:
   ```bash
   # Windows
   sc query postgresql-x64-14

   # Linux
   sudo systemctl status postgresql

   # Mac
   brew services list
   ```

2. Verify connection parameters in `.env`
3. Check firewall (port 5432 open)

### Import Errors

**Error:** `ModuleNotFoundError: No module named 'fastapi'`

**Solution:**
```bash
# Ensure virtual environment activated
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# Reinstall dependencies
pip install -r backend/requirements.txt
```

### Scheduler Not Running

**Error:** No analysis jobs executing

**Solution:**
1. Check scheduler status:
   ```bash
   curl http://localhost:8000/api/admin/scheduler/status
   ```

2. Trigger manually to test:
   ```bash
   curl http://localhost:8000/api/admin/trigger-analysis
   ```

3. Check logs for errors:
   ```bash
   tail -f logs/backend.log | grep scheduler
   ```

### Port Already in Use

**Error:** `Address already in use: 8000`

**Solution:**
```bash
# Find process using port 8000
# Windows
netstat -ano | findstr :8000

# Linux/Mac
lsof -i :8000

# Kill process
# Windows
taskkill /PID <PID> /F

# Linux/Mac
kill -9 <PID>
```

## Security Considerations

### Production Checklist

- [ ] Use environment variables for all secrets
- [ ] Change default PostgreSQL password
- [ ] Create dedicated database user (not postgres)
- [ ] Enable PostgreSQL SSL connections
- [ ] Set up firewall (only allow API port)
- [ ] Add authentication to admin endpoints
- [ ] Configure CORS allowed origins (not *)
- [ ] Enable HTTPS (use reverse proxy like nginx)
- [ ] Set up monitoring (Prometheus, Datadog)
- [ ] Configure log rotation (prevent disk fill)
- [ ] Regular database backups
- [ ] Use gunicorn in production (not uvicorn directly)

### Example nginx Configuration

```nginx
server {
    listen 80;
    server_name yourapp.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Performance Tuning

### Database

```sql
-- Create indexes for common queries
CREATE INDEX CONCURRENTLY idx_signals_symbol_date
ON signals(symbol, date DESC);

-- Analyze tables for query optimizer
ANALYZE stock_data;
ANALYZE signals;

-- Vacuum to reclaim space
VACUUM ANALYZE;
```

### Connection Pool

Adjust in `database.py`:
```python
self.pool = await asyncpg.create_pool(
    min_size=5,   # Increase for high load
    max_size=20,  # Increase for many concurrent users
    command_timeout=60
)
```

### API Workers

Increase gunicorn workers:
```bash
gunicorn backend.main:app \
    --workers 8 \  # 2-4x CPU cores
    --worker-class uvicorn.workers.UvicornWorker
```

## Deployment

### Docker (Recommended)

Create `Dockerfile`:
```dockerfile
FROM python:3.10.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["gunicorn", "backend.main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000"]
```

### Docker Compose

Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:14
    environment:
      POSTGRES_DB: trading_signals
      POSTGRES_PASSWORD: your_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: .
    depends_on:
      - postgres
    ports:
      - "8000:8000"
    environment:
      DB_HOST: postgres
      DB_PASSWORD: your_password
    volumes:
      - ./logs:/app/logs

volumes:
  postgres_data:
```

Run:
```bash
docker-compose up -d
```

## Support

For issues or questions:
1. Check this README
2. Review logs in `logs/` directory
3. Test endpoints using API docs (http://localhost:8000/api/docs)
4. Check backend code comments for detailed explanations

## License

MIT License - See main project README
