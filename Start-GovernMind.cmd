@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" goto missing
if not exist "web\out\index.html" goto missing
"%PY%" -c "import socket,sys; sys.exit(0 if socket.create_connection(('127.0.0.1',8000),timeout=1) else 1)" 2>nul
if not errorlevel 1 (
    echo Port 8000 is already in use. If GovernMind is running, open http://127.0.0.1:8000/
    pause
    exit /b 1
)
"%PY%" -c "import os,sys; from app import engine; sys.exit(0 if os.getenv('BAND_API_KEY') and os.getenv('BAND_AGENT_ID') else 1)"
if not errorlevel 1 start "GovernMind Band" "%PY%" -m app.band_agent
echo Open http://127.0.0.1:8000/ when the server starts. Close both windows to stop.
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
if errorlevel 1 pause
exit /b
:missing
echo Install the Python dependencies and build the website as described in README.md first.
pause
exit /b 1
