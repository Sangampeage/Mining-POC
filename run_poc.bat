@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   MineSoilIQ POC Launcher
echo ============================================
echo.

echo [1/3] Installing Python dependencies...
pip install -r requirements.txt -q
if errorlevel 1 (
    echo ERROR: Failed to install Python dependencies.
    pause
    exit /b 1
)

echo [2/3] Starting FastAPI backend on http://localhost:8000 ...
start "MineSoilIQ Backend" cmd /k "cd /d %~dp0 && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"

cd frontend
if not exist node_modules (
    echo Installing frontend dependencies...
    call npm install
    if errorlevel 1 (
        echo ERROR: Failed to install frontend dependencies.
        pause
        exit /b 1
    )
)

echo [3/3] Starting Vite frontend on http://localhost:5173 ...
start "MineSoilIQ Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

cd ..
echo.
echo ============================================
echo   Both servers are starting in new windows.
echo   Open http://localhost:5173 in your browser.
echo   API docs: http://localhost:8000/docs
echo ============================================
echo.
pause
