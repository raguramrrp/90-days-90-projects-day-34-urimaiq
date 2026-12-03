# URIMAIQ — Quick Start Guide

## Option A: One-Click Windows Setup & Run
1. Double-click or run from Command Prompt / PowerShell:
   ```bat
   setup.bat
   run.bat
   ```
2. Open `http://localhost:5173` in your browser.

## Option B: Manual Terminal Setup (Windows)

### 1. Create & Activate Python Virtual Environment
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

### 2. Configure Environment & Initialize Database
```powershell
copy .env.example .env
cd backend
alembic upgrade head
python -c "from app.database.session import SessionLocal; from app.database.seed import seed_initial_metadata; db = SessionLocal(); seed_initial_metadata(db); db.close()"
```

### 3. Start Backend API
```powershell
cd backend
..\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 4. Start Frontend (New Terminal)
```powershell
cd frontend
npm install
npm run dev
```

## Switching to PostgreSQL
Update `DATABASE_URL` in `.env` (or launch `docker compose up --build`):
```env
DATABASE_URL=postgresql+psycopg://urimaiq:change_me_in_production@localhost:5432/urimaiq
```
Then run `alembic upgrade head` and seed metadata.
