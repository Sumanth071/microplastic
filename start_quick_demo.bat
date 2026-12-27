@echo off
setlocal
title MicroPlastic AI - Quick Demo Launcher
color 0B

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

echo ============================================================================
echo   MicroPlastic AI Framework - QUICK DEMO LAUNCHER
echo ============================================================================
echo.

REM 1. Verify Python virtual environment
if not exist "%ROOT%\.venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at:
    echo         %ROOT%\.venv\Scripts\python.exe
    echo         Please run setup before launching.
    pause
    exit /b 1
)

REM 2. Verify Frontend node_modules
if not exist "%ROOT%\frontend\node_modules" (
    echo [INFO] Frontend dependencies not found. Running npm install...
    pushd "%ROOT%\frontend"
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        popd
        pause
        exit /b 1
    )
    popd
)

REM 3. Ensure database migrations are up to date
echo [1/4] Checking database migrations...
pushd "%ROOT%\backend"
"%ROOT%\.venv\Scripts\python.exe" -m alembic upgrade head
if errorlevel 1 (
    echo [WARNING] Alembic migration returned a warning/error. Continuing startup...
)
popd

REM 4. Launch Backend API (FastAPI on port 8008)
echo [2/4] Starting Backend API server on http://localhost:8008 ...
start "MicroPlastic Backend (FastAPI :8008)" /D "%ROOT%\backend" cmd /k ""%ROOT%\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8008 --reload"

REM 5. Launch Frontend UI (Vite on port 5178)
echo [3/4] Starting Frontend UI server on http://localhost:5178 ...
start "MicroPlastic Frontend (Vite :5178)" /D "%ROOT%\frontend" cmd /k npm run dev

REM 6. Wait for servers to initialize, then open browser
echo [4/4] Waiting for servers to initialize...
timeout /t 5 /nobreak >nul

echo Opening http://localhost:5178 in your default browser...
start "" "http://localhost:5178"

echo.
echo ============================================================================
echo   APPLICATION STARTED SUCCESSFULLY!
echo ============================================================================
echo   Frontend Web App : http://localhost:5178
echo   Backend Swagger  : http://localhost:8008/docs
echo.
echo   Quick Demo Login Accounts:
echo     Super Admin    : admin@microplastic.lab      / AdminLab@2026!
echo     Lab Admin      : labadmin@microplastic.lab   / LabAdmin@2026!
echo     Researcher     : researcher@microplastic.lab / Research@2026!
echo     Lab Technician : technician@microplastic.lab / TechLab@2026!
echo     Viewer         : viewer@microplastic.lab     / Viewer@2026!
echo.
echo   How to run Quick Demo:
echo     1. Sign in (credentials are pre-filled on the login page).
echo     2. Ensure "QUICK DEMO" is selected in the top header bar.
echo     3. Open "Combined Analysis" (or Detection / Segmentation).
echo     4. Pick any of the 12 sample images and click "RUN DEMO ANALYSIS".
echo     5. Click "PDF Report" or "CSV" to download results.
echo.
echo   Keep the two server windows open while using the app.
echo   To stop both servers later, run: stop_app.bat
echo ============================================================================
pause
