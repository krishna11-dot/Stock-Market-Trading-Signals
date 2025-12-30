"""
Automated Scheduler for Stock Analysis

PURPOSE:
    Runs stock analysis pipeline at configured intervals without manual intervention.
    Coordinates data fetching, signal generation, and database storage.

WHY APSCHEDULER:
    Alternative options:
    1. Cron (Linux system scheduler)
       - Pro: Simple, OS-level, no Python code needed
       - Con: Not cross-platform (Windows uses Task Scheduler)
       - Con: No programmatic control (can't pause/resume from code)

    2. Celery (distributed task queue)
       - Pro: Scalable, distributed workers, retry logic
       - Con: Requires message broker (Redis/RabbitMQ)
       - Con: Overkill for single-server application

    3. APScheduler (Python scheduling library)
       - Pro: Cross-platform (works on Windows, Linux, Mac)
       - Pro: Programmatic control (start/stop/modify from code)
       - Pro: Multiple scheduler types (background, blocking, async)
       - Pro: No external dependencies (no message broker needed)
       - Con: Single-process only (no distributed workers)

    For this system:
    - Single server deployment (no need for Celery)
    - Cross-platform requirement (cron not viable for Windows)
    - Need integration with FastAPI (APScheduler works in same process)

SCHEDULER TYPES IN APSCHEDULER:

    1. BackgroundScheduler:
       - Runs in separate thread
       - Doesn't block main thread
       - Used when scheduler runs alongside other code (FastAPI server)

    2. BlockingScheduler:
       - Runs in main thread
       - Blocks until stopped
       - Used for standalone scheduler (no other code running)

    3. AsyncIOScheduler:
       - Async-aware scheduler
       - Works with async/await
       - Best for async frameworks like FastAPI

    This system uses AsyncIOScheduler:
    - FastAPI is async
    - Database operations are async (asyncpg)
    - Scheduler jobs should be async for consistency

CRON VS INTERVAL TRIGGERS:

    Cron Trigger:
    - Schedule at specific times (e.g., "9:00 AM every weekday")
    - Best for business logic aligned with clock time
    - Example: Stock market analysis at 9 AM when market opens

    Interval Trigger:
    - Schedule at regular intervals (e.g., "every 6 hours")
    - Best for polling, monitoring, background tasks
    - Example: Health check every 5 minutes

    Date Trigger:
    - Schedule at specific date/time (one-time execution)
    - Best for delayed tasks, reminders
    - Example: Run report on 2025-12-31 23:59

    This system uses Cron Trigger:
    - Stock analysis tied to market hours (specific times)
    - Align with trading day start/end
    - Weekday-only execution (markets closed on weekends)

JOB STORES:

    MemoryJobStore (default):
    - Jobs stored in RAM
    - Lost on restart
    - Fast, simple
    - Used when job config is in code (recreated on restart)

    SQLAlchemyJobStore:
    - Jobs stored in database
    - Persist across restarts
    - Allows dynamic job creation
    - Used when jobs created by users via API

    This system uses MemoryJobStore:
    - Jobs defined in code (not user-created)
    - Application restart recreates jobs
    - Simpler, no additional database tables needed

EXECUTORS:

    ThreadPoolExecutor:
    - Runs jobs in thread pool
    - For I/O-bound jobs
    - Multiple jobs run concurrently (threads)

    ProcessPoolExecutor:
    - Runs jobs in process pool
    - For CPU-bound jobs (parallel processing)
    - True parallelism (bypasses Python GIL)

    AsyncIOExecutor:
    - Runs async jobs
    - Works with async/await
    - Single-threaded event loop

    This system uses AsyncIOExecutor:
    - Jobs are async functions
    - Database operations are async
    - Matches FastAPI's async nature

MISFIRE HANDLING:

    What is misfire:
    - Scheduled job didn't run at expected time
    - Reasons: System down, job still running from previous trigger

    Misfire grace time:
    - How late can a job start before it's considered "missed"
    - Example: Job scheduled at 9:00 AM, grace time 300s
    - If system starts at 9:04 AM, job still runs
    - If system starts at 9:06 AM, job skipped (too late)

    Coalesce:
    - If multiple triggers missed, run job once (not multiple times)
    - Example: System down for 3 days, daily job scheduled
    - Coalesce=True: Run once when system comes up
    - Coalesce=False: Run 3 times to catch up

    This system:
    - misfire_grace_time=3600 (1 hour): Allow late starts
    - coalesce=True: Don't run multiple times if multiple triggers missed

ERROR HANDLING IN SCHEDULED JOBS:

    Why critical:
    - Uncaught exceptions crash the scheduler
    - No one watching (this is automated)
    - Silent failures are worst (think it's working but it's not)

    Strategy:
    1. Try-except around entire job
    2. Log errors to file (not just console)
    3. Send alerts on failure (email, Slack, PagerDuty)
    4. Mark analysis run as FAILED in database
    5. Don't let one failure stop future jobs

PREVENTING CONCURRENT RUNS:

    Problem:
    - Job scheduled every hour
    - Job takes 90 minutes to run
    - At 2:00 PM, job from 1:00 PM still running
    - Scheduler starts another job (now 2 running concurrently)

    Issues:
    - Database conflicts (both writing to same table)
    - Resource exhaustion (2x memory, 2x CPU)
    - Race conditions (unpredictable behavior)

    Solutions:
    1. max_instances=1: APScheduler enforces only 1 instance
    2. Job duration check: Skip if previous run not complete
    3. Lock file: Create file when job starts, delete when done

    This system uses max_instances=1:
    - Simple, built-in solution
    - Scheduler handles enforcement
    - Logs warning if job still running

MONITORING AND OBSERVABILITY:

    Logging:
    - Log every job execution (start time, end time, status)
    - Log errors with full stack traces
    - Rotate log files (don't fill disk)

    Metrics:
    - Job duration (track if getting slower)
    - Success/failure rate (detect degradation)
    - Queue length (how many jobs pending)

    Alerts:
    - Job failed (immediate notification)
    - Job duration > threshold (performance degradation)
    - Job not run in X hours (scheduler stopped)

    Database tracking:
    - analysis_runs table stores metadata
    - Can query "When was last successful run?"
    - Historical trend analysis
"""

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
from typing import Optional
import logging
from dotenv import load_dotenv

from database import DatabaseManager
import sys
import os

# Load environment variables
load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config.config import SYMBOLS, START_DATE, END_DATE


# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),  # Log to file
        logging.StreamHandler()  # Also log to console
    ]
)

logger = logging.getLogger(__name__)

"""
LOGGING BEST PRACTICES:

Format components:
- %(asctime)s: Timestamp (2025-01-15 09:00:00)
- %(levelname)s: Log level (INFO, ERROR, WARNING)
- %(name)s: Logger name (identifies source module)
- %(message)s: The actual log message

Handlers:
- FileHandler: Persistent logs (survive restarts)
- StreamHandler: Console output (for development)

Log levels:
- DEBUG: Detailed diagnostic info (variable values)
- INFO: General informational messages (job started)
- WARNING: Something unexpected but not error (high latency)
- ERROR: Error occurred but application continues (database timeout)
- CRITICAL: Severe error, application may crash

This system logs to file:
- Persistent record of all executions
- Can analyze historical patterns
- Required for production troubleshooting
"""


# ============================================================================
# ANALYSIS JOB
# ============================================================================

async def run_stock_analysis():
    """
    Main scheduled job: Analyze all stocks and generate signals.

    EXECUTION FLOW:
    1. Connect to database
    2. Create analysis run record (tracking)
    3. For each stock:
       a. Fetch latest data from Yahoo Finance
       b. Run preprocessing (returns, technical indicators)
       c. Run ARIMA model (predictions)
       d. Generate signals (BUY/SELL/HOLD)
       e. Save to database
    4. Calculate aggregate metrics
    5. Mark analysis run as complete

    ERROR HANDLING:
    - Wrap entire job in try-except
    - Log errors with full stack trace
    - Mark run as FAILED in database
    - Don't crash scheduler (allow next run)

    IDEMPOTENCY:
    - Safe to run multiple times for same date
    - Database upsert (update if exists)
    - No side effects beyond database writes

    PERFORMANCE CONSIDERATIONS:
    - Sequential processing (one stock at a time)
    - Could parallelize with asyncio.gather()
    - Rate limiting prevents parallelization (Yahoo Finance blocks)
    - Trade-off: Speed vs API stability

    WHY ASYNC:
    - Database operations are async (await)
    - FastAPI runs async event loop
    - Scheduler must be async-compatible
    - Allows concurrent API requests while analysis runs
    """
    logger.info("="*70)
    logger.info("SCHEDULED STOCK ANALYSIS STARTED")
    logger.info("="*70)

    db = None
    run_id = None
    start_time = datetime.now()

    try:
        # Connect to database
        logger.info("Connecting to database...")
        db = DatabaseManager(
            host=os.getenv('DB_HOST', 'localhost'),
            port=int(os.getenv('DB_PORT', 5432)),
            database=os.getenv('DB_NAME', 'trading_signals'),
            user=os.getenv('DB_USER', 'postgres'),
            password=os.getenv('DB_PASSWORD', 'password')
        )
        await db.connect()
        await db.initialize_schema()

        # Create analysis run record
        logger.info(f"Creating analysis run for symbols: {SYMBOLS}")
        run_id = await db.create_analysis_run(
            symbols=SYMBOLS,
            start_time=start_time
        )
        logger.info(f"Analysis run ID: {run_id}")

        # Import analysis modules (lazy import to avoid circular dependencies)
        from data.data_loader import fetch_stock_data
        from preprocessing.preprocessor import preprocess_stock
        from models.arima_model import walk_forward_validation
        from signals.decision_box import generate_all_signals, simulate_trading_positions
        from validation.metrics import calculate_all_metrics

        # Process each stock
        all_metrics = {}

        for symbol in SYMBOLS:
            logger.info(f"\n{'-'*70}")
            logger.info(f"Processing {symbol}")
            logger.info(f"{'-'*70}")

            try:
                # Fetch data
                logger.info(f"  [1/5] Fetching data for {symbol}...")
                df = fetch_stock_data(symbol, START_DATE, END_DATE)

                # Save raw stock data to database
                logger.info(f"  [2/5] Saving stock data to database...")
                stock_data_records = []
                for idx, row in df.iterrows():
                    stock_data_records.append({
                        'date': idx.date(),
                        'open': float(row['Open']),
                        'high': float(row['High']),
                        'low': float(row['Low']),
                        'close': float(row['Close']),
                        'volume': int(row['Volume']),
                        'returns': None  # Calculated in preprocessing
                    })
                await db.save_stock_data(symbol, stock_data_records)

                # Preprocess
                logger.info(f"  [3/5] Preprocessing {symbol}...")
                df_processed = preprocess_stock(df, symbol=symbol)

                # Run ARIMA
                logger.info(f"  [4/5] Running ARIMA model for {symbol}...")
                predictions_df = walk_forward_validation(df_processed)

                # Generate signals
                logger.info(f"  [5/5] Generating trading signals for {symbol}...")
                signals_df = generate_all_signals(predictions_df)
                signals_df = simulate_trading_positions(signals_df)

                # Align actual returns
                test_dates = predictions_df.index
                signals_df['actual_return'] = predictions_df['actual_return']

                # Calculate metrics
                metrics = calculate_all_metrics(predictions_df, signals_df)
                all_metrics[symbol] = metrics

                # Save signals to database
                logger.info(f"  Saving {len(signals_df)} signals to database...")
                for idx, row in signals_df.iterrows():
                    await db.save_signal(
                        symbol=symbol,
                        date=idx.date(),
                        signal=row['signal'],
                        predicted_return=float(row['predicted_return']),
                        actual_return=float(row.get('actual_return', 0)),
                        confidence=float(row['confidence']),
                        conf_lower=float(row['conf_lower']),
                        conf_upper=float(row['conf_upper']),
                        metadata={
                            'direction_accuracy': float(metrics['direction_accuracy']),
                            'win_rate': float(metrics['win_rate'])
                        },
                        run_id=run_id
                    )

                logger.info(f"  [SUCCESS] {symbol} completed")

            except Exception as e:
                logger.error(f"  [ERROR] Failed to process {symbol}: {e}")
                logger.exception(e)  # Log full stack trace
                # Continue to next stock (don't let one failure stop everything)
                continue

        # Mark run as complete
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        logger.info(f"\n{'='*70}")
        logger.info("ANALYSIS COMPLETE")
        logger.info(f"{'='*70}")
        logger.info(f"Duration: {duration:.1f} seconds")
        logger.info(f"Stocks processed: {len(all_metrics)}/{len(SYMBOLS)}")

        await db.complete_analysis_run(
            run_id=run_id,
            metrics=all_metrics,
            status='SUCCESS'
        )

        logger.info("="*70 + "\n")

    except Exception as e:
        logger.error("FATAL ERROR in scheduled analysis")
        logger.exception(e)

        # Mark run as failed if we created one
        if db and run_id:
            try:
                await db.complete_analysis_run(
                    run_id=run_id,
                    metrics={},
                    status='FAILED',
                    error_message=str(e)
                )
            except Exception as db_error:
                logger.error(f"Failed to update analysis run status: {db_error}")

    finally:
        # Always close database connection
        if db:
            await db.close()


# ============================================================================
# SCHEDULER CONFIGURATION
# ============================================================================

class AnalysisScheduler:
    """
    Wrapper class for APScheduler to manage stock analysis jobs.

    WHY CLASS WRAPPER:
    - Encapsulation (scheduler state contained)
    - Clean startup/shutdown (methods, not global functions)
    - Testable (can mock for unit tests)
    - Extensible (easy to add more scheduled jobs)

    USAGE:
        scheduler = AnalysisScheduler()
        await scheduler.start()
        # ... FastAPI app runs ...
        await scheduler.shutdown()
    """

    def __init__(self):
        """
        Initialize scheduler with AsyncIOExecutor.

        WHY ASYNCIOEXECUTOR:
        - Jobs are async functions
        - Matches FastAPI's async event loop
        - No threading (simpler concurrency model)
        """
        self.scheduler = AsyncIOScheduler()

        logger.info("Scheduler initialized")

    def configure_jobs(self):
        """
        Configure all scheduled jobs.

        JOB CONFIGURATION:

        1. Daily market open analysis:
           - Runs at 9:15 AM Indian time (market opens at 9:15)
           - Weekdays only (Monday-Friday)
           - Analyzes previous day's close and generates signals

        2. Daily market close analysis (optional):
           - Runs at 3:45 PM Indian time (market closes at 3:30)
           - Analyzes intraday data
           - Generates end-of-day signals

        WHY SEPARATE JOBS:
        - Different data availability (open vs close)
        - Different strategies (pre-market vs post-market)
        - Allows disabling one without affecting other

        CRON EXPRESSION FORMAT:
        - day_of_week='mon-fri': Monday through Friday
        - hour=9: 9 AM
        - minute=15: 15 minutes past hour
        - timezone: Important for international deployment

        MISFIRE SETTINGS:
        - misfire_grace_time=3600: Job can start up to 1 hour late
        - coalesce=True: If multiple triggers missed, run once
        - max_instances=1: Only one instance runs at a time
        """

        # Daily analysis at 9:15 AM (market open)
        self.scheduler.add_job(
            run_stock_analysis,
            trigger=CronTrigger(
                day_of_week='mon-fri',  # Weekdays only
                hour=9,                 # 9 AM
                minute=15,              # 15 minutes past
                # timezone='Asia/Kolkata'  # Indian Standard Time (uncomment for production)
            ),
            id='daily_morning_analysis',
            name='Daily Stock Analysis (Market Open)',
            replace_existing=True,  # Replace if job already exists (idempotent)
            misfire_grace_time=3600,  # 1 hour grace period
            coalesce=True,  # Coalesce missed executions
            max_instances=1  # Only one instance at a time
        )

        logger.info("Configured job: Daily Stock Analysis at 9:15 AM (Mon-Fri)")

        # OPTIONAL: Add more jobs here
        # Example: End-of-day analysis
        # self.scheduler.add_job(
        #     run_stock_analysis,
        #     trigger=CronTrigger(day_of_week='mon-fri', hour=15, minute=45),
        #     id='daily_evening_analysis',
        #     name='Daily Stock Analysis (Market Close)',
        #     ...
        # )

    async def start(self):
        """
        Start the scheduler.

        STARTUP SEQUENCE:
        1. Configure jobs (add to scheduler)
        2. Start scheduler (begins checking triggers)
        3. Log next run times (for verification)

        WHY ASYNC START:
        - Scheduler runs in same event loop as FastAPI
        - No separate thread needed
        - Clean integration with async application

        VERIFICATION:
        - Logs next scheduled run for each job
        - Confirms scheduler is active
        - Shows timezone interpretation
        """
        self.configure_jobs()
        self.scheduler.start()

        logger.info("Scheduler started")
        logger.info("Scheduled jobs:")
        for job in self.scheduler.get_jobs():
            next_run = job.next_run_time
            logger.info(f"  - {job.name}: Next run at {next_run}")

    async def shutdown(self):
        """
        Gracefully shutdown the scheduler.

        SHUTDOWN SEQUENCE:
        1. Stop accepting new triggers
        2. Wait for currently running jobs (wait=True)
        3. Close scheduler

        WHY WAIT=TRUE:
        - Prevents interrupting running analysis
        - Ensures database writes complete
        - Clean shutdown (no partial data)

        WHEN CALLED:
        - Application shutdown (Ctrl+C, SIGTERM)
        - Deployment (graceful restart)
        - Maintenance mode
        """
        if self.scheduler.running:
            self.scheduler.shutdown(wait=True)
            logger.info("Scheduler shut down")

    def trigger_now(self, job_id: str):
        """
        Manually trigger a job to run immediately.

        Args:
            job_id: ID of job to trigger (e.g., 'daily_morning_analysis')

        WHY MANUAL TRIGGER:
        - Testing (verify job works)
        - On-demand analysis (user requests refresh)
        - Recover from missed execution

        HOW IT WORKS:
        - Runs job outside normal schedule
        - Doesn't affect next scheduled run
        - Uses same job function (consistency)

        USAGE:
            scheduler.trigger_now('daily_morning_analysis')
        """
        job = self.scheduler.get_job(job_id)
        if job:
            job.modify(next_run_time=datetime.now())
            logger.info(f"Triggered job '{job_id}' to run immediately")
        else:
            logger.warning(f"Job '{job_id}' not found")


# ============================================================================
# INTEGRATION WITH FASTAPI
# ============================================================================

# Global scheduler instance
scheduler_instance: Optional[AnalysisScheduler] = None


async def startup_scheduler():
    """
    Start scheduler on FastAPI application startup.

    CALLED BY:
    - FastAPI lifespan event
    - On application start

    CREATES:
    - Global scheduler instance
    - Starts background scheduling
    """
    global scheduler_instance

    logger.info("Starting analysis scheduler...")
    scheduler_instance = AnalysisScheduler()
    await scheduler_instance.start()
    logger.info("Scheduler startup complete")


async def shutdown_scheduler():
    """
    Shutdown scheduler on FastAPI application shutdown.

    CALLED BY:
    - FastAPI lifespan event
    - On application stop (Ctrl+C, SIGTERM)

    CLEANUP:
    - Waits for running jobs
    - Closes scheduler
    - Releases resources
    """
    global scheduler_instance

    if scheduler_instance:
        logger.info("Shutting down scheduler...")
        await scheduler_instance.shutdown()
        logger.info("Scheduler shutdown complete")


# ============================================================================
# STANDALONE EXECUTION (FOR TESTING)
# ============================================================================

async def main():
    """
    Run scheduler as standalone application (not with FastAPI).

    USAGE:
        python backend/scheduler.py

    BEHAVIOR:
    - Starts scheduler
    - Runs forever until Ctrl+C
    - Useful for testing scheduler without API server

    DIFFERENCE FROM FASTAPI INTEGRATION:
    - No API endpoints
    - Just scheduled jobs
    - Blocking (keeps process alive)
    """
    logger.info("Starting standalone scheduler...")

    scheduler = AnalysisScheduler()
    await scheduler.start()

    logger.info("Scheduler is running. Press Ctrl+C to exit.")

    try:
        # Keep scheduler running
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("\nShutdown signal received")
        await scheduler.shutdown()
        logger.info("Scheduler stopped")


if __name__ == "__main__":
    """
    Entry point for standalone scheduler execution.

    Creates event loop and runs scheduler until interrupted.
    """
    asyncio.run(main())
