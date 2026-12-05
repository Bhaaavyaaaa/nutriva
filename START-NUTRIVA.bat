@echo off
REM ============================================================
REM  NUTRIVA - Start EVERYTHING with one double-click (Windows)
REM  Opens the backend and the frontend each in their own window,
REM  then opens the app in your browser.
REM ============================================================
echo [NUTRIVA] Launching backend and frontend in separate windows...

start "NUTRIVA Backend"  cmd /k "%~dp0run-backend.bat"

REM Give the backend a head start before the browser opens.
timeout /t 8 /nobreak >nul

start "NUTRIVA Frontend" cmd /k "%~dp0run-frontend.bat"

REM Wait for the frontend to compile, then open the app.
timeout /t 12 /nobreak >nul
start "" "http://localhost:5173"

echo.
echo [NUTRIVA] Two windows opened (backend + frontend).
echo [NUTRIVA] The app should open in your browser shortly.
echo [NUTRIVA] To stop NUTRIVA, close both of those windows.
echo.
pause
