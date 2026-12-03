# URIMAIQ Data Directory

## Structure
- `imports/`: Sample or administrator-uploaded CSV/JSON/PDF source files awaiting review.
- `processed/`: Local SQLite database (`urimaiq.db`) initialized by `alembic upgrade head` and `seed_initial_metadata`.
- `uploads/`: Personal application attachments uploaded by signed-in users (isolated per `user_<id>` folder, deletable on demand).
- `exports/`: Generated comparison PDFs or data exports.

## Seeded Verified Schemes
22 authentic Tamil Nadu State and Central Government schemes across all 12 welfare categories, with descriptive, neutral titles and source URLs pointing to official government portals (`tn.gov.in`, `myscheme.gov.in`, `india.gov.in`, `kmut.tn.gov.in`, `pudhumaipenn.tn.gov.in`, `cmchistn.com`, `tnrd.tn.gov.in`, `pmkisan.gov.in`, `pmfby.gov.in`, `pmaymis.gov.in`, `naanmudhalvan.tn.gov.in`, `msme.tn.gov.in`, `tiic.org`, `tnega.tn.gov.in`, `nsiindia.gov.in`). Zero fabricated citizen applications, assessments, or analytics metrics are seeded.
