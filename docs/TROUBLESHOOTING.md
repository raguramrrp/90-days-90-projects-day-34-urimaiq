# URIMAIQ — Troubleshooting Guide

1. **Port 8000 or 5173 already in use:** Stop existing `uvicorn` or `vite` processes or change ports in `run.bat` and `frontend/vite.config.ts`.
2. **Database migration issues after editing `.env`:** Ensure the `data/processed/` directory exists (or PostgreSQL is reachable) and re-run `alembic upgrade head` inside `backend/`.
3. **Python package build errors on Python 3.14:** Use Python 3.12 (`py -3.12 -m venv .venv`), which `setup.bat` automatically prefers when installed.
4. **Email validation error for `.local` domains:** Do not use `.local` TLDs for user/admin emails; use a valid domain such as `admin@urimaiq.org`.
