@echo off
REM ============================================================
REM  NUTRIVA - Backend launcher (Windows)
REM  Double-click this file. It sets up everything the first
REM  time and just starts the server every time after.
REM ============================================================
cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
    echo [NUTRIVA] First run: creating virtual environment...
    python -m venv .venv
    echo [NUTRIVA] Installing backend packages, please wait...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
)

REM Always sync packages so new requirements (e.g. the OCR reader) get
REM installed on existing setups too. Fast when nothing has changed.
echo [NUTRIVA] Checking backend packages...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt

if not exist ".env" copy ".env.example" ".env" >nul

echo.
echo [NUTRIVA] Backend starting on http://127.0.0.1:8000
echo [NUTRIVA] Keep this window open. Close it to stop the server.
echo.
".venv\Scripts\python.exe" -m uvicorn app.main:app --reload
pause
