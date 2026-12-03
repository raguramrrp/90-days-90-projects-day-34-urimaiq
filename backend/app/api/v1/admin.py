from datetime import date, datetime, timezone
import io
import json
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.document_processing.processor import parse_scheme_pdf_text
from app.models.auth import Role, User, UserProfile, UserRole
from app.models.citizen import (
    Application,
    EligibilityAssessment,
    Notification,
    SavedScheme,
    SearchLog,
)
from app.models.schemes import (
    Department,
    Scheme,
    SchemeCategory,
    SchemeDocument,
    SchemeEligibilityRule,
    SchemeSource,
    SchemeTranslation,
    SchemeUpdate,
    SchemeVersion,
)
from app.models.support import AuditLog, InformationReport, SupportRequest
from app.schemas.citizen import ReportResolveIn
from app.schemas.schemes import (
    SchemeCreateIn,
    SchemeDocumentIn,
    SchemeRuleIn,
    SchemeTranslationIn,
    SchemeUpdateIn,
    SchemeVerifyIn,
)
from app.search.engine import search_engine
from app.security.auth import get_client_ip, get_user_roles_and_permissions, require_roles
from app.services.audit import record_audit_log
from app.services.serializers import serialize_scheme_summary

router = APIRouter(prefix="/admin", tags=["Administration & Governance"])


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "scheme"


def _notify_interested_citizens(db: Session, scheme: Scheme, summary_en: str) -> None:
    saved_user_ids = {
        r.user_id for r in db.query(SavedScheme).filter(SavedScheme.scheme_id == scheme.id).all()
    }
    app_user_ids = {
        r.user_id for r in db.query(Application).filter(Application.scheme_id == scheme.id).all()
    }
    target_ids = saved_user_ids | app_user_ids
    for uid in target_ids:
        prof = db.query(UserProfile).filter(UserProfile.user_id == uid).first()
        prefs = prof.notification_preferences if prof and prof.notification_preferences else {}
        if prefs.get("scheme_updates", True) is False:
            continue
        db.add(
            Notification(
                user_id=uid,
                notification_type="scheme_update",
                title_en=f"Verified update: {scheme.short_title}",
                title_ta=f"சரிபார்க்கப்பட்ட புதுப்பிப்பு: {scheme.short_title}",
                message_en=summary_en,
                message_ta=f"{scheme.short_title} திட்ட விவரங்கள் சரிபார்க்கப்பட்டு புதுப்பிக்கப்பட்டுள்ளன.",
                scheme_id=scheme.id,
            )
        )


@router.get("/schemes")
def admin_list_schemes(
    verification_status: Optional[str] = None,
    _user: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    q = db.query(Scheme).filter(Scheme.is_deleted.is_(False))
    if verification_status:
        q = q.filter(Scheme.verification_status == verification_status)
    rows = (
        q.options(joinedload(Scheme.department), joinedload(Scheme.category), joinedload(Scheme.translations), joinedload(Scheme.sources))
        .order_by(Scheme.updated_at.desc())
        .all()
    )
    items = []
    for s in rows:
        item = serialize_scheme_summary(s)
        item["current_version"] = s.current_version
        item["sources_count"] = len(s.sources)
        items.append(item)
    return items


@router.post("/schemes", status_code=status.HTTP_201_CREATED)
def admin_create_scheme(
    payload: SchemeCreateIn,
    request: Request,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    # Duplicate detection
    dup = (
        db.query(Scheme)
        .filter(
            (Scheme.scheme_code == payload.scheme_code.strip())
            | (func.lower(Scheme.official_name) == payload.official_name.strip().lower())
        )
        .first()
    )
    if dup:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate scheme detected (matches existing code '{dup.scheme_code}').",
        )

    base_slug = _slugify(payload.short_title)
    slug = base_slug
    counter = 1
    while db.query(Scheme).filter(Scheme.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    scheme = Scheme(
        scheme_code=payload.scheme_code.strip(),
        official_name=payload.official_name.strip(),
        short_title=payload.short_title.strip(),
        slug=slug,
        description=payload.description.strip(),
        department_id=payload.department_id,
        category_id=payload.category_id,
        government_level=payload.government_level,
        state_applicability=payload.state_applicability,
        district_applicability=payload.district_applicability,
        beneficiary_groups=payload.beneficiary_groups,
        eligibility_summary=payload.eligibility_summary,
        age_requirements=payload.age_requirements,
        income_requirements=payload.income_requirements,
        occupation_requirements=payload.occupation_requirements,
        education_requirements=payload.education_requirements,
        other_conditions=payload.other_conditions,
        benefits_summary=payload.benefits_summary,
        benefit_amount_text=payload.benefit_amount_text,
        application_process=payload.application_process,
        official_application_url=payload.official_application_url,
        official_information_url=str(payload.official_information_url),
        application_start_date=payload.application_start_date,
        application_end_date=payload.application_end_date,
        benefit_calc_config=payload.benefit_calc_config,
        verification_status="pending_review",
        is_published=False,
        current_version=1,
    )
    db.add(scheme)
    db.flush()

    db.add(
        SchemeSource(
            scheme_id=scheme.id,
            source_url=str(payload.official_information_url),
            source_organisation=payload.source_organisation.strip(),
            source_type="manual",
            last_checked_date=date.today(),
            verification_status="pending_review",
            link_status="pending_check",
            is_primary=True,
        )
    )
    db.add(
        SchemeVersion(
            scheme_id=scheme.id,
            version_number=1,
            snapshot={"official_name": scheme.official_name, "short_title": scheme.short_title},
            changed_fields=["created_draft"],
            reviewer_id=actor.id,
            review_notes="Created in review queue (unverified until reviewed).",
            verification_status="pending_review",
        )
    )
    record_audit_log(
        db,
        action="scheme_created",
        entity_type="scheme",
        entity_id=scheme.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"scheme_code": scheme.scheme_code, "status": "pending_review"},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(scheme)
    return {"id": scheme.id, "slug": scheme.slug, "verification_status": scheme.verification_status}


@router.put("/schemes/{scheme_id}")
def admin_update_scheme(
    scheme_id: int,
    payload: SchemeUpdateIn,
    request: Request,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id, Scheme.is_deleted.is_(False)).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    changes = payload.model_dump(exclude={"review_notes"}, exclude_unset=True)
    changed_fields = []
    for k, v in changes.items():
        if getattr(scheme, k) != v:
            setattr(scheme, k, v)
            changed_fields.append(k)

    if changed_fields:
        scheme.current_version += 1
        db.add(
            SchemeVersion(
                scheme_id=scheme.id,
                version_number=scheme.current_version,
                snapshot={
                    "official_name": scheme.official_name,
                    "short_title": scheme.short_title,
                    "benefits_summary": scheme.benefits_summary,
                    "eligibility_summary": scheme.eligibility_summary,
                    "official_information_url": scheme.official_information_url,
                },
                changed_fields=changed_fields,
                reviewer_id=actor.id,
                review_notes=payload.review_notes,
                verification_status=scheme.verification_status,
            )
        )
        if scheme.is_published and scheme.verification_status == "verified":
            summary_msg = f"Updated fields ({', '.join(changed_fields)}): {payload.review_notes}"
            db.add(
                SchemeUpdate(
                    scheme_id=scheme.id,
                    title_en=f"{scheme.short_title} — Information Updated",
                    title_ta=f"{scheme.short_title} — தகவல் புதுப்பிக்கப்பட்டது",
                    summary_en=summary_msg,
                    summary_ta=summary_msg,
                    source_url=scheme.official_information_url,
                    published_date=date.today(),
                    verified_date=date.today(),
                    is_verified=True,
                )
            )
            _notify_interested_citizens(db, scheme, summary_msg)

        record_audit_log(
            db,
            action="scheme_updated",
            entity_type="scheme",
            entity_id=scheme.id,
            actor_id=actor.id,
            actor_email=actor.email,
            details={"changed_fields": changed_fields, "version": scheme.current_version},
            ip_address=get_client_ip(request),
        )
        db.commit()
        search_engine.rebuild_index(db)
    return {
        "id": scheme.id,
        "current_version": scheme.current_version,
        "changed_fields": changed_fields,
    }


@router.get("/schemes/{scheme_id}/versions")
def admin_scheme_versions(
    scheme_id: int,
    _actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SchemeVersion)
        .filter(SchemeVersion.scheme_id == scheme_id)
        .order_by(SchemeVersion.version_number.desc())
        .all()
    )
    return [
        {
            "version_number": v.version_number,
            "changed_fields": v.changed_fields,
            "review_notes": v.review_notes,
            "verification_status": v.verification_status,
            "snapshot": v.snapshot,
            "created_at": v.created_at,
        }
        for v in rows
    ]


@router.post("/schemes/{scheme_id}/verify")
def admin_verify_scheme(
    scheme_id: int,
    payload: SchemeVerifyIn,
    request: Request,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id, Scheme.is_deleted.is_(False)).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    scheme.verification_status = payload.verification_status
    if payload.verification_status == "verified":
        scheme.last_verified_date = date.today()
        scheme.is_published = payload.publish
    else:
        scheme.is_published = False

    for src in db.query(SchemeSource).filter(SchemeSource.scheme_id == scheme.id).all():
        src.verification_status = payload.verification_status
        src.last_checked_date = date.today()
        if payload.verification_status == "verified":
            src.last_verified_date = date.today()
            src.link_status = "verified_by_reviewer"
        src.reviewer_id = actor.id
        src.review_notes = payload.review_notes

    scheme.current_version += 1
    db.add(
        SchemeVersion(
            scheme_id=scheme.id,
            version_number=scheme.current_version,
            snapshot={"official_name": scheme.official_name, "verification_status": scheme.verification_status},
            changed_fields=["verification_status", "is_published"],
            reviewer_id=actor.id,
            review_notes=payload.review_notes,
            verification_status=payload.verification_status,
        )
    )
    if scheme.verification_status == "verified" and scheme.is_published:
        if not db.query(SchemeUpdate).filter(SchemeUpdate.scheme_id == scheme.id).first():
            db.add(
                SchemeUpdate(
                    scheme_id=scheme.id,
                    title_en=f"{scheme.short_title} — Verified & Published",
                    title_ta=f"{scheme.short_title} — சரிபார்க்கப்பட்டு வெளியிடப்பட்டது",
                    summary_en=payload.review_notes,
                    summary_ta=payload.review_notes,
                    source_url=scheme.official_information_url,
                    published_date=date.today(),
                    verified_date=date.today(),
                    is_verified=True,
                )
            )
    record_audit_log(
        db,
        action="scheme_verification_changed",
        entity_type="scheme",
        entity_id=scheme.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"verification_status": payload.verification_status, "is_published": scheme.is_published},
        ip_address=get_client_ip(request),
    )
    db.commit()
    search_engine.rebuild_index(db)
    return {
        "id": scheme.id,
        "verification_status": scheme.verification_status,
        "is_published": scheme.is_published,
        "last_verified_date": scheme.last_verified_date,
    }


@router.post("/schemes/{scheme_id}/rules", status_code=status.HTTP_201_CREATED)
def admin_add_eligibility_rule(
    scheme_id: int,
    payload: SchemeRuleIn,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id, Scheme.is_deleted.is_(False)).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    rule = SchemeEligibilityRule(scheme_id=scheme.id, **payload.model_dump())
    db.add(rule)
    record_audit_log(
        db,
        action="eligibility_rule_added",
        entity_type="scheme",
        entity_id=scheme.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"rule_key": payload.rule_key, "field_name": payload.field_name},
    )
    db.commit()
    db.refresh(rule)
    return {"id": rule.id, "rule_key": rule.rule_key}


@router.delete("/schemes/{scheme_id}/rules/{rule_id}")
def admin_delete_rule(
    scheme_id: int,
    rule_id: int,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    deleted = (
        db.query(SchemeEligibilityRule)
        .filter(SchemeEligibilityRule.id == rule_id, SchemeEligibilityRule.scheme_id == scheme_id)
        .delete()
    )
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found.")
    record_audit_log(
        db,
        action="eligibility_rule_deleted",
        entity_type="scheme",
        entity_id=scheme_id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"rule_id": rule_id},
    )
    db.commit()
    return {"message": "Rule removed."}


@router.post("/schemes/{scheme_id}/documents", status_code=status.HTTP_201_CREATED)
def admin_add_scheme_document(
    scheme_id: int,
    payload: SchemeDocumentIn,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id, Scheme.is_deleted.is_(False)).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")
    doc = SchemeDocument(scheme_id=scheme.id, **payload.model_dump())
    db.add(doc)
    record_audit_log(
        db,
        action="scheme_document_added",
        entity_type="scheme",
        entity_id=scheme.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"document": payload.document_name_en},
    )
    db.commit()
    db.refresh(doc)
    return {"id": doc.id, "document_name_en": doc.document_name_en}


@router.put("/schemes/{scheme_id}/translation")
def admin_upsert_translation(
    scheme_id: int,
    payload: SchemeTranslationIn,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    scheme = db.query(Scheme).filter(Scheme.id == scheme_id, Scheme.is_deleted.is_(False)).first()
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    tr = (
        db.query(SchemeTranslation)
        .filter(
            SchemeTranslation.scheme_id == scheme.id,
            SchemeTranslation.language_code == payload.language_code,
        )
        .first()
    )
    review_status = "verified" if payload.approve else "pending_review"
    now = datetime.now(timezone.utc)
    if tr:
        tr.short_title = payload.short_title
        tr.description = payload.description
        tr.eligibility_summary = payload.eligibility_summary
        tr.benefits_summary = payload.benefits_summary
        tr.application_process = payload.application_process
        tr.review_status = review_status
        tr.reviewed_by_id = actor.id if payload.approve else None
        tr.reviewed_at = now if payload.approve else None
    else:
        tr = SchemeTranslation(
            scheme_id=scheme.id,
            language_code=payload.language_code,
            short_title=payload.short_title,
            description=payload.description,
            eligibility_summary=payload.eligibility_summary,
            benefits_summary=payload.benefits_summary,
            application_process=payload.application_process,
            review_status=review_status,
            reviewed_by_id=actor.id if payload.approve else None,
            reviewed_at=now if payload.approve else None,
        )
        db.add(tr)

    record_audit_log(
        db,
        action="scheme_translation_updated",
        entity_type="scheme",
        entity_id=scheme.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"language_code": payload.language_code, "review_status": review_status},
    )
    db.commit()
    search_engine.rebuild_index(db)
    return {"scheme_id": scheme.id, "language_code": payload.language_code, "review_status": review_status}


@router.post("/schemes/{scheme_id}/check-source")
def admin_check_source_and_expiry(
    scheme_id: int,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    scheme = (
        db.query(Scheme)
        .filter(Scheme.id == scheme_id, Scheme.is_deleted.is_(False))
        .options(joinedload(Scheme.sources))
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheme not found.")

    parsed = urlparse(scheme.official_information_url)
    valid_url = parsed.scheme in ("http", "https") and bool(parsed.netloc)
    is_official_domain = any(
        d in (parsed.netloc or "").lower() for d in [".gov.in", ".nic.in", "tn.gov.in", "tiic.org", "cmchistn.com"]
    )
    expired = bool(scheme.application_end_date and scheme.application_end_date < date.today())
    if expired:
        scheme.scheme_status = "expired"

    for src in scheme.sources:
        src.last_checked_date = date.today()
        src.link_status = "valid_official_domain" if (valid_url and is_official_domain) else ("valid_url_non_gov_domain" if valid_url else "broken_url")

    record_audit_log(
        db,
        action="source_checked",
        entity_type="scheme",
        entity_id=scheme.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"valid_url": valid_url, "is_official_domain": is_official_domain, "expired": expired},
    )
    db.commit()
    return {
        "scheme_id": scheme.id,
        "valid_url": valid_url,
        "is_official_domain": is_official_domain,
        "expired": expired,
        "scheme_status": scheme.scheme_status,
    }


def _import_candidate_records(
    db: Session,
    records: List[Dict[str, Any]],
    source_type: str,
    actor: User,
) -> Dict[str, Any]:
    default_dept = db.query(Department).first()
    default_cat = db.query(SchemeCategory).first()
    imported = 0
    duplicates: List[str] = []

    for rec in records:
        code = str(rec.get("scheme_code") or f"IMP-{_slugify(str(rec.get('short_title', 'scheme')))[:20].upper()}").strip()
        name = str(rec.get("official_name") or rec.get("short_title") or "").strip()
        if not name:
            continue
        dup = (
            db.query(Scheme)
            .filter((Scheme.scheme_code == code) | (func.lower(Scheme.official_name) == name.lower()))
            .first()
        )
        if dup:
            duplicates.append(f"{code} ({name})")
            continue

        base_slug = _slugify(str(rec.get("short_title") or name))
        slug = base_slug
        n = 1
        while db.query(Scheme).filter(Scheme.slug == slug).first():
            n += 1
            slug = f"{base_slug}-{n}"

        cat = (
            db.query(SchemeCategory).filter(SchemeCategory.slug == rec.get("category_slug")).first()
            or default_cat
        )
        dept = (
            db.query(Department).filter(Department.code == rec.get("department_code")).first()
            or default_dept
        )
        url = str(rec.get("official_information_url") or "https://www.tn.gov.in/").strip()

        scheme = Scheme(
            scheme_code=code,
            official_name=name,
            short_title=str(rec.get("short_title") or name)[:160],
            slug=slug,
            description=str(rec.get("description") or "Pending reviewer verification.")[:4000],
            department_id=dept.id,
            category_id=cat.id,
            government_level=str(rec.get("government_level") or "state"),
            state_applicability=str(rec.get("state_applicability") or "Tamil Nadu"),
            eligibility_summary=str(rec.get("eligibility_summary") or ""),
            benefits_summary=str(rec.get("benefits_summary") or ""),
            official_information_url=url,
            verification_status="pending_review",
            is_published=False,
            current_version=1,
        )
        db.add(scheme)
        db.flush()
        db.add(
            SchemeSource(
                scheme_id=scheme.id,
                source_url=url,
                source_organisation=str(rec.get("source_organisation") or "Imported Source"),
                source_type=source_type,
                last_checked_date=date.today(),
                verification_status="pending_review",
                link_status="pending_check",
                is_primary=True,
            )
        )
        imported += 1

    record_audit_log(
        db,
        action=f"schemes_imported_{source_type}",
        entity_type="scheme_import",
        actor_id=actor.id,
        actor_email=actor.email,
        details={"imported_count": imported, "duplicates_skipped": duplicates},
    )
    db.commit()
    return {
        "imported_count": imported,
        "duplicates_skipped": duplicates,
        "status": "pending_review",
        "note": "Imported items are isolated in the review queue and are NOT published until verified.",
    }


@router.post("/import/json")
async def admin_import_json(
    file: UploadFile = File(...),
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    try:
        data = json.loads(raw.decode("utf-8"))
        records = data if isinstance(data, list) else data.get("schemes", [])
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON file.") from exc
    return _import_candidate_records(db, records, "json_import", actor)


@router.post("/import/csv")
async def admin_import_csv(
    file: UploadFile = File(...),
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw)).fillna("")
        records = df.to_dict(orient="records")
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid CSV file.") from exc
    return _import_candidate_records(db, records, "csv_import", actor)


@router.post("/import/pdf")
async def admin_import_pdf(
    file: UploadFile = File(...),
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    try:
        parsed = parse_scheme_pdf_text(raw)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Could not read PDF file.") from exc
    return _import_candidate_records(db, [parsed], "gazette_pdf", actor)


@router.get("/reports")
def admin_list_reports(
    _actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    rows = db.query(InformationReport).order_by(InformationReport.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "scheme_id": r.scheme_id,
            "report_type": r.report_type,
            "description": r.description,
            "reported_url": r.reported_url,
            "status": r.status,
            "resolution_notes": r.resolution_notes,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.patch("/reports/{report_id}")
def admin_resolve_report(
    report_id: int,
    payload: ReportResolveIn,
    actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    rep = db.query(InformationReport).filter(InformationReport.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    rep.status = payload.status
    rep.resolution_notes = payload.resolution_notes
    rep.reviewed_by_id = actor.id
    if payload.status in ("resolved", "dismissed"):
        rep.resolved_at = datetime.now(timezone.utc)
    record_audit_log(
        db,
        action="information_report_updated",
        entity_type="information_report",
        entity_id=rep.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"status": payload.status},
    )
    db.commit()
    return {"id": rep.id, "status": rep.status}


@router.get("/support-requests")
def admin_list_support_requests(
    _actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    return db.query(SupportRequest).order_by(SupportRequest.created_at.desc()).all()


@router.get("/users")
def admin_list_users(
    _actor: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).filter(User.is_deleted.is_(False)).order_by(User.id.asc()).all()
    out = []
    for u in users:
        roles, _ = get_user_roles_and_permissions(u, db)
        out.append(
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "roles": roles,
                "is_active": u.is_active,
                "created_at": u.created_at,
            }
        )
    return out


@router.patch("/users/{user_id}/role")
def admin_assign_user_role(
    user_id: int,
    role_name: str = Query(pattern="^(citizen|reviewer|admin)$"),
    actor: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id, User.is_deleted.is_(False)).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    role = db.query(Role).filter(Role.name == role_name).first()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found.")

    db.query(UserRole).filter(UserRole.user_id == target.id).delete()
    db.add(UserRole(user_id=target.id, role_id=role.id))
    record_audit_log(
        db,
        action="user_role_changed",
        entity_type="user",
        entity_id=target.id,
        actor_id=actor.id,
        actor_email=actor.email,
        details={"new_role": role_name},
    )
    db.commit()
    return {"user_id": target.id, "role": role_name}


@router.get("/audit-logs")
def admin_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    _actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "actor_email": a.actor_email,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "details": a.details,
            "created_at": a.created_at,
        }
        for a in rows
    ]


@router.get("/analytics")
def admin_analytics(
    _actor: User = Depends(require_roles("admin", "reviewer")),
    db: Session = Depends(get_db),
):
    """Aggregate platform monitoring strictly from real database rows (zero PII, zero fake counts)."""
    verified_count = (
        db.query(func.count(Scheme.id))
        .filter(Scheme.is_deleted.is_(False), Scheme.verification_status == "verified")
        .scalar()
        or 0
    )
    unverified_count = (
        db.query(func.count(Scheme.id))
        .filter(Scheme.is_deleted.is_(False), Scheme.verification_status != "verified")
        .scalar()
        or 0
    )
    expired_count = (
        db.query(func.count(Scheme.id))
        .filter(Scheme.is_deleted.is_(False), Scheme.scheme_status == "expired")
        .scalar()
        or 0
    )
    backlog_count = (
        db.query(func.count(SchemeSource.id))
        .filter(SchemeSource.verification_status != "verified")
        .scalar()
        or 0
    )

    by_category = [
        {"name": name, "count": int(cnt)}
        for name, cnt in db.query(SchemeCategory.name_en, func.count(Scheme.id))
        .outerjoin(Scheme, (Scheme.category_id == SchemeCategory.id) & (Scheme.is_deleted.is_(False)))
        .group_by(SchemeCategory.name_en)
        .order_by(func.count(Scheme.id).desc())
        .all()
    ]
    by_department = [
        {"name": name, "count": int(cnt)}
        for name, cnt in db.query(Department.name_en, func.count(Scheme.id))
        .outerjoin(Scheme, (Scheme.department_id == Department.id) & (Scheme.is_deleted.is_(False)))
        .group_by(Department.name_en)
        .order_by(func.count(Scheme.id).desc())
        .all()
    ]
    by_level = [
        {"level": lvl, "count": int(cnt)}
        for lvl, cnt in db.query(Scheme.government_level, func.count(Scheme.id))
        .filter(Scheme.is_deleted.is_(False))
        .group_by(Scheme.government_level)
        .all()
    ]

    search_volume = db.query(func.count(SearchLog.id)).scalar() or 0
    popular_search_categories = [
        {"category": cat, "count": int(cnt)}
        for cat, cnt in db.query(SearchLog.category_slug, func.count(SearchLog.id))
        .filter(SearchLog.category_slug.is_not(None))
        .group_by(SearchLog.category_slug)
        .order_by(func.count(SearchLog.id).desc())
        .limit(10)
        .all()
    ]
    total_assessments = db.query(func.count(EligibilityAssessment.id)).scalar() or 0
    completed_assessments = (
        db.query(func.count(EligibilityAssessment.id))
        .filter(EligibilityAssessment.status == "completed")
        .scalar()
        or 0
    )
    saved_schemes_count = db.query(func.count(SavedScheme.id)).scalar() or 0
    applications_count = db.query(func.count(Application.id)).scalar() or 0
    open_reports_count = (
        db.query(func.count(InformationReport.id))
        .filter(InformationReport.status.in_(["pending", "under_review"]))
        .scalar()
        or 0
    )

    return {
        "verified_scheme_count": int(verified_count),
        "unverified_scheme_count": int(unverified_count),
        "expired_scheme_count": int(expired_count),
        "source_review_backlog": int(backlog_count),
        "search_volume": int(search_volume),
        "popular_search_categories": popular_search_categories,
        "total_assessments": int(total_assessments),
        "completed_assessments": int(completed_assessments),
        "assessment_completion_rate": (
            round((completed_assessments / total_assessments) * 100.0, 1)
            if total_assessments > 0
            else None
        ),
        "saved_scheme_count": int(saved_schemes_count),
        "application_tracker_count": int(applications_count),
        "open_information_reports": int(open_reports_count),
        "schemes_by_category": by_category,
        "schemes_by_department": by_department,
        "schemes_by_government_level": by_level,
    }
