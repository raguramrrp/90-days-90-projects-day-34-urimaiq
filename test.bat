@echo off
setlocal
echo ============================================================
echo   URIMAIQ - Automated Quality and Test Suite
echo ============================================================

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Run setup.bat first.
    exit /b 1
)

echo [1/4] Running backend linter (ruff)...
pushd backend
..\.venv\Scripts\python.exe -m ruff check app
if %errorlevel% neq 0 (
    popd
    echo [FAIL] Backend lint errors detected.
    exit /b 1
)

echo [2/4] Running backend pytest unit and integration tests...
..\.venv\Scripts\python.exe -m pytest -v
if %errorlevel% neq 0 (
    popd
    echo [FAIL] Backend tests failed.
    exit /b 1
)
popd

echo [3/4] Running frontend TypeScript and Vite build check...
pushd frontend
call npm run build
if %errorlevel% neq 0 (
    popd
    echo [FAIL] Frontend build failed.
    exit /b 1
)

echo [4/4] Running frontend Vitest component and integration tests...
call npm test
if %errorlevel% neq 0 (
    popd
    echo [FAIL] Frontend tests failed.
    exit /b 1
)
popd

echo.
echo [PASS] All URIMAIQ automated checks and tests passed!
endlocal
