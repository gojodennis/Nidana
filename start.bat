@echo off
setlocal

echo Nidana — DNA Pathogenicity Analyzer
echo ===========================
echo.

if not exist ".env" (
    echo [WARN] .env file not found. Copying from .env.example...
    copy .env.example .env
    echo [INFO] Please edit the .env file to configure your API keys, then run this script again.
    pause
    exit /b 1
)

if not exist "venv\Scripts\activate.bat" (
    echo [WARN] Virtual environment not found. Creating venv...
    python -m venv venv
    echo [INFO] Installing dependencies...
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

echo [1/2] Starting API server (FastAPI)...
start "API Server" cmd /k "cd /d %~dp0 && call venv\Scripts\activate.bat && set PYTHONPATH=%~dp0 && python -m uvicorn api.main:app --reload --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak > nul

echo [2/2] Starting web server (Next.js)...
start "Web Server" cmd /k "cd /d %~dp0web && npm run dev"

echo.
echo Services running:
echo   API  : http://localhost:8000
echo   Docs : http://localhost:8000/docs
echo   Web  : http://localhost:3000
echo.
echo Press any key to close this window...
pause > nul
