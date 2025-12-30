@echo off
REM Backend Startup Script for Windows
REM Run this file by double-clicking or from PowerShell: .\start_backend.bat

echo ============================================================
echo Starting Stock Trading Signal Backend
echo ============================================================
echo.

cd /d "%~dp0backend"
python main.py

pause
