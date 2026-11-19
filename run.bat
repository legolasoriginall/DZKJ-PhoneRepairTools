@echo off
REM ===== DZKJ PhoneRepairTools - Windows 1-click launcher =====
setlocal
cd /d "%~dp0"
echo [DZKJ] Preparing virtual environment...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 (
        echo [DZKJ] Python 3.9+ is required. Install it from python.org and retry.
        pause
        exit /b 1
    )
)
call ".venv\Scripts\activate.bat"
echo [DZKJ] Installing requirements...
python -m pip install --upgrade pip >nul 2>&1
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo [DZKJ] pip install failed.
    pause
    exit /b 1
)
echo [DZKJ] Starting server on http://127.0.0.1:5000 ...
python run.py
pause
endlocal
