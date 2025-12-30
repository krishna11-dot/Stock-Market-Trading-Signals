"""
FastAPI Application for Stock Trading Signal Backend

PURPOSE:
    Provides REST API endpoints for accessing trading signals and stock data.
    Serves as the bridge between the frontend (React) and the database.

WHY FASTAPI OVER FLASK:
    Flask (traditional choice):
    - Synchronous (WSGI) - blocks on database calls
    - Manual async support (requires gevent or asyncio patches)
    - Older, more mature ecosystem

    FastAPI (modern choice):
    - Asynchronous (ASGI) - non-blocking I/O
    - Built-in async/await support (works naturally with asyncpg)
    - Automatic OpenAPI documentation (interactive API docs)
    - Pydantic validation (type checking, data validation)
    - Better performance (benchmarks show 2-3x faster than Flask)

    For this system:
    - Database queries are I/O bound (waiting for PostgreSQL)
    - Async allows handling many concurrent requests with single thread
    - No need for gunicorn workers (uvicorn handles concurrency via async)

WHY ASGI OVER WSGI:
    WSGI (Web Server Gateway Interface):
    - Synchronous protocol
    - One thread/process per request
    - Blocks on I/O (database, file reads)

    ASGI (Asynchronous Server Gateway Interface):
    - Async protocol
    - Event loop handles many requests concurrently
    - Doesn't block on I/O (uses await)

    Example:
        WSGI (Flask): 100 concurrent requests = 100 threads (high memory)
        ASGI (FastAPI): 100 concurrent requests = 1 thread + event loop (low memory)

API DESIGN PHILOSOPHY:
    RESTful principles:
    - GET: Read data (idempotent, cacheable)
    - POST: Create data (not idempotent)
    - PUT: Update data (idempotent)
    - DELETE: Remove data

    URL structure:
    - /api/signals - Collection of all signals
    - /api/signals/{symbol} - Signals for specific stock
    - /api/signals/latest - Special query (most recent)

    WHY /api PREFIX:
    - Separates API routes from frontend routes
    - Allows serving React app on same domain (proxy setup)
    - Versioning possible (/api/v1, /api/v2)

CORS (Cross-Origin Resource Sharing):
    WHY NEEDED:
    - Frontend (React on localhost:3000) calls backend (FastAPI on localhost:8000)
    - Browsers block cross-origin requests by default (security)
    - CORS headers tell browser "this is allowed"

    SECURITY NOTE:
    - Development: Allow all origins (*)
    - Production: Only allow specific domains (https://yourapp.com)

PYDANTIC MODELS:
    WHY RESPONSE MODELS:
    - Type safety (ensures API returns correct structure)
    - Automatic validation (FastAPI checks types)
    - OpenAPI documentation (auto-generates API docs)
    - IDE autocomplete (better developer experience)

    Example:
        Without Pydantic: return {"symbol": "RELIANCE", "signal": "BUY"}
        With Pydantic: return SignalResponse(symbol="RELIANCE", signal=SignalType.BUY)
        FastAPI validates SignalType is valid enum, converts to JSON, documents schema.

ERROR HANDLING:
    HTTP status codes:
    - 200: Success
    - 404: Resource not found (invalid symbol)
    - 422: Validation error (invalid date format)
    - 500: Server error (database down)

    WHY DETAILED ERRORS:
    - Frontend can display user-friendly messages
    - Debugging easier (know what went wrong)
    - API consumers can handle errors programmatically

STARTUP/SHUTDOWN EVENTS:
    WHY LIFESPAN:
    - Database connection pool created once on startup (not per request)
    - Connections closed gracefully on shutdown
    - Prevents connection leaks

    Without lifespan:
    - Each request creates new database connection (slow, resource intensive)
    - Connections not cleaned up (max connections exhausted)

DEPENDENCY INJECTION:
    FastAPI's get_db():
    - Ensures database is available for each request
    - Handles errors if database not initialized
    - Allows mocking for tests

    Pattern:
        @app.get("/signals")
        async def get_signals(db: DatabaseManager = Depends(get_db)):
            # db is automatically injected, no global variables
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Optional
import datetime as dt
from enum import Enum
from contextlib import asynccontextmanager

from database import DatabaseManager


# ============================================================================
# PYDANTIC MODELS (Request/Response Schemas)
# ============================================================================

class SignalType(str, Enum):
    """
    Enumeration of valid signal types.

    WHY ENUM:
    - Type safety (can't accidentally pass "BUUY" typo)
    - IDE autocomplete
    - Validation (FastAPI rejects invalid values)
    - Documentation (OpenAPI shows allowed values)
    """
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class SignalResponse(BaseModel):
    """
    Response model for a single trading signal.

    WHY SEPARATE RESPONSE MODEL:
    - Decouples database schema from API contract
    - Can change database without breaking API
    - Omits internal fields (created_at, run_id)
    - Adds computed fields (e.g., signal_age_days)

    Field descriptions appear in OpenAPI docs.
    """
    symbol: str = Field(..., description="Stock ticker symbol (e.g., RELIANCE.NS)")
    date: dt.date = Field(..., description="Trading date for this signal")
    signal: SignalType = Field(..., description="Trading action: BUY, SELL, or HOLD")
    predicted_return: float = Field(..., description="ARIMA predicted return (decimal, e.g., 0.015 = 1.5%)")
    actual_return: Optional[float] = Field(None, description="Realized return if available (null for future dates)")
    confidence: float = Field(..., ge=0, le=1, description="Prediction confidence score [0, 1]")
    conf_lower: Optional[float] = Field(None, description="Lower bound of 95% confidence interval")
    conf_upper: Optional[float] = Field(None, description="Upper bound of 95% confidence interval")
    metadata: Optional[dict] = Field(None, description="Additional technical indicators (RSI, MACD, etc.)")
    current_price: Optional[float] = Field(None, description="Current stock price if available")

    @validator('metadata', pre=True)
    def parse_metadata(cls, v):
        """Parse metadata from JSON string to dict if needed."""
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    class Config:
        """
        Pydantic configuration.

        orm_mode: Allows creating model from database row (dict-like object)
        """
        from_attributes = True


class StockDataResponse(BaseModel):
    """
    Response model for historical stock price data.
    """
    symbol: str
    date: dt.date
    open: float
    high: float
    low: float
    close: float
    volume: int
    returns: Optional[float]

    class Config:
        from_attributes = True


class AnalysisRunResponse(BaseModel):
    """
    Response model for analysis run metadata.
    """
    run_id: int
    symbols: List[str]
    start_time: dt.datetime
    end_time: Optional[dt.datetime]
    status: str
    metrics: Optional[dict]
    error_message: Optional[str]

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """
    Health check response.

    WHY HEALTH ENDPOINT:
    - Load balancers check if service is alive
    - Monitoring systems detect outages
    - Deployment verification (new version working?)
    """
    status: str
    timestamp: dt.datetime
    database_connected: bool


# ============================================================================
# GLOBAL STATE
# ============================================================================

db_manager: Optional[DatabaseManager] = None


# ============================================================================
# LIFESPAN CONTEXT MANAGER
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager - initializes database and scheduler.
    """
    global db_manager

    import os
    import logging
    from dotenv import load_dotenv

    logger = logging.getLogger(__name__)
    load_dotenv()

    scheduler_instance = None

    logger.info("="*70)
    logger.info("[API LIFESPAN] Starting up...")
    logger.info(f"[API LIFESPAN] Timestamp: {dt.datetime.now()}")
    logger.info(f"[API LIFESPAN] db_manager before init: {db_manager}")

    # Startup: Initialize database
    try:
        db_manager = DatabaseManager(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', 5432)),
            database=os.getenv('DB_NAME', 'trading_signals'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'password')
        )
        await db_manager.connect()
        await db_manager.initialize_schema()
        logger.info("[API LIFESPAN] Database initialized successfully")
        logger.info(f"[API LIFESPAN] db_manager after init: {db_manager}")

        # Start scheduler
        from scheduler import AnalysisScheduler
        scheduler_instance = AnalysisScheduler()
        await scheduler_instance.start()
        logger.info("[API LIFESPAN] Scheduler started successfully")

    except Exception as e:
        logger.error(f"[API LIFESPAN ERROR] Failed to initialize: {e}")
        logger.exception(e)
        logger.warning("[API LIFESPAN] Starting in degraded mode")

    logger.info("[API LIFESPAN] Startup complete")
    logger.info("="*70)

    yield  # Application runs here

    # Shutdown: Clean up resources
    print("\n[API] Shutting down...")
    if scheduler_instance:
        await scheduler_instance.shutdown()
        print("[API] Scheduler stopped")
    if db_manager:
        await db_manager.close()
        print("[API] Database closed")
    print("[API] Shutdown complete")


# ============================================================================
# FASTAPI APPLICATION
# ============================================================================

app = FastAPI(
    title="Stock Trading Signal API",
    description="""
    REST API for accessing stock trading signals generated by ARIMA time series analysis.

    Features:
    - Retrieve latest signals across all stocks
    - Query historical signals by symbol and date range
    - Access raw stock price data
    - View analysis run metadata and performance metrics

    Technical stack:
    - FastAPI (async Python web framework)
    - PostgreSQL (relational database)
    - asyncpg (async PostgreSQL driver)
    """,
    version="1.0.0",
    lifespan=lifespan,  # Integrated lifespan that starts DB + scheduler
    docs_url="/api/docs",  # OpenAPI documentation at /api/docs
    redoc_url="/api/redoc"  # Alternative docs at /api/redoc
)


# ============================================================================
# CORS MIDDLEWARE
# ============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods (GET, POST, etc.)
    allow_headers=["*"],  # Allow all headers
)

"""
CORS CONFIGURATION EXPLAINED:

allow_origins:
    Development: ["http://localhost:3000"]
    Production: ["https://yourapp.com", "https://www.yourapp.com"]
    Never use ["*"] in production (security risk)

allow_credentials:
    True: Allow cookies, auth headers
    False: No credentials allowed
    Required if using session-based auth

allow_methods:
    ["*"]: All methods (GET, POST, PUT, DELETE, etc.)
    ["GET", "POST"]: Only these methods
    Restrict in production based on actual needs

allow_headers:
    ["*"]: All headers
    ["Content-Type", "Authorization"]: Only these
    Restrict in production for security
"""


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

async def get_db() -> DatabaseManager:
    """
    Dependency injection for database manager.

    WHY THIS PATTERN:
    - Ensures database is initialized before use
    - Single source of truth (db_manager global)
    - Allows mocking in tests (override this dependency)
    - Clean error handling if database not available

    USAGE:
        @app.get("/endpoint")
        async def endpoint(db: DatabaseManager = Depends(get_db)):
            # db is automatically injected here

    FastAPI automatically:
    1. Calls get_db()
    2. Passes returned DatabaseManager to endpoint function
    3. Handles errors if get_db raises exception
    """
    if db_manager is None:
        raise HTTPException(
            status_code=500,
            detail="Database not initialized. Check server logs."
        )
    return db_manager


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/api/debug/db-manager-state")
async def debug_db_manager_state():
    """
    DEBUG ENDPOINT: Check db_manager state directly (no dependency injection).
    This bypasses the Depends(get_db) to see if db_manager is actually set.
    """
    global db_manager
    return {
        "db_manager_is_none": db_manager is None,
        "db_manager_type": str(type(db_manager)) if db_manager else "None",
        "has_pool_attr": hasattr(db_manager, 'pool') if db_manager else False,
        "pool_is_none": db_manager.pool is None if (db_manager and hasattr(db_manager, 'pool')) else "N/A",
        "db_manager_repr": repr(db_manager) if db_manager else "None"
    }


@app.get("/", response_model=HealthResponse)
async def root(db: DatabaseManager = Depends(get_db)):
    """
    Health check endpoint.

    WHY AT ROOT:
    - Simple URL for load balancers (/)
    - Quick check if service is alive
    - Returns minimal data (fast response)

    RESPONSE:
    - status: "healthy" if service running
    - timestamp: Server time (detect clock skew)
    - database_connected: True if database accessible

    USE CASES:
    - Load balancer health check
    - Monitoring system (Prometheus, Datadog)
    - Deployment verification (did new version start?)
    """
    db_connected = db is not None

    return HealthResponse(
        status="healthy",
        timestamp=dt.datetime.now(),
        database_connected=db_connected
    )


@app.get("/api/signals/latest", response_model=List[SignalResponse])
async def get_latest_signals(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of signals to return"),
    db: DatabaseManager = Depends(get_db)
):
    """
    Get the most recent trading signals across all stocks.

    QUERY PARAMETERS:
    - limit: Maximum signals to return (default 100, max 1000)

    WHY LIMIT PARAMETER:
    - Prevents accidentally returning millions of rows
    - Allows pagination (limit=50, then next 50)
    - Protects database from expensive queries
    - Reduces network transfer (faster response)

    WHY Query() VALIDATION:
    - ge=1: Must be at least 1 (can't request 0 or negative)
    - le=1000: Maximum 1000 (prevents abuse)
    - FastAPI validates automatically (rejects invalid requests with 422)

    RESPONSE:
    - List of signals ordered by date descending (newest first)
    - Each signal includes prediction, confidence, metadata

    USE CASE:
    - Dashboard showing "Latest signals for all stocks"
    - Alert system checking for new BUY signals
    """
    try:
        signals = await db.get_latest_signals(limit=limit)
        return signals
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/api/signals/{symbol}", response_model=List[SignalResponse])
async def get_signals_by_symbol(
    symbol: str,
    start_date: Optional[dt.date] = Query(None, description="Filter signals from this date (YYYY-MM-DD)"),
    end_date: Optional[dt.date] = Query(None, description="Filter signals until this date (YYYY-MM-DD)"),
    db: DatabaseManager = Depends(get_db)
):
    """
    Get trading signals for a specific stock symbol.

    PATH PARAMETERS:
    - symbol: Stock ticker (e.g., RELIANCE.NS)

    QUERY PARAMETERS (optional):
    - start_date: Include signals from this date onwards
    - end_date: Include signals up to this date

    WHY PATH vs QUERY PARAMETERS:
    - Path (/api/signals/{symbol}): Required, identifies resource
    - Query (?start_date=...): Optional, filters resource

    DATE FILTERING EXAMPLES:
    - All signals: GET /api/signals/RELIANCE.NS
    - Signals in 2024: GET /api/signals/RELIANCE.NS?start_date=2024-01-01&end_date=2024-12-31
    - Recent signals: GET /api/signals/RELIANCE.NS?start_date=2025-01-01

    RESPONSE:
    - List of signals for this stock, ordered chronologically
    - Empty list if symbol not found (not an error)

    ERROR HANDLING:
    - Invalid date format: 422 (validation error)
    - Database error: 500 (server error)

    USE CASES:
    - Stock detail page (show all RELIANCE signals)
    - Backtesting (how did RELIANCE perform in 2024?)
    - Chart visualization (plot signals on price chart)
    """
    try:
        signals = await db.get_signals_by_symbol(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date
        )

        if not signals:
            # Not an error, just no data
            # Return empty list, not 404
            # WHY: Stock might be valid but no signals yet
            return []

        return signals
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/api/signals/symbol/{symbol}/latest", response_model=Optional[SignalResponse])
async def get_latest_signal_for_symbol(
    symbol: str,
    db: DatabaseManager = Depends(get_db)
):
    """
    Get the most recent signal for a specific stock.

    PATH PARAMETERS:
    - symbol: Stock ticker

    WHY SEPARATE ENDPOINT:
    - Common query: "What's the latest signal for RELIANCE?"
    - More efficient than fetching all signals and taking first
    - Single result (not array)

    RESPONSE:
    - Single SignalResponse object
    - null if no signals found for this symbol

    USE CASE:
    - Stock ticker widget (show latest signal next to price)
    - Alert system (check if latest signal is BUY)
    """
    try:
        signals = await db.get_signals_by_symbol(symbol=symbol)

        if not signals:
            return None

        # Return most recent (signals ordered by date ascending, so take last)
        return signals[-1]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")


@app.get("/api/stocks/{symbol}", response_model=List[StockDataResponse])
async def get_stock_data(
    symbol: str,
    start_date: Optional[dt.date] = Query(None),
    end_date: Optional[dt.date] = Query(None),
    db: DatabaseManager = Depends(get_db)
):
    """
    Get historical OHLCV price data for a stock.

    WHY SEPARATE FROM SIGNALS:
    - Price data is raw (no predictions)
    - Used for charting (candlestick charts)
    - Large datasets (daily data for years)

    USE CASE:
    - Price chart visualization
    - Backtesting framework (needs historical prices)
    - Data export (download price history)
    """
    # TODO: Implement get_stock_data in DatabaseManager
    # For now, return empty list
    return []


@app.get("/api/analysis/runs", response_model=List[AnalysisRunResponse])
async def get_analysis_runs(
    limit: int = Query(50, ge=1, le=100),
    db: DatabaseManager = Depends(get_db)
):
    """
    Get recent analysis run metadata.

    WHY EXPOSE THIS:
    - Debugging: "When was analysis last run?"
    - Monitoring: "Are runs completing successfully?"
    - Comparison: "Did v2 model improve over v1?"

    RESPONSE:
    - List of analysis runs with start/end times, status, metrics

    USE CASE:
    - Admin dashboard showing system health
    - Performance tracking over time
    """
    # TODO: Implement get_analysis_runs in DatabaseManager
    return []


@app.post("/api/analysis/trigger")
async def trigger_analysis(db: DatabaseManager = Depends(get_db)):
    """
    Manually trigger stock analysis for all configured symbols.

    This endpoint runs the analysis immediately instead of waiting
    for the scheduled run at 9:15 AM.

    USE CASE:
    - Testing the analysis pipeline
    - Backfilling data
    - Getting fresh signals on demand
    """
    try:
        from scheduler import run_stock_analysis
        import sys
        import os

        # Add project root to path to import config
        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
        from config.config import SYMBOLS

        # Run the analysis function directly
        await run_stock_analysis()

        return {
            "status": "success",
            "message": f"Analysis completed for {len(SYMBOLS)} symbols",
            "symbols": SYMBOLS,
            "timestamp": dt.datetime.now().isoformat()
        }
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}\n{traceback.format_exc()}")


# ============================================================================
# MAIN (for development testing)
# ============================================================================

if __name__ == "__main__":
    """
    Run API server directly for development.

    USAGE:
        python backend/api.py

    This starts uvicorn server on http://localhost:8000

    WHY UVICORN:
    - ASGI server (async-compatible)
    - Fast (Cython-based HTTP parser)
    - Auto-reload on code changes (--reload flag)

    PRODUCTION:
    - Use gunicorn with uvicorn workers
    - Command: gunicorn -w 4 -k uvicorn.workers.UvicornWorker backend.api:app

    API DOCUMENTATION:
    - Interactive docs: http://localhost:8000/api/docs
    - Alternative docs: http://localhost:8000/api/redoc
    - OpenAPI spec: http://localhost:8000/openapi.json
    """
    import uvicorn

    print("Starting API server...")
    print("Documentation: http://localhost:8000/api/docs")
    print("Health check: http://localhost:8000/")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run(
        "backend.api:app",
        host="0.0.0.0",  # Listen on all interfaces (accessible from other machines)
        port=8000,
        reload=True,  # Auto-reload on code changes (development only)
        log_level="info"
    )
