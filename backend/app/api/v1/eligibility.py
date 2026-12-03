from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.database.session import get_db
from app.eligibility.engine import evaluate_schemes, get_dynamic_questions
from app.models.auth import User, UserProfile
from app.models.citizen import AssessmentAnswer, AssessmentResult, EligibilityAssessment
from app.schemas.citizen import EligibilityCheckRequest, EligibilityCheckResponse
from app.security.auth import get_current_user, get_current_user_optional
from app.services.serializers import DISCLAIMER_EN, DISCLAIMER_TA

router = APIRouter(prefix="/eligibility", tags=["Eligibility Engine"])


@router.get("/questions")
def fetch_questions(
    scheme_ids: Optional[str] = Query(default=None, description="Comma-separated scheme IDs"),
    db: Session = Depends(get_db),
):
    parsed_ids: Optional[List[int]] = None
    if scheme_ids:
        parsed_ids = [int(x.strip()) for x in scheme_ids.split(",") if x.strip().isdigit()]
    questions = get_dynamic_questions(db, scheme_ids=parsed_ids)
    return {
        "questions": questions,
        "disclaimer_en": DISCLAIMER_EN,
        "disclaimer_ta": DISCLAIMER_TA,
    }


@router.post("/evaluate", response_model=EligibilityCheckResponse)
def run_eligibility_evaluation(
    payload: EligibilityCheckRequest,
    user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    results = evaluate_schemes(
        db,
        answers=payload.answers,
        scheme_ids=payload.scheme_ids,
    )
    summary = {
        "appears_eligible": sum(1 for r in results if r["outcome"] == "appears_eligible"),
        "more_info_required": sum(1 for r in results if r["outcome"] == "more_info_required"),
        "appears_ineligible": sum(1 for r in results if r["outcome"] == "appears_ineligible"),
        "cannot_assess": sum(1 for r in results if r["outcome"] == "cannot_assess"),
        "total_evaluated": len(results),
    }

    assessment_id: Optional[int] = None
    saved = False
    if user and payload.consent_to_save:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        if profile is None or profile.consent_save_assessments:
            retention = datetime.now(timezone.utc) + timedelta(days=settings.ASSESSMENT_RETENTION_DAYS)
            assessment = EligibilityAssessment(
                user_id=user.id,
                scheme_id=payload.scheme_ids[0] if payload.scheme_ids and len(payload.scheme_ids) == 1 else None,
                consent_to_save=True,
                retention_expires_at=retention,
                status="completed",
                summary=summary,
            )
            db.add(assessment)
            db.flush()
            for field_name, val in payload.answers.items():
                if val is not None and val != "":
                    db.add(
                        AssessmentAnswer(
                            assessment_id=assessment.id,
                            field_name=field_name,
                            answer_value={"value": val},
                        )
                    )
            for r in results:
                db.add(
                    AssessmentResult(
                        assessment_id=assessment.id,
                        scheme_id=r["scheme_id"],
                        outcome=r["outcome"],
                        satisfied_conditions=r["satisfied_conditions"],
                        unsatisfied_conditions=r["unsatisfied_conditions"],
                        missing_information=r["missing_information"],
                        supporting_rules=r["supporting_rules"],
                        verify_before_applying=r["verify_before_applying"],
                        score=r["score"],
                    )
                )
            db.commit()
            assessment_id = assessment.id
            saved = True

    return {
        "assessment_id": assessment_id,
        "saved": saved,
        "disclaimer_en": DISCLAIMER_EN,
        "disclaimer_ta": DISCLAIMER_TA,
        "summary": summary,
        "results": results,
    }


@router.get("/history")
def get_assessment_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(EligibilityAssessment)
        .filter(EligibilityAssessment.user_id == user.id)
        .options(
            joinedload(EligibilityAssessment.answers),
            joinedload(EligibilityAssessment.results),
        )
        .order_by(EligibilityAssessment.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": a.id,
            "created_at": a.created_at,
            "summary": a.summary,
            "answers": {ans.field_name: ans.answer_value.get("value") for ans in a.answers},
            "results_count": len(a.results),
        }
        for a in rows
    ]
