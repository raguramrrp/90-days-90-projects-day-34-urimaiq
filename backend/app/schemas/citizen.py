from datetime import date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class EligibilityCheckRequest(BaseModel):
    scheme_ids: Optional[List[int]] = None
    answers: Dict[str, Any] = Field(default_factory=dict)
    consent_to_save: bool = False


class SchemeEligibilityResultOut(BaseModel):
    scheme_id: int
    scheme_title: str
    scheme_title_ta: str = ""
    scheme_slug: str
    department_name: str
    official_information_url: str
    last_verified_date: Optional[date] = None
    outcome: str
    outcome_label_en: str
    outcome_label_ta: str
    satisfied_conditions: List[Dict[str, str]]
    unsatisfied_conditions: List[Dict[str, str]]
    missing_information: List[Dict[str, str]]
    supporting_rules: List[Dict[str, str]]
    verify_before_applying: List[str]
    score: float


class EligibilityCheckResponse(BaseModel):
    assessment_id: Optional[int] = None
    saved: bool
    disclaimer_en: str
    disclaimer_ta: str
    summary: Dict[str, int]
    results: List[SchemeEligibilityResultOut]


class CompareRequest(BaseModel):
    scheme_ids: List[int] = Field(min_length=2, max_length=3)
    save_comparison: bool = False


class BenefitCalcRequest(BaseModel):
    scheme_id: int
    inputs: Dict[str, Any] = Field(default_factory=dict)


class BenefitCalcResponse(BaseModel):
    scheme_id: int
    scheme_title: str
    available: bool
    estimated_amount: Optional[float] = None
    maximum_limit: Optional[float] = None
    formula_explanation: str
    inputs: Dict[str, Any]
    assumptions: List[str]
    source_url: str
    disclaimer: str


class ApplicationCreateIn(BaseModel):
    scheme_id: int
    application_reference: Optional[str] = Field(default=None, max_length=120)
    submission_date: Optional[date] = None
    status: str = Field(
        default="not_started",
        pattern="^(not_started|preparing_documents|ready_to_apply|submitted|under_review|additional_info_requested|approved|rejected|closed)$",
    )
    documents_submitted: List[str] = []
    notes: str = ""
    next_action: str = ""


class ApplicationUpdateIn(BaseModel):
    application_reference: Optional[str] = Field(default=None, max_length=120)
    submission_date: Optional[date] = None
    status: Optional[str] = Field(
        default=None,
        pattern="^(not_started|preparing_documents|ready_to_apply|submitted|under_review|additional_info_requested|approved|rejected|closed)$",
    )
    documents_submitted: Optional[List[str]] = None
    notes: Optional[str] = None
    next_action: Optional[str] = None


class DocumentChecklistUpdateIn(BaseModel):
    scheme_id: int
    scheme_document_id: int
    status: str = Field(pattern="^(available|not_available|need_to_obtain|not_applicable)$")
    notes: str = Field(default="", max_length=255)


class AssistantQueryIn(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    language: str = Field(default="en", pattern="^(en|ta)$")
    scheme_id: Optional[int] = None


class SupportRequestIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    topic: str = Field(min_length=2, max_length=120)
    message: str = Field(min_length=10, max_length=3000)


class InfoReportIn(BaseModel):
    scheme_id: Optional[int] = None
    report_type: str = Field(
        pattern="^(outdated_info|broken_link|incorrect_eligibility|translation_issue|other)$"
    )
    description: str = Field(min_length=10, max_length=2000)
    reported_url: Optional[str] = Field(default=None, max_length=500)


class SavedSearchIn(BaseModel):
    label: str = Field(min_length=2, max_length=160)
    query_text: str = ""
    filters: Dict[str, Any] = Field(default_factory=dict)


class RecommendationFeedbackIn(BaseModel):
    scheme_id: int
    dismissed: bool = True
    reason: Optional[str] = Field(default=None, max_length=255)


class ReportResolveIn(BaseModel):
    status: str = Field(pattern="^(under_review|resolved|dismissed)$")
    resolution_notes: str = Field(min_length=2, max_length=1000)
