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


class Department(Base, TimestampMixin):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(200), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    government_level: Mapped[str] = mapped_column(String(40), default="state", nullable=False)
    state: Mapped[str] = mapped_column(String(100), default="Tamil Nadu", nullable=False)
    official_website: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    schemes: Mapped[List["Scheme"]] = relationship(back_populates="department")


class SchemeCategory(Base, TimestampMixin):
    __tablename__ = "scheme_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_ta: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    description_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    description_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    icon_key: Mapped[str] = mapped_column(String(50), default="layers", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    schemes: Mapped[List["Scheme"]] = relationship(back_populates="category")


class Scheme(Base, TimestampMixin):
    __tablename__ = "schemes"
    __table_args__ = (
        Index("ix_schemes_verification_status", "verification_status"),
        Index("ix_schemes_state_level", "state_applicability", "government_level"),
        Index("ix_schemes_category_id", "category_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_code: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    official_name: Mapped[str] = mapped_column(String(255), nullable=False)
    short_title: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("scheme_categories.id", ondelete="RESTRICT"), nullable=False
    )

    government_level: Mapped[str] = mapped_column(
        String(40), default="state", nullable=False
    )  # central, state, department, district
    state_applicability: Mapped[str] = mapped_column(String(120), default="Tamil Nadu", nullable=False)
    district_applicability: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    beneficiary_groups: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    eligibility_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    age_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    income_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    occupation_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    education_requirements: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    other_conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    benefits_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    benefit_amount_text: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    application_process: Mapped[str] = mapped_column(Text, default="", nullable=False)
    official_application_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    official_information_url: Mapped[str] = mapped_column(String(500), nullable=False)

    application_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    application_end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    scheme_status: Mapped[str] = mapped_column(
        String(40), default="active", nullable=False
    )  # active, paused, expired, archived

    source_publication_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_verified_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(40), default="pending_review", nullable=False
    )  # draft, pending_review, verified, needs_reverification, rejected
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Benefit calculator configuration (only set when officially documented)
    benefit_calc_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    department: Mapped["Department"] = relationship(back_populates="schemes")
    category: Mapped["SchemeCategory"] = relationship(back_populates="schemes")
    versions: Mapped[List["SchemeVersion"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    sources: Mapped[List["SchemeSource"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    eligibility_rules: Mapped[List["SchemeEligibilityRule"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    benefits: Mapped[List["SchemeBenefit"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    documents: Mapped[List["SchemeDocument"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    translations: Mapped[List["SchemeTranslation"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    updates: Mapped[List["SchemeUpdate"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )
    faqs: Mapped[List["SchemeFaq"]] = relationship(
        back_populates="scheme", cascade="all, delete-orphan"
    )


class SchemeVersion(Base, TimestampMixin):
    __tablename__ = "scheme_versions"
    __table_args__ = (UniqueConstraint("scheme_id", "version_number", name="uq_scheme_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    changed_fields: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    reviewer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    review_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="versions")


class SchemeSource(Base, TimestampMixin):
    __tablename__ = "scheme_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_organisation: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(
        String(50), default="official_portal", nullable=False
    )  # official_portal, gazette_pdf, csv_import, json_import, manual
    last_checked_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_verified_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="pending_review", nullable=False)
    link_status: Mapped[str] = mapped_column(String(40), default="unchecked", nullable=False)
    reviewer_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    review_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="sources")


class SchemeEligibilityRule(Base, TimestampMixin):
    __tablename__ = "scheme_eligibility_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    rule_key: Mapped[str] = mapped_column(String(80), nullable=False)
    field_name: Mapped[str] = mapped_column(String(80), nullable=False)
    operator: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # eq, neq, gte, lte, in, not_in, contains, bool_true
    expected_value: Mapped[dict] = mapped_column(JSON, nullable=False)  # {"value": ...}
    description_en: Mapped[str] = mapped_column(Text, nullable=False)
    description_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    official_rule_reference: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="eligibility_rules")


class SchemeBenefit(Base, TimestampMixin):
    __tablename__ = "scheme_benefits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    benefit_type: Mapped[str] = mapped_column(String(80), nullable=False)
    title_en: Mapped[str] = mapped_column(String(255), nullable=False)
    title_ta: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    description_en: Mapped[str] = mapped_column(Text, nullable=False)
    description_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    amount_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    amount_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    frequency: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="benefits")


class SchemeDocument(Base, TimestampMixin):
    __tablename__ = "scheme_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    document_name_en: Mapped[str] = mapped_column(String(200), nullable=False)
    document_name_ta: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    why_needed_en: Mapped[str] = mapped_column(Text, nullable=False)
    why_needed_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    accepted_formats: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    instructions_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    instructions_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="documents")


class SchemeTranslation(Base, TimestampMixin):
    __tablename__ = "scheme_translations"
    __table_args__ = (UniqueConstraint("scheme_id", "language_code", name="uq_scheme_lang"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    language_code: Mapped[str] = mapped_column(String(10), nullable=False)  # "ta"
    short_title: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    eligibility_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    benefits_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    application_process: Mapped[str] = mapped_column(Text, default="", nullable=False)
    review_status: Mapped[str] = mapped_column(
        String(40), default="pending_review", nullable=False
    )  # pending_review, verified
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    scheme: Mapped["Scheme"] = relationship(back_populates="translations")


class SchemeUpdate(Base, TimestampMixin):
    __tablename__ = "scheme_updates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    title_en: Mapped[str] = mapped_column(String(255), nullable=False)
    title_ta: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    summary_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    published_date: Mapped[date] = mapped_column(Date, nullable=False)
    verified_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="updates")


class SchemeFaq(Base, TimestampMixin):
    __tablename__ = "scheme_faqs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False
    )
    question_en: Mapped[str] = mapped_column(Text, nullable=False)
    question_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    answer_en: Mapped[str] = mapped_column(Text, nullable=False)
    answer_ta: Mapped[str] = mapped_column(Text, default="", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="faqs")
