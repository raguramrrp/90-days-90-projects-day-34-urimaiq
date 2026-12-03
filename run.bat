@echo off
setlocal
echo ============================================================
echo   URIMAIQ - Starting Backend and Frontend Servers
echo ============================================================

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Run setup.bat first.
    exit /b 1
)
if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies missing. Run setup.bat first.
    exit /b 1
)
if not exist ".env" (
    if exist ".env.example" copy .env.example .env >nul
)

echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000 (OpenAPI: /docs)...
start "URIMAIQ Backend" cmd /k "cd /d "%~dp0backend" && "%~dp0.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo [2/2] Starting React Vite Frontend on http://localhost:5173 ...
start "URIMAIQ Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo.
echo URIMAIQ is launching in two terminal windows:
echo   Frontend UI : http://localhost:5173
echo   Backend API : http://127.0.0.1:8000/docs
echo.
echo Bootstrap administrator email/password are configured in .env (ADMIN_EMAIL / ADMIN_PASSWORD).
endlocal
