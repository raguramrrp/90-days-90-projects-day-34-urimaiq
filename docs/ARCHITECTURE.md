# URIMAIQ — System Architecture

## Architecture Diagram
```mermaid
flowchart LR
  U[Citizen / Reviewer / Admin Browser] --> FE[React 18 + TypeScript + Tailwind]
  FE -->|REST JSON / JWT /api/v1| API[FastAPI Backend]
  API --> AUTH[RBAC & Privacy Layer]
  API --> SEARCH[FAISS + Bilingual TF-IDF/SVD / SentenceTransformers]
  API --> ELIG[Rule-Based Eligibility Engine]
  API --> DOCS[PyMuPDF / python-docx / ReportLab]
  API --> DB[(SQLite Dev / PostgreSQL Prod via SQLAlchemy + Alembic)]
```

## Core API Modules (`/api/v1`)
- `/auth/*`: Registration, login, logout, password reset, profile & consent management, JSON export, account deletion
- `/schemes/*`: Categories, departments, real DB home stats, verified updates, hybrid search, suggestions, scheme details, comparison + PDF export, benefit calculator, retrieval-based assistant
- `/eligibility/*`: Dynamic adaptive questions, rule evaluation, consented assessment history
- `/citizen/*`: Workspace dashboard, personalized recommendations + dismissal feedback, saved schemes, saved searches, manual application tracker + document upload/delete, document checklists, notifications
- `/support/*`: Searchable help articles/FAQs, support requests, citizen information error reports
- `/admin/*`: Protected scheme CRUD, JSON/CSV/PDF draft imports, source verification & versioning, Tamil translation approval, source/expiry checks, report resolution, role management, audit logs, aggregate Plotly analytics

## Relational Database Schema
36 SQLAlchemy tables managed via Alembic (`backend/migrations/`), separating verified public scheme entities (`schemes`, `scheme_sources`, `scheme_versions`, `scheme_eligibility_rules`, `scheme_translations`, `scheme_documents`, `scheme_benefits`, `scheme_updates`, `scheme_faqs`) from citizen workspace records (`users`, `user_profiles`, `eligibility_assessments`, `applications`, `application_documents`, `document_checklists`, `saved_schemes`, `notifications`, `audit_logs`).
