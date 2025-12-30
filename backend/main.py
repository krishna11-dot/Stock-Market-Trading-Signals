"""
Backend Service Main Entry Point

This module simply imports the FastAPI app from api.py and runs it.
All initialization (database, scheduler) is handled by the lifespan in api.py.
"""

# Import the fully configured FastAPI app
from api import app

# The app is now ready to use - it includes:
# - All API endpoints
# - Database initialization (via lifespan)
# - Scheduler initialization (via lifespan)
# - CORS middleware


if __name__ == "__main__":
    """
    Development server entry point.

    USAGE:
        python backend/main.py

    PRODUCTION:
        gunicorn backend.main:app \\
            --workers 4 \\
            --worker-class uvicorn.workers.UvicornWorker \\
            --bind 0.0.0.0:8000
    """
    import uvicorn

    print("Starting Stock Trading Signal Backend...")
    print("Press Ctrl+C to stop\n")

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
        access_log=True
    )
