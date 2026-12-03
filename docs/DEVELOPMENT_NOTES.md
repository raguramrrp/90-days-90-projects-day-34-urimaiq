# URIMAIQ — Development Notes & Design Decisions

## Key Design Choices
1. **Truthfulness & Source Separation:** All seeded schemes come from verified Tamil Nadu and Central Government portals. Imported JSON/CSV/PDF records are strictly isolated as `pending_review` (`is_published=False`) so unverified data can never appear in citizen discovery or overwrite verified schemes.
2. **Offline-Resilient Semantic Search:** `SchemeSearchEngine` uses `SentenceTransformers` when locally cached or `ALLOW_MODEL_DOWNLOAD=true`, and automatically falls back to a deterministic bilingual word n-gram `TfidfVectorizer + TruncatedSVD + FAISS IndexFlatIP` pipeline with Tamil-English concept bridges so local runs and automated tests require zero internet access.
3. **Privacy-by-Design:** No Aadhaar numbers or bank details are requested. Assessment saving and profile personalization are gated behind explicit user consent booleans.
4. **Compatibility:** SQLAlchemy 2.x + Alembic configured with `render_as_batch=True` for SQLite while supporting PostgreSQL via `DATABASE_URL`.
