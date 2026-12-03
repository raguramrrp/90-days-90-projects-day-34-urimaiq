@echo off
setlocal enabledelayedexpansion
echo ============================================================
echo   URIMAIQ - Government Benefits Discovery Platform Setup
echo ============================================================

set PYTHON_CMD=python
where py >nul 2>&1
if %errorlevel% equ 0 (
    py -3.12 --version >nul 2>&1
    if %errorlevel% equ 0 set PYTHON_CMD=py -3.12
)

%PYTHON_CMD% --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.11+ is not installed or not on PATH.
    exit /b 1
)

where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js 20+ is not installed or not on PATH.
    exit /b 1
)

%PYTHON_CMD% --version
node --version

if not exist ".venv" (
    echo [1/5] Creating Python virtual environment .venv...
    %PYTHON_CMD% -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create .venv.
        exit /b 1
    )
) else (
    echo [1/5] Reusing existing .venv.
)

echo [2/5] Installing backend Python dependencies...
.\.venv\Scripts\python.exe -m pip install --upgrade pip >nul
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Backend dependency installation failed.
    exit /b 1
)

echo [3/5] Installing frontend Node dependencies...
pushd frontend
call npm install
if %errorlevel% neq 0 (
    popd
    echo [ERROR] Frontend npm install failed.
    exit /b 1
)
popd

if not exist ".env" (
    if exist ".env.example" (
        echo [4/5] Creating .env from .env.example...
        copy .env.example .env >nul
    )
) else (
    echo [4/5] Existing .env preserved.
)

if not exist "data\uploads" mkdir data\uploads
if not exist "data\exports" mkdir data\exports
if not exist "data\processed" mkdir data\processed
if not exist "data\imports" mkdir data\imports

echo [5/5] Applying Alembic database migrations and seeding verified scheme metadata...
pushd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
if %errorlevel% neq 0 (
    popd
    echo [ERROR] Database migration failed. Check DATABASE_URL in .env.
    exit /b 1
)
..\.venv\Scripts\python.exe -c "from app.database.session import SessionLocal; from app.database.seed import seed_initial_metadata; db = SessionLocal(); seed_initial_metadata(db); db.close(); print('Database initialized with verified Tamil Nadu & Central schemes.')"
if %errorlevel% neq 0 (
    popd
    echo [ERROR] Initial seed failed.
    exit /b 1
)
popd

echo.
echo [SUCCESS] URIMAIQ setup complete! Run run.bat to start the platform.
endlocal
