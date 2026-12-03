from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.auth import User
from app.models.support import InformationReport, SupportArticle, SupportRequest
from app.schemas.citizen import InfoReportIn, SupportRequestIn
from app.security.auth import get_current_user_optional

router = APIRouter(prefix="/support", tags=["Support & Error Reporting"])


@router.get("/articles")
def list_support_articles(
    q: str = Query(default="", max_length=200),
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(SupportArticle)
    if category:
        query = query.filter(SupportArticle.category == category)
    rows = query.order_by(SupportArticle.display_order.asc()).all()
    clean = q.strip().lower()
    if clean:
        rows = [
            r
            for r in rows
            if clean in r.title_en.lower()
            or clean in r.body_en.lower()
            or clean in r.title_ta.lower()
            or clean in r.body_ta.lower()
        ]
    return [
        {
            "id": r.id,
            "slug": r.slug,
            "category": r.category,
            "title_en": r.title_en,
            "title_ta": r.title_ta,
            "body_en": r.body_en,
            "body_ta": r.body_ta,
            "is_faq": r.is_faq,
        }
        for r in rows
    ]


@router.post("/requests", status_code=status.HTTP_201_CREATED)
def submit_support_request(
    payload: SupportRequestIn,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    rec = SupportRequest(
        user_id=user.id if user else None,
        name=payload.name.strip(),
        email=payload.email.strip().lower(),
        topic=payload.topic.strip(),
        message=payload.message.strip(),
        status="open",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status, "message": "Support request submitted."}


@router.post("/reports", status_code=status.HTTP_201_CREATED)
def report_incorrect_information(
    payload: InfoReportIn,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    rec = InformationReport(
        user_id=user.id if user else None,
        scheme_id=payload.scheme_id,
        report_type=payload.report_type,
        description=payload.description.strip(),
        reported_url=payload.reported_url.strip() if payload.reported_url else None,
        status="pending",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status, "message": "Report submitted for administrator review."}
