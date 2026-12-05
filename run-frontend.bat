@echo off
REM ============================================================
REM  NUTRIVA - Frontend launcher (Windows)
REM  Double-click this file. Installs packages the first time,
REM  then starts the dev server every time after.
REM ============================================================
cd /d "%~dp0frontend"

if not exist "node_modules" (
    echo [NUTRIVA] First run: installing frontend packages, please wait...
    call npm install
)

if not exist ".env" copy ".env.example" ".env" >nul

echo.
echo [NUTRIVA] Frontend starting on http://localhost:5173
echo [NUTRIVA] Keep this window open. Then open that link in Chrome.
echo.
call npm run dev
pause
