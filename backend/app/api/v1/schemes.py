from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.document_processing.processor import export_comparison_pdf
from app.models.auth import User, UserProfile
from app.models.citizen import (
    Application,
    BenefitCalculation,
    EligibilityAssessment,
    SavedScheme,
    SchemeComparison,
    SearchLog,
    ViewedScheme,
)
from app.models.schemes import (
    Department,
    Scheme,
    SchemeCategory,
    SchemeUpdate,
)
from app.schemas.citizen import (
    AssistantQueryIn,
    BenefitCalcRequest,
    BenefitCalcResponse,
    CompareRequest,
)
from app.schemas.schemes import CategoryOut, DepartmentOut, SchemeDetailOut, SchemeUpdateOut
from app.search.engine import search_engine
from app.security.auth import get_current_user_optional
from app.services.assistant import answer_citizen_question
from app.services.benefit_calculator import calculate_scheme_benefit
from app.services.serializers import serialize_scheme_detail, serialize_scheme_summary

router = APIRouter(prefix="/schemes", tags=["Schemes & Discovery"])


def _matches_state(scheme_state: str, selected_state: Optional[str]) -> bool:
    if not selected_state or not selected_state.strip():
        return True
    st_lower = selected_state.strip().lower()
    app_lower = (scheme_state or "").lower()
    return st_lower in app_lower or "all india" in app_lower


@router.get("/categories", response_model=List[CategoryOut])
def list_categories(
    state: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    cats = db.query(SchemeCategory).order_by(SchemeCategory.display_order.asc()).all()
    schemes = (
        db.query(Scheme.category_id, Scheme.state_applicability)
        .filter(
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .all()
    )
    counts: dict[int, int] = {}
    for cat_id, app_state in schemes:
        if _matches_state(app_state, state):
            counts[cat_id] = counts.get(cat_id, 0) + 1
    return [
        {
            "id": c.id,
            "slug": c.slug,
            "name_en": c.name_en,
            "name_ta": c.name_ta,
            "description_en": c.description_en,
            "description_ta": c.description_ta,
            "icon_key": c.icon_key,
            "display_order": c.display_order,
            "scheme_count": int(counts.get(c.id, 0)),
        }
        for c in cats
    ]


@router.get("/departments", response_model=List[DepartmentOut])
def list_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.name_en.asc()).all()


@router.get("/stats")
def get_home_stats(
    state: Optional[str] = Query(default=None),
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    verified_rows = (
        db.query(Scheme.id, Scheme.department_id, Scheme.category_id, Scheme.state_applicability)
        .filter(
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .all()
    )
    matching_rows = [r for r in verified_rows if _matches_state(r[3], state)]
    verified_schemes_count = len(matching_rows)
    if state and state.strip():
        departments_count = len({r[1] for r in matching_rows})
        categories_count = len({r[2] for r in matching_rows})
    else:
        departments_count = db.query(func.count(Department.id)).scalar() or 0
        categories_count = db.query(func.count(SchemeCategory.id)).scalar() or 0

    result = {
        "verified_schemes_count": int(verified_schemes_count),
        "departments_count": int(departments_count),
        "categories_count": int(categories_count),
        "authenticated": user is not None,
        "matching_profile_count": None,
        "saved_schemes_count": None,
        "tracked_applications_count": None,
        "latest_assessment_eligible_count": None,
    }
    if user:
        saved_count = (
            db.query(func.count(SavedScheme.id))
            .filter(SavedScheme.user_id == user.id)
            .scalar()
            or 0
        )
        apps_count = (
            db.query(func.count(Application.id))
            .filter(Application.user_id == user.id)
            .scalar()
            or 0
        )
        latest_assessment = (
            db.query(EligibilityAssessment)
            .filter(EligibilityAssessment.user_id == user.id)
            .order_by(EligibilityAssessment.created_at.desc())
            .first()
        )
        eligible_count = (
            latest_assessment.summary.get("appears_eligible")
            if latest_assessment and latest_assessment.summary
            else None
        )
        profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        matching_count = None
        if profile and (profile.occupation or profile.age is not None or profile.interests):
            matching_count = eligible_count
        result.update(
            {
                "matching_profile_count": matching_count,
                "saved_schemes_count": int(saved_count),
                "tracked_applications_count": int(apps_count),
                "latest_assessment_eligible_count": eligible_count,
            }
        )
    return result


@router.get("/updates", response_model=List[SchemeUpdateOut])
def list_verified_updates(
    limit: int = Query(default=20, ge=1, le=100),
    state: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SchemeUpdate)
        .join(Scheme, Scheme.id == SchemeUpdate.scheme_id)
        .filter(
            SchemeUpdate.is_verified.is_(True),
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .options(joinedload(SchemeUpdate.scheme).joinedload(Scheme.department))
        .order_by(SchemeUpdate.published_date.desc(), SchemeUpdate.id.desc())
        .limit(limit * 3)
        .all()
    )
    filtered = [
        u for u in rows if u.scheme and _matches_state(u.scheme.state_applicability, state)
    ][:limit]
    return [
        {
            "id": u.id,
            "scheme_id": u.scheme_id,
            "scheme_title": u.scheme.short_title if u.scheme else "",
            "department_name": u.scheme.department.name_en if u.scheme and u.scheme.department else "",
            "title_en": u.title_en,
            "title_ta": u.title_ta,
            "summary_en": u.summary_en,
            "summary_ta": u.summary_ta,
            "source_url": u.source_url,
            "published_date": u.published_date,
            "verified_date": u.verified_date,
            "is_verified": u.is_verified,
        }
        for u in filtered
    ]


@router.get("/suggestions")
def search_suggestions(
    q: str = Query(default="", max_length=200),
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    clean = q.strip().lower()
    schemes = (
        db.query(Scheme)
        .filter(
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .options(joinedload(Scheme.translations))
        .all()
    )
    scheme_suggestions = []
    for s in schemes:
        ta_title = next((t.short_title for t in s.translations if t.language_code == "ta"), "")
        if not clean or clean in s.short_title.lower() or clean in s.official_name.lower() or clean in ta_title.lower():
            scheme_suggestions.append(
                {"slug": s.slug, "title_en": s.short_title, "title_ta": ta_title}
            )

    history = []
    if user:
        logs = (
            db.query(SearchLog)
            .filter(SearchLog.user_id == user.id, SearchLog.query_text != "")
            .order_by(SearchLog.created_at.desc())
            .limit(8)
            .all()
        )
        seen = set()
        for log in logs:
            if log.query_text not in seen:
                history.append(log.query_text)
                seen.add(log.query_text)

    return {"suggestions": scheme_suggestions[:8], "recent_history": history[:5]}


@router.get("")
def discover_schemes(
    q: str = Query(default="", max_length=500),
    category: Optional[str] = None,
    government_level: Optional[str] = None,
    state: Optional[str] = None,
    district: Optional[str] = None,
    department_id: Optional[int] = None,
    occupation: Optional[str] = None,
    age_group: Optional[str] = None,
    income_max: Optional[float] = None,
    education: Optional[str] = None,
    sort_by: str = Query(default="relevance", pattern="^(relevance|recent|alphabetical)$"),
    language: str = Query(default="en", pattern="^(en|ta)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    ranked = search_engine.search(
        db,
        query=q,
        category_slug=category,
        government_level=government_level,
        state=state,
        district=district,
        department_id=department_id,
        occupation=occupation,
        age_group=age_group,
        income_max=income_max,
        education=education,
        sort_by=sort_by,
    )

    if q.strip() or category:
        db.add(
            SearchLog(
                user_id=user.id if user else None,
                query_text=q.strip(),
                category_slug=category,
                filters={
                    "government_level": government_level,
                    "state": state,
                    "occupation": occupation,
                },
                result_count=len(ranked),
                language=language,
            )
        )
        db.commit()

    total = len(ranked)
    start = (page - 1) * page_size
    page_items = ranked[start : start + page_size]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size) if total > 0 else 0,
        "items": [
            serialize_scheme_summary(r.scheme, match_score=r.score, match_reasons=r.reasons)
            for r in page_items
        ],
    }


@router.post("/compare")
def compare_schemes(
    payload: CompareRequest,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    unique_ids = list(dict.fromkeys(payload.scheme_ids))
    if len(unique_ids) < 2 or len(unique_ids) > 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select between 2 and 3 schemes to compare.",
        )

    schemes = (
        db.query(Scheme)
        .filter(
            Scheme.id.in_(unique_ids),
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .options(
            joinedload(Scheme.department),
            joinedload(Scheme.category),
            joinedload(Scheme.documents),
            joinedload(Scheme.translations),
        )
        .all()
    )
    if len(schemes) < 2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected verified schemes not found.")

    by_id = {s.id: s for s in schemes}
    ordered = [by_id[i] for i in unique_ids if i in by_id]

    if payload.save_comparison and user:
        db.add(
            SchemeComparison(
                user_id=user.id,
                scheme_ids=[s.id for s in ordered],
                title=" vs ".join(s.short_title for s in ordered)[:200],
            )
        )
        db.commit()

    comparison_fields = [
        ("Scheme Name", lambda s: s.official_name),
        ("Department", lambda s: s.department.name_en if s.department else ""),
        ("Government Level", lambda s: s.government_level.title()),
        ("Beneficiary Group", lambda s: ", ".join(s.beneficiary_groups or [])),
        ("Eligibility Conditions", lambda s: s.eligibility_summary),
        ("Age Criteria", lambda s: s.age_requirements or "Verify on portal"),
        ("Income Criteria", lambda s: s.income_requirements or "Verify on portal"),
        ("Benefits", lambda s: s.benefits_summary),
        ("Financial Assistance", lambda s: s.benefit_amount_text or "See official benefits"),
        ("Documents Required", lambda s: [d.document_name_en for d in s.documents]),
        ("Application Method", lambda s: s.application_process),
        (
            "Application Deadline",
            lambda s: s.application_end_date.isoformat() if s.application_end_date else "Ongoing / Check official portal",
        ),
        ("Geographic Applicability", lambda s: s.district_applicability or s.state_applicability),
        ("Official Source", lambda s: s.official_information_url),
        ("Last Verified Date", lambda s: s.last_verified_date.isoformat() if s.last_verified_date else "Pending"),
    ]

    matrix = []
    for label, fn in comparison_fields:
        values = [fn(s) for s in ordered]
        serialized_vals = [", ".join(v) if isinstance(v, list) else str(v) for v in values]
        differs = len(set(serialized_vals)) > 1
        matrix.append({"attribute": label, "differs": differs, "values": values})

    return {
        "schemes": [serialize_scheme_summary(s) for s in ordered],
        "comparison_matrix": matrix,
        "neutrality_note": "Side-by-side differences are factual comparisons from verified records; no scheme is ranked as universally superior.",
    }


@router.post("/compare/export-pdf")
def export_comparison_to_pdf(payload: CompareRequest, db: Session = Depends(get_db)):
    unique_ids = list(dict.fromkeys(payload.scheme_ids))
    schemes = (
        db.query(Scheme)
        .filter(
            Scheme.id.in_(unique_ids),
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .options(joinedload(Scheme.department), joinedload(Scheme.documents))
        .all()
    )
    if len(schemes) < 2:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Select at least 2 verified schemes.")

    pdf_bytes = export_comparison_pdf(schemes)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="urimaiq-scheme-comparison.pdf"'},
    )


@router.post("/calculate-benefit", response_model=BenefitCalcResponse)
def compute_benefit(
    payload: BenefitCalcRequest,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    scheme = (
        db.query(Scheme)
        .filter(
            Scheme.id == payload.scheme_id,
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .first()
    )
    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verified scheme not found.")

    try:
        res = calculate_scheme_benefit(scheme, payload.inputs)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if res["available"]:
        db.add(
            BenefitCalculation(
                user_id=user.id if user else None,
                scheme_id=scheme.id,
                inputs=payload.inputs,
                formula_explanation=res["formula_explanation"],
                estimated_amount=res["estimated_amount"],
                maximum_limit=res["maximum_limit"],
                assumptions=res["assumptions"],
                source_url=res["source_url"],
            )
        )
        db.commit()
    return res


@router.post("/assistant")
def citizen_assistant(payload: AssistantQueryIn, db: Session = Depends(get_db)):
    return answer_citizen_question(
        db,
        question=payload.question,
        language=payload.language,
        scheme_id=payload.scheme_id,
    )


@router.get("/{slug_or_id}", response_model=SchemeDetailOut)
def get_scheme_detail(
    slug_or_id: str,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    q = db.query(Scheme).filter(
        Scheme.is_deleted.is_(False),
        Scheme.is_published.is_(True),
        Scheme.verification_status == "verified",
    )
    if slug_or_id.isdigit():
        q = q.filter(Scheme.id == int(slug_or_id))
    else:
        q = q.filter(Scheme.slug == slug_or_id)

    scheme = q.options(
        joinedload(Scheme.department),
        joinedload(Scheme.category),
        joinedload(Scheme.sources),
        joinedload(Scheme.eligibility_rules),
        joinedload(Scheme.documents),
        joinedload(Scheme.translations),
        joinedload(Scheme.faqs),
        joinedload(Scheme.updates),
    ).first()

    if not scheme:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Verified scheme not found.")

    if user:
        viewed = (
            db.query(ViewedScheme)
            .filter(ViewedScheme.user_id == user.id, ViewedScheme.scheme_id == scheme.id)
            .first()
        )
        now = datetime.now(timezone.utc)
        if viewed:
            viewed.view_count += 1
            viewed.last_viewed_at = now
        else:
            db.add(ViewedScheme(user_id=user.id, scheme_id=scheme.id, view_count=1, last_viewed_at=now))
        db.commit()

    related = (
        db.query(Scheme)
        .filter(
            Scheme.category_id == scheme.category_id,
            Scheme.id != scheme.id,
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
        )
        .options(joinedload(Scheme.department), joinedload(Scheme.category), joinedload(Scheme.translations))
        .limit(3)
        .all()
    )
    return serialize_scheme_detail(scheme, related)
