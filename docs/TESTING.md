# URIMAIQ — Testing & Quality Assurance

## Automated Test Suites
- **Backend (`backend/app/tests/test_urimaiq_api.py`):** 9 comprehensive unit and end-to-end integration tests covering authentication, privacy export/delete, RBAC enforcement, semantic English/Tamil search, eligibility outcomes (`appears_eligible`, `appears_ineligible`, `more_info_required`), benefit calculation, retrieval assistant, application tracking + file extraction/deletion, and two full multi-actor workflows.
- **Frontend (`frontend/src/tests/App.test.tsx`):** 5 Vitest + React Testing Library tests covering horizontal navigation, bilingual Tamil toggle, empty-state clear filters, eligibility evaluation, scheme comparison, and admin route protection.
- **Browser E2E (`tests/e2e_playwright.py`):** Headless Chromium Playwright script verifying live API + UI integration across 6 viewports (`1920×1080`, `1440×900`, `1366×768`, `1024×768`, `768×1024`, `390×844`) with zero console or page errors.

## Commands
```bat
test.bat
```
And for Playwright E2E:
```powershell
.\.venv\Scripts\python.exe tests\e2e_playwright.py
```
