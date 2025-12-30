"""
Backend Startup Script

Run this from the project root directory:
    python start_backend.py
"""

import sys
import os

# Add backend directory to Python path
backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
sys.path.insert(0, backend_dir)

# Change to backend directory
os.chdir(backend_dir)

# Import and run main
from main import app
import uvicorn

if __name__ == "__main__":
    print("Starting Stock Trading Signal Backend...")
    print("API will be available at: http://localhost:8001")
    print("API Documentation: http://localhost:8001/api/docs")
    print("\nPress Ctrl+C to stop\n")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
