from datetime import date, datetime
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class EligibilityAssessment(Base, TimestampMixin):
    __tablename__ = "eligibility_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_token: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    scheme_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("schemes.id", ondelete="SET NULL"), nullable=True
    )  # None => evaluated across all verified schemes
    consent_to_save: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    retention_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)
    summary: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    answers: Mapped[List["AssessmentAnswer"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    results: Mapped[List["AssessmentResult"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class AssessmentAnswer(Base, TimestampMixin):
    __tablename__ = "assessment_answers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("eligibility_assessments.id", ondelete="CASCADE"), nullable=False
    )
    field_name: Mapped[str] = mapped_column(String(80), nullable=False)
    answer_value: Mapped[dict] = mapped_column(JSON, nullable=False)  # {"value": ...}

    assessment: Mapped["EligibilityAssessment"] = relationship(back_populates="answers")


class AssessmentResult(Base, TimestampMixin):
    __tablename__ = "assessment_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("eligibility_assessments.id", ondelete="CASCADE"), nullable=False
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    outcome: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # appears_eligible, appears_ineligible, more_info_required, cannot_assess
    satisfied_conditions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    unsatisfied_conditions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_information: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    supporting_rules: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    verify_before_applying: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    assessment: Mapped["EligibilityAssessment"] = relationship(back_populates="results")


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"
    __table_args__ = (UniqueConstraint("user_id", "scheme_id", name="uq_user_rec_scheme"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False)
    explanation_en: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    matched_factors: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    feedback_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class SavedScheme(Base, TimestampMixin):
    __tablename__ = "saved_schemes"
    __table_args__ = (UniqueConstraint("user_id", "scheme_id", name="uq_user_saved_scheme"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)


class SchemeComparison(Base, TimestampMixin):
    __tablename__ = "scheme_comparisons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    scheme_ids: Mapped[list] = mapped_column(JSON, nullable=False)  # up to 3 scheme IDs
    title: Mapped[str] = mapped_column(String(200), default="Scheme Comparison", nullable=False)


class Application(Base, TimestampMixin):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    application_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    submission_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    department_name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), default="not_started", nullable=False
    )  # not_started, preparing_documents, ready_to_apply, submitted, under_review, additional_info_requested, approved, rejected, closed
    documents_submitted: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    next_action: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    user_updated_date: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    is_manual_status: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    attachments: Mapped[List["ApplicationDocument"]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class ApplicationDocument(Base, TimestampMixin):
    __tablename__ = "application_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text_preview: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="attachments")


class DocumentChecklist(Base, TimestampMixin):
    __tablename__ = "document_checklists"
    __table_args__ = (
        UniqueConstraint("user_id", "scheme_id", "scheme_document_id", name="uq_user_doc_check"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    scheme_document_id: Mapped[int] = mapped_column(
        ForeignKey("scheme_documents.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(40), default="need_to_obtain", nullable=False
    )  # available, not_available, need_to_obtain, not_applicable
    notes: Mapped[str] = mapped_column(String(255), default="", nullable=False)


class BenefitCalculation(Base, TimestampMixin):
    __tablename__ = "benefit_calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    inputs: Mapped[dict] = mapped_column(JSON, nullable=False)
    formula_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_amount: Mapped[float] = mapped_column(Float, nullable=False)
    maximum_limit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    assumptions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)


class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notification_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # scheme_update, deadline_reminder, application_reminder, document_reminder, verification_change, matching_scheme
    title_en: Mapped[str] = mapped_column(String(255), nullable=False)
    title_ta: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    message_en: Mapped[str] = mapped_column(Text, nullable=False)
    message_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    scheme_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("schemes.id", ondelete="SET NULL"), nullable=True
    )
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class SearchLog(Base, TimestampMixin):
    __tablename__ = "search_logs"
    __table_args__ = (Index("ix_search_logs_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    query_text: Mapped[str] = mapped_column(String(500), nullable=False)
    category_slug: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    filters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    result_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)


class SavedSearch(Base, TimestampMixin):
    __tablename__ = "saved_searches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    query_text: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    filters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)


class ViewedScheme(Base, TimestampMixin):
    __tablename__ = "viewed_schemes"
    __table_args__ = (UniqueConstraint("user_id", "scheme_id", name="uq_user_viewed_scheme"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    view_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    last_viewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
