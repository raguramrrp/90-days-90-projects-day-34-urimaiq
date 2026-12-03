from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, HttpUrl


class DepartmentOut(BaseModel):
    id: int
    code: str
    name_en: str
    name_ta: str
    government_level: str
    state: str
    official_website: Optional[str] = None


class CategoryOut(BaseModel):
    id: int
    slug: str
    name_en: str
    name_ta: str
    description_en: str
    description_ta: str
    icon_key: str
    display_order: int
    scheme_count: int = 0


class SchemeSourceOut(BaseModel):
    id: int
    source_url: str
    source_organisation: str
    source_type: str
    last_checked_date: Optional[date] = None
    last_verified_date: Optional[date] = None
    verification_status: str
    link_status: str
    review_notes: str
    is_primary: bool


class SchemeRuleIn(BaseModel):
    rule_key: str = Field(min_length=2, max_length=80)
    field_name: str = Field(min_length=2, max_length=80)
    operator: str = Field(pattern="^(eq|neq|gte|lte|in|not_in|contains|bool_true)$")
    expected_value: Dict[str, Any]
    description_en: str = Field(min_length=3)
    description_ta: str = ""
    official_rule_reference: str = ""
    is_mandatory: bool = True
    is_verified: bool = True


class SchemeRuleOut(SchemeRuleIn):
    id: int


class SchemeDocumentIn(BaseModel):
    document_name_en: str = Field(min_length=2, max_length=200)
    document_name_ta: str = ""
    why_needed_en: str = Field(min_length=2)
    why_needed_ta: str = ""
    is_required: bool = True
    accepted_formats: Optional[str] = None
    instructions_en: str = ""
    instructions_ta: str = ""


class SchemeDocumentOut(SchemeDocumentIn):
    id: int


class SchemeFaqOut(BaseModel):
    id: int
    question_en: str
    question_ta: str
    answer_en: str
    answer_ta: str


class SchemeUpdateOut(BaseModel):
    id: int
    scheme_id: int
    scheme_title: str = ""
    department_name: str = ""
    title_en: str
    title_ta: str
    summary_en: str
    summary_ta: str
    source_url: str
    published_date: date
    verified_date: Optional[date] = None
    is_verified: bool


class SchemeTranslationIn(BaseModel):
    language_code: str = Field(default="ta", pattern="^(ta|en)$")
    short_title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=5)
    eligibility_summary: str = ""
    benefits_summary: str = ""
    application_process: str = ""
    approve: bool = False


class SchemeTranslationOut(BaseModel):
    id: int
    language_code: str
    short_title: str
    description: str
    eligibility_summary: str
    benefits_summary: str
    application_process: str
    review_status: str
    reviewed_at: Optional[datetime] = None


class SchemeSummaryOut(BaseModel):
    id: int
    scheme_code: str
    official_name: str
    short_title: str
    slug: str
    description: str
    department_id: int
    department_name_en: str
    department_name_ta: str
    category_id: int
    category_slug: str
    category_name_en: str
    category_name_ta: str
    government_level: str
    state_applicability: str
    district_applicability: Optional[str] = None
    beneficiary_groups: List[str] = []
    eligibility_summary: str
    benefits_summary: str
    benefit_amount_text: Optional[str] = None
    official_information_url: str
    official_application_url: Optional[str] = None
    application_end_date: Optional[date] = None
    scheme_status: str
    last_verified_date: Optional[date] = None
    verification_status: str
    is_published: bool
    has_calculator: bool = False
    tamil_translation: Optional[SchemeTranslationOut] = None
    match_score: Optional[float] = None
    match_reasons: List[str] = []


class SchemeDetailOut(SchemeSummaryOut):
    age_requirements: Optional[str] = None
    income_requirements: Optional[str] = None
    occupation_requirements: Optional[str] = None
    education_requirements: Optional[str] = None
    other_conditions: Optional[str] = None
    application_process: str
    application_start_date: Optional[date] = None
    source_publication_date: Optional[date] = None
    current_version: int
    benefit_calc_config: Optional[Dict[str, Any]] = None
    sources: List[SchemeSourceOut] = []
    eligibility_rules: List[SchemeRuleOut] = []
    documents: List[SchemeDocumentOut] = []
    faqs: List[SchemeFaqOut] = []
    updates: List[SchemeUpdateOut] = []
    related_schemes: List[SchemeSummaryOut] = []
    disclaimer: str


class SchemeCreateIn(BaseModel):
    scheme_code: str = Field(min_length=3, max_length=80)
    official_name: str = Field(min_length=3, max_length=255)
    short_title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10)
    department_id: int
    category_id: int
    government_level: str = Field(default="state", pattern="^(central|state|department|district)$")
    state_applicability: str = Field(default="Tamil Nadu", max_length=120)
    district_applicability: Optional[str] = None
    beneficiary_groups: List[str] = []
    eligibility_summary: str = ""
    age_requirements: Optional[str] = None
    income_requirements: Optional[str] = None
    occupation_requirements: Optional[str] = None
    education_requirements: Optional[str] = None
    other_conditions: Optional[str] = None
    benefits_summary: str = ""
    benefit_amount_text: Optional[str] = None
    application_process: str = ""
    official_application_url: Optional[str] = None
    official_information_url: HttpUrl
    source_organisation: str = Field(min_length=2, max_length=255)
    application_start_date: Optional[date] = None
    application_end_date: Optional[date] = None
    benefit_calc_config: Optional[Dict[str, Any]] = None


class SchemeUpdateIn(BaseModel):
    official_name: Optional[str] = None
    short_title: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    department_id: Optional[int] = None
    government_level: Optional[str] = None
    state_applicability: Optional[str] = None
    district_applicability: Optional[str] = None
    beneficiary_groups: Optional[List[str]] = None
    eligibility_summary: Optional[str] = None
    age_requirements: Optional[str] = None
    income_requirements: Optional[str] = None
    occupation_requirements: Optional[str] = None
    education_requirements: Optional[str] = None
    other_conditions: Optional[str] = None
    benefits_summary: Optional[str] = None
    benefit_amount_text: Optional[str] = None
    application_process: Optional[str] = None
    official_application_url: Optional[str] = None
    official_information_url: Optional[str] = None
    application_end_date: Optional[date] = None
    scheme_status: Optional[str] = None
    review_notes: str = "Updated scheme record"
    benefit_calc_config: Optional[Dict[str, Any]] = None


class SchemeVerifyIn(BaseModel):
    verification_status: str = Field(pattern="^(verified|needs_reverification|rejected|pending_review)$")
    publish: bool = True
    review_notes: str = Field(min_length=2, max_length=1000)
