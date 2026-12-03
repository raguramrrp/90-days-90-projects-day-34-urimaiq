# URIMAIQ — Intelligent Government Benefits Discovery & Citizen Assistance Platform

**URIMAIQ** is a full-stack, bilingual (**English & Tamil**) civic technology platform initially tailored for **Tamil Nadu, India**, helping citizens discover verified State and Central government welfare schemes, understand rule-based eligibility, inspect required document checklists, compare benefits side-by-side, estimate published entitlements, and maintain a personal application tracker.

> **Informational Disclaimer:** URIMAIQ summarizes verified official scheme documentation from sources such as `tn.gov.in`, `myscheme.gov.in`, and `india.gov.in`. It does **not** issue official government eligibility determinations, approve applications, or retrieve live government portal statuses.

---

## 1. Problem Statement & Motivation
Citizens often struggle to navigate fragmented central and state welfare portals, dense eligibility circulars, and language barriers. URIMAIQ unifies verified scheme information into a single accessible, bilingual interface that explains *why* a scheme matches, *which* conditions are satisfied or missing, and *what* documents are required before visiting an official portal or e-Sevai centre.

## 2. Objectives & Intended Users
- **Citizens & Families in Tamil Nadu:** Discover housing, education, healthcare, women's welfare, agricultural, disability, senior-citizen, and entrepreneurship schemes in Tamil or English.
- **Students & First-Generation Entrepreneurs:** Check rule-based eligibility, estimate subsidies/stipends from verified formulas, and prepare document checklists.
- **Content Reviewers & Administrators:** Manage scheme drafts, verify official source URLs, approve Tamil translations, track version histories, resolve citizen error reports, and monitor real platform metrics.

## 3. Key Features
- **Top-Navigation Public-Service UI:** Clean, accessible React + Tailwind layout (Inter + Noto Sans Tamil) with zero dark-pattern clutter or sidebars.
- **Hybrid Bilingual Search:** Keyword + semantic vector search (`FAISS` + `SentenceTransformers` / local `TF-IDF + SVD` fallback) supporting English, Tamil, and natural-language queries with explicit match explanations.
- **Dynamic Eligibility Rule Engine:** Step-by-step adaptive questionnaire returning `Appears eligible`, `Appears ineligible`, `More information required`, or `Cannot assess` with rule citations.
- **Side-by-Side Scheme Comparison & PDF Export:** Compare up to 3 verified schemes neutrally and export a formatted ReportLab PDF report.
- **Benefit Estimator & Retrieval-Based Assistant:** Calculates benefits strictly from verified formula configs and answers citizen questions in Tamil or English with source URLs and verification dates.
- **My Benefits Workspace:** Saved schemes, manual application tracker with `PyMuPDF` / `python-docx` / optional OCR document attachment previews, interactive checklists, privacy consent controls, JSON data export, and account deletion.
- **Protected Governance Console:** Role-based administration (`admin`, `reviewer`), JSON/CSV/PDF draft imports (isolated as `pending_review`), version history, audit logs, and real database analytics visualized with Plotly.

## 4. Screenshots

### 1. Home Discovery Portal (Tamil Nadu & All India)
*Horizontal top-navigation portal featuring natural-language search, adaptive eligibility status summary, live database counts, welfare category tiles, verified schemes carousel, comparison shortcut, and verified updates.*
![URIMAIQ Home Discovery Portal](docs/screenshots/01-home-discovery-platform.png)

### 2. Bilingual Tamil & English Semantic Search
*Hybrid keyword and vector search supporting Tamil, English, and natural-language queries with explicit match reasons, department attribution, and source verification badges.*
![URIMAIQ Bilingual Tamil Search](docs/screenshots/02-tamil-bilingual-search.png)

### 3. Adaptive Eligibility Assessment & Rule Breakdown
*Multi-step dynamic questionnaire evaluating verified scheme rules and presenting transparent outcomes (`Appears eligible`, `More info required`, `Appears ineligible`) with satisfied, unmet, and missing conditions.*
![URIMAIQ Eligibility Results](docs/screenshots/03-eligibility-assessment-results.png)

### 4. Side-by-Side Scheme Comparison & PDF Export
*Neutral factual comparison matrix for up to three verified schemes highlighting differing criteria alongside one-click ReportLab PDF export.*
![URIMAIQ Scheme Comparison](docs/screenshots/04-scheme-comparison-matrix.png)

## 5. Architecture Overview
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, Plotly.js (`frontend/`).
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic migrations (`backend/`).
- **Database:** SQLite (`data/processed/urimaiq.db`) for zero-config Windows local runs; PostgreSQL-compatible via `DATABASE_URL` (`docker-compose.yml` included).
- **AI/Search & Processing:** `faiss-cpu`, `sentence-transformers`, `scikit-learn`, `pandas`, `numpy`, `pymupdf`, `python-docx`, `reportlab`.

## 6. Project Directory Structure
```text
90-days-90-projects-day-34-urimaiq/
├── backend/
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── migrations/
│   └── app/
│       ├── api/v1/          # auth, schemes, eligibility, citizen, support, admin
│       ├── core/            # config, structured logging
│       ├── database/        # base, session, verified seed catalog
│       ├── document_processing/ # PyMuPDF, python-docx, ReportLab PDF export
│       ├── eligibility/     # dynamic questions & rule evaluator
│       ├── models/          # 36 relational SQLAlchemy tables
│       ├── recommendations/ # TF-IDF + profile matching ranker
│       ├── schemas/         # Pydantic v2 request/response models
│       ├── search/          # FAISS + bilingual semantic search engine
│       ├── security/        # bcrypt, PyJWT, RBAC, rate limiter
│       ├── services/        # assistant, benefit calculator, audit, serializers
│       └── tests/           # Pytest unit & integration suites
├── frontend/
│   └── src/
│       ├── components/      # SchemeCard, SVG illustrations
│       ├── contexts/        # AppContext (auth, language, state, compare, alerts)
│       ├── layouts/         # MainLayout (top horizontal nav + responsive menu)
│       ├── pages/           # Home, Discover, Detail, Eligibility, Compare, MyBenefits, Updates, Support, Auth, Admin
│       ├── services/        # Typed API client
│       ├── translations/    # Full English & Tamil UI dictionary
│       └── tests/           # Vitest + React Testing Library suite
├── data/                    # Local SQLite DB, sample imports, uploads, docs
├── docs/                    # Architecture, user guide, testing, troubleshooting
├── screenshots/             # Captured UI screenshots
├── tests/                   # Playwright E2E + responsive verification script
├── .env.example
├── docker-compose.yml
├── setup.bat
├── run.bat
├── test.bat
├── QUICKSTART.md
└── DEMO_SCRIPT.md
```

## 7. Prerequisites
- Windows 10/11
- Python **3.12** (recommended; 3.11+ supported)
- Node.js **20+** and npm

## 8. Step-by-Step Windows Installation & Quick Start
1. Clone or open the project folder `90-days-90-projects-day-34-urimaiq`.
2. Run the one-click Windows setup script:
   ```bat
   setup.bat
   ```
   This creates `.venv`, installs Python and Node dependencies, preserves/creates `.env` from `.env.example`, runs `alembic upgrade head`, and seeds verified official scheme metadata.
3. Launch both backend and frontend servers:
   ```bat
   run.bat
   ```
   - Frontend UI: `http://localhost:5173`
   - Backend API Docs (Swagger): `http://127.0.0.1:8000/docs`

See `QUICKSTART.md` for manual terminal commands and PostgreSQL configuration.

## 9. Environment Variables (`.env.example`)
Copy `.env.example` to `.env` and adjust secrets before production use:
- `SECRET_KEY`: JWT signing key
- `DATABASE_URL`: SQLite path (`sqlite:///../data/processed/urimaiq.db`) or PostgreSQL DSN (`postgresql+psycopg://...`)
- `ADMIN_EMAIL` / `ADMIN_PASSWORD`: Bootstrap administrator credentials (`admin@urimaiq.org` / `ChangeMe!Urimaiq2026` in dev)
- `ALLOW_MODEL_DOWNLOAD`: `false` by default for deterministic offline startup (set `true` to fetch Hugging Face multilingual transformer weights)

## 10. Official Data Sources & Attribution
Seeded schemes are curated strictly from official government portals (`https://www.tn.gov.in/`, `https://www.myscheme.gov.in/`, `https://www.india.gov.in/`, `https://kmut.tn.gov.in/`, `https://pudhumaipenn.tn.gov.in/`, `https://www.cmchistn.com/`, `https://pmkisan.gov.in/`, `https://tnrd.tn.gov.in/`, `https://msme.tn.gov.in/`, `https://www.tiic.org/`, `https://www.naanmudhalvan.tn.gov.in/`, `https://tnega.tn.gov.in/`, `https://www.nsiindia.gov.in/`). Every scheme retains its source URL and verification date.

## 11. Testing & Quality Assurance
Run the full automated suite via:
```bat
test.bat
```
- **Backend (`ruff` + `pytest`):** `9 passed` (authentication, RBAC, semantic/Tamil search, eligibility outcomes, recommendations, benefit calculator, document extraction, PDF export, and 2 multi-step E2E integration workflows).
- **Frontend (`tsc -b && vite build` + `vitest`):** `5 passed` (bilingual toggle, discovery filters/empty states, eligibility evaluation, scheme comparison, route protection).
- **Playwright E2E (`tests/e2e_playwright.py`):** Verifies live UI flows across 6 viewports (`1920×1080` to `390×844`) with zero console/page errors.

## 12. Known Limitations
- **No Live Government Integration:** Application tracker statuses are manually updated by citizens; URIMAIQ does not query external government APIs.
- **Offline Semantic Fallback:** When `ALLOW_MODEL_DOWNLOAD=false` and transformer weights are not cached, semantic search uses deterministic local `TF-IDF + TruncatedSVD + FAISS` vectors instead of neural embeddings.
- **OCR Scope:** Image OCR uses `pytesseract` when Tesseract is installed on the host OS; otherwise uploaded images are stored with metadata for personal checklist organisation.

## 13. Security & Privacy
- Passwords hashed with `bcrypt`; stateless JWT auth (`PyJWT`); role-based authorization on all `/admin/*` endpoints.
- URIMAIQ never asks for Aadhaar numbers or bank account numbers to search schemes or assess eligibility.
- Citizens control profile/personalization/assessment consent flags, can export all personal data as JSON, and can permanently delete their account and uploaded documents.

## 14. Learning Outcomes & Technical Skills
- Full-stack architecture with FastAPI, SQLAlchemy 2.0, Alembic, React 18, TypeScript, and Tailwind CSS
- Bilingual information retrieval (`FAISS`, `scikit-learn`, `SentenceTransformers`) and rule-based explainable AI
- Document parsing (`PyMuPDF`, `python-docx`), ReportLab PDF generation, Plotly analytics, and multi-layer QA (`pytest`, `vitest`, `playwright`)

## 15. License
MIT License — see `LICENSE`.
