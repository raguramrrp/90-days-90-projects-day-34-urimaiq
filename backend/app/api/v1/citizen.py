from datetime import date, datetime, timezone
from pathlib import Path
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import PROJECT_ROOT, settings
from app.database.session import get_db
from app.document_processing.processor import extract_text_from_upload
from app.models.auth import User
from app.models.citizen import (
    Application,
    ApplicationDocument,
    DocumentChecklist,
    EligibilityAssessment,
    Notification,
    Recommendation,
    SavedScheme,
    SavedSearch,
    ViewedScheme,
)
from app.models.schemes import Scheme, SchemeDocument
from app.recommendations.engine import generate_recommendations_for_user
from app.schemas.citizen import (
    ApplicationCreateIn,
    ApplicationUpdateIn,
    DocumentChecklistUpdateIn,
    RecommendationFeedbackIn,
    SavedSearchIn,
)
from app.security.auth import get_current_user, get_current_user_optional
from app.services.serializers import serialize_scheme_summary

router = APIRouter(prefix="/citizen", tags=["Citizen Workspace & Tracker"])

UPLOAD_DIR = PROJECT_ROOT / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.get("/recommendations")
def get_recommendations(
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    if not user:
        return {
            "personalized": False,
            "message": "Sign in and enable profile preferences to see tailored recommendations.",
            "items": [],
        }

    recs = generate_recommendations_for_user(db, user, limit=6)
    db.commit()
    return {
        "personalized": True,
        "items": [
            {
                "scheme": serialize_scheme_summary(r["scheme"]),
                "relevance_score": r["relevance_score"],
                "explanation_en": r["explanation_en"],
                "explanation_ta": r["explanation_ta"],
                "matched_factors": r["matched_factors"],
            }
            for r in recs
        ],
    }


@router.post("/recommendations/feedback")
def submit_recommendation_feedback(
    payload: RecommendationFeedbackIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(Recommendation)
        .filter(Recommendation.user_id == user.id, Recommendation.scheme_id == payload.scheme_id)
        .first()
    )
    if not rec:
        rec = Recommendation(
            user_id=user.id,
            scheme_id=payload.scheme_id,
            relevance_score=0.0,
            explanation_en="Dismissed by user",
            explanation_ta="",
            is_dismissed=payload.dismissed,
            feedback_reason=payload.reason,
        )
        db.add(rec)
    else:
        rec.is_dismissed = payload.dismissed
        rec.feedback_reason = payload.reason
    db.commit()
    return {"message": "Recommendation preference updated."}


@router.get("/dashboard")
def get_my_benefits_dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved_rows = (
        db.query(SavedScheme)
        .filter(SavedScheme.user_id == user.id)
        .order_by(SavedScheme.created_at.desc())
        .all()
    )
    saved_ids = [s.scheme_id for s in saved_rows]
    saved_schemes = (
        db.query(Scheme)
        .filter(Scheme.id.in_(saved_ids), Scheme.is_deleted.is_(False))
        .options(joinedload(Scheme.department), joinedload(Scheme.category), joinedload(Scheme.translations), joinedload(Scheme.documents))
        .all()
        if saved_ids
        else []
    )
    scheme_map = {s.id: s for s in saved_schemes}

    assessments = (
        db.query(EligibilityAssessment)
        .filter(EligibilityAssessment.user_id == user.id)
        .order_by(EligibilityAssessment.created_at.desc())
        .limit(10)
        .all()
    )

    viewed_rows = (
        db.query(ViewedScheme)
        .filter(ViewedScheme.user_id == user.id)
        .order_by(ViewedScheme.last_viewed_at.desc())
        .limit(8)
        .all()
    )
    viewed_ids = [v.scheme_id for v in viewed_rows]
    viewed_schemes = (
        db.query(Scheme)
        .filter(Scheme.id.in_(viewed_ids), Scheme.is_deleted.is_(False))
        .options(joinedload(Scheme.department), joinedload(Scheme.category), joinedload(Scheme.translations))
        .all()
        if viewed_ids
        else []
    )
    v_map = {s.id: s for s in viewed_schemes}

    apps = (
        db.query(Application)
        .filter(Application.user_id == user.id)
        .options(joinedload(Application.attachments))
        .order_by(Application.updated_at.desc())
        .all()
    )

    # Pending document checklists across saved schemes
    checklist_rows = (
        db.query(DocumentChecklist)
        .filter(DocumentChecklist.user_id == user.id)
        .all()
    )
    cl_map = {(c.scheme_id, c.scheme_document_id): c.status for c in checklist_rows}
    pending_docs = []
    for s in saved_schemes:
        for d in s.documents:
            st = cl_map.get((s.id, d.id), "need_to_obtain")
            if st in ("need_to_obtain", "not_available"):
                pending_docs.append(
                    {
                        "scheme_id": s.id,
                        "scheme_title": s.short_title,
                        "scheme_document_id": d.id,
                        "document_name_en": d.document_name_en,
                        "document_name_ta": d.document_name_ta,
                        "status": st,
                    }
                )

    # Verified deadlines only (never fabricated)
    deadlines = [
        {
            "scheme_id": s.id,
            "scheme_title": s.short_title,
            "application_end_date": s.application_end_date.isoformat(),
            "official_information_url": s.official_information_url,
        }
        for s in saved_schemes
        if s.application_end_date is not None
    ]

    recs = generate_recommendations_for_user(db, user, limit=4)
    db.commit()

    return {
        "saved_schemes": [
            {
                "saved_at": sv.created_at,
                "notes": sv.notes,
                "scheme": serialize_scheme_summary(scheme_map[sv.scheme_id]),
            }
            for sv in saved_rows
            if sv.scheme_id in scheme_map
        ],
        "assessments": [
            {"id": a.id, "created_at": a.created_at, "summary": a.summary} for a in assessments
        ],
        "recommendations": [
            {
                "scheme": serialize_scheme_summary(r["scheme"]),
                "relevance_score": r["relevance_score"],
                "explanation_en": r["explanation_en"],
                "explanation_ta": r["explanation_ta"],
            }
            for r in recs
        ],
        "viewed_schemes": [
            {
                "last_viewed_at": vw.last_viewed_at,
                "scheme": serialize_scheme_summary(v_map[vw.scheme_id]),
            }
            for vw in viewed_rows
            if vw.scheme_id in v_map
        ],
        "applications_count": len(apps),
        "pending_documents": pending_docs,
        "verified_deadlines": deadlines,
    }


@router.get("/saved-schemes")
def list_saved_schemes(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(SavedScheme).filter(SavedScheme.user_id == user.id).all()
    ids = [r.scheme_id for r in rows]
    schemes = (
        db.query(Scheme)
        .filter(Scheme.id.in_(ids), Scheme.is_deleted.is_(False))
        .options(joinedload(Scheme.department), joinedload(Scheme.category), joinedload(Scheme.translations))
        .all()
        if ids
        else []
    )
    return [serialize_scheme_summary(s) for s in schemes]


@router.post("/saved-schemes/{scheme_id}", status_code=status.HTTP_201_CREATED)
def save_scheme(
    scheme_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scheme = (
        db.query(Scheme)
        .filter(
            Scheme.id == scheme_id,
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verified scheme not found.")

    existing = (
        db.query(SavedScheme)
        .filter(SavedScheme.user_id == user.id, SavedScheme.scheme_id == scheme_id)
        .first()
    )
    if not existing:
        db.add(SavedScheme(user_id=user.id, scheme_id=scheme_id))
        db.commit()
    return {"message": "Scheme saved.", "scheme_id": scheme_id}


@router.delete("/saved-schemes/{scheme_id}")
def remove_saved_scheme(
    scheme_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(SavedScheme).filter(
        SavedScheme.user_id == user.id, SavedScheme.scheme_id == scheme_id
    ).delete()
    db.commit()
    return {"message": "Removed from saved schemes."}


@router.get("/saved-searches")
def list_saved_searches(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(SavedSearch)
        .filter(SavedSearch.user_id == user.id)
        .order_by(SavedSearch.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "label": r.label,
            "query_text": r.query_text,
            "filters": r.filters,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/saved-searches", status_code=status.HTTP_201_CREATED)
def create_saved_search(
    payload: SavedSearchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = SavedSearch(
        user_id=user.id,
        label=payload.label.strip(),
        query_text=payload.query_text.strip(),
        filters=payload.filters,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "label": row.label, "query_text": row.query_text, "filters": row.filters}


@router.delete("/saved-searches/{search_id}")
def delete_saved_search(
    search_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(SavedSearch).filter(SavedSearch.id == search_id, SavedSearch.user_id == user.id).delete()
    db.commit()
    return {"message": "Saved search removed."}


@router.get("/applications")
def list_applications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apps = (
        db.query(Application)
        .filter(Application.user_id == user.id)
        .options(joinedload(Application.attachments))
        .order_by(Application.updated_at.desc())
        .all()
    )
    scheme_ids = [a.scheme_id for a in apps]
    schemes = (
        db.query(Scheme).filter(Scheme.id.in_(scheme_ids)).all() if scheme_ids else []
    )
    s_map = {s.id: s for s in schemes}
    return [
        {
            "id": a.id,
            "scheme_id": a.scheme_id,
            "scheme_title": s_map[a.scheme_id].short_title if a.scheme_id in s_map else "Scheme",
            "scheme_slug": s_map[a.scheme_id].slug if a.scheme_id in s_map else "",
            "official_application_url": s_map[a.scheme_id].official_application_url if a.scheme_id in s_map else None,
            "application_reference": a.application_reference,
            "submission_date": a.submission_date,
            "department_name": a.department_name,
            "status": a.status,
            "is_manual_status": a.is_manual_status,
            "status_source_note": "Manually updated by citizen — URIMAIQ does not poll live government portals.",
            "documents_submitted": a.documents_submitted or [],
            "notes": a.notes,
            "next_action": a.next_action,
            "user_updated_date": a.user_updated_date,
            "attachments": [
                {
                    "id": doc.id,
                    "file_name": doc.file_name,
                    "mime_type": doc.mime_type,
                    "file_size_bytes": doc.file_size_bytes,
                    "extracted_text_preview": doc.extracted_text_preview,
                    "created_at": doc.created_at,
                }
                for doc in a.attachments
                if not doc.is_deleted
            ],
        }
        for a in apps
    ]


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scheme = (
        db.query(Scheme)
        .filter(Scheme.id == payload.scheme_id, Scheme.is_deleted.is_(False))
        .options(joinedload(Scheme.department))
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    app_rec = Application(
        user_id=user.id,
        scheme_id=scheme.id,
        application_reference=payload.application_reference,
        submission_date=payload.submission_date,
        department_name=scheme.department.name_en if scheme.department else "Government Department",
        status=payload.status,
        documents_submitted=payload.documents_submitted,
        notes=payload.notes,
        next_action=payload.next_action,
        user_updated_date=date.today(),
        is_manual_status=True,
    )
    db.add(app_rec)
    db.commit()
    db.refresh(app_rec)
    return {"id": app_rec.id, "status": app_rec.status, "is_manual_status": True}


@router.patch("/applications/{app_id}")
def update_application(
    app_id: int,
    payload: ApplicationUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = (
        db.query(Application)
        .filter(Application.id == app_id, Application.user_id == user.id)
        .first()
    )
    if not app_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application record not found.")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(app_rec, k, v)
    app_rec.user_updated_date = date.today()
    app_rec.is_manual_status = True
    db.commit()
    return {"message": "Application updated.", "id": app_rec.id, "status": app_rec.status}


@router.delete("/applications/{app_id}")
def delete_application(
    app_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = (
        db.query(Application)
        .filter(Application.id == app_id, Application.user_id == user.id)
        .options(joinedload(Application.attachments))
        .first()
    )
    if not app_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application record not found.")
    for att in app_rec.attachments:
        p = Path(att.stored_path)
        if p.exists():
            p.unlink(missing_ok=True)
    db.delete(app_rec)
    db.commit()
    return {"message": "Application record deleted."}


@router.post("/applications/{app_id}/documents", status_code=status.HTTP_201_CREATED)
async def upload_application_document(
    app_id: int,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = (
        db.query(Application)
        .filter(Application.id == app_id, Application.user_id == user.id)
        .first()
    )
    if not app_rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application record not found.")

    content = await file.read()
    max_bytes = settings.UPLOAD_MAX_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.UPLOAD_MAX_SIZE_MB} MB limit.",
        )

    safe_name = Path(file.filename or "document.pdf").name
    try:
        preview, method = extract_text_from_upload(safe_name, content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    user_dir = UPLOAD_DIR / f"user_{user.id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_file = user_dir / f"{uuid.uuid4().hex}_{safe_name}"
    stored_file.write_bytes(content)

    doc_rec = ApplicationDocument(
        application_id=app_rec.id,
        user_id=user.id,
        file_name=safe_name,
        stored_path=str(stored_file),
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(content),
        extracted_text_preview=preview,
    )
    db.add(doc_rec)
    db.commit()
    db.refresh(doc_rec)
    return {
        "id": doc_rec.id,
        "file_name": doc_rec.file_name,
        "extraction_method": method,
        "extracted_text_preview": doc_rec.extracted_text_preview,
        "disclaimer": "Text extraction is for personal organisation only and does not verify document authenticity.",
    }


@router.delete("/applications/{app_id}/documents/{doc_id}")
def delete_application_document(
    app_id: int,
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(ApplicationDocument)
        .filter(
            ApplicationDocument.id == doc_id,
            ApplicationDocument.application_id == app_id,
            ApplicationDocument.user_id == user.id,
        )
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    Path(doc.stored_path).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
    return {"message": "Uploaded document permanently deleted."}


@router.get("/checklists/{scheme_id}")
def get_scheme_document_checklist(
    scheme_id: int,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    docs = (
        db.query(SchemeDocument)
        .filter(SchemeDocument.scheme_id == scheme_id)
        .order_by(SchemeDocument.is_required.desc(), SchemeDocument.id.asc())
        .all()
    )
    user_statuses = {}
    if user:
        rows = (
            db.query(DocumentChecklist)
            .filter(DocumentChecklist.user_id == user.id, DocumentChecklist.scheme_id == scheme_id)
            .all()
        )
        user_statuses = {r.scheme_document_id: (r.status, r.notes) for r in rows}

    return [
        {
            "scheme_document_id": d.id,
            "document_name_en": d.document_name_en,
            "document_name_ta": d.document_name_ta,
            "why_needed_en": d.why_needed_en,
            "why_needed_ta": d.why_needed_ta,
            "is_required": d.is_required,
            "accepted_formats": d.accepted_formats,
            "instructions_en": d.instructions_en,
            "instructions_ta": d.instructions_ta,
            "status": user_statuses.get(d.id, ("need_to_obtain", ""))[0],
            "notes": user_statuses.get(d.id, ("need_to_obtain", ""))[1],
        }
        for d in docs
    ]


@router.put("/checklists")
def update_document_checklist_item(
    payload: DocumentChecklistUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(SchemeDocument)
        .filter(
            SchemeDocument.id == payload.scheme_document_id,
            SchemeDocument.scheme_id == payload.scheme_id,
        )
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme document not found.")

    row = (
        db.query(DocumentChecklist)
        .filter(
            DocumentChecklist.user_id == user.id,
            DocumentChecklist.scheme_id == payload.scheme_id,
            DocumentChecklist.scheme_document_id == payload.scheme_document_id,
        )
        .first()
    )
    if row:
        row.status = payload.status
        row.notes = payload.notes
    else:
        row = DocumentChecklist(
            user_id=user.id,
            scheme_id=payload.scheme_id,
            scheme_document_id=payload.scheme_document_id,
            status=payload.status,
            notes=payload.notes,
        )
        db.add(row)
    db.commit()
    return {"message": "Checklist status updated.", "status": row.status}


@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    unread_count = sum(1 for r in rows if not r.is_read)
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "notification_type": n.notification_type,
                "title_en": n.title_en,
                "title_ta": n.title_ta,
                "message_en": n.message_en,
                "message_ta": n.message_ta,
                "scheme_id": n.scheme_id,
                "is_read": n.is_read,
                "created_at": n.created_at,
            }
            for n in rows
        ],
    }


@router.patch("/notifications/{notif_id}/read")
def mark_notification_read(
    notif_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notif_id, Notification.user_id == user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    n.is_read = True
    n.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Marked as read."}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    db.query(Notification).filter(
        Notification.user_id == user.id, Notification.is_read.is_(False)
    ).update({"is_read": True, "read_at": now})
    db.commit()
    return {"message": "All notifications marked as read."}
