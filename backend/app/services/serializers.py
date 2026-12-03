from __future__ import annotations

from typing import List, Optional
from app.models.auth import User
from app.models.schemes import Scheme


DISCLAIMER_EN = (
    "Informational guidance only: Eligibility assessments and summaries are based on published scheme rules "
    "and do not constitute official government eligibility approval or sanction."
)
DISCLAIMER_TA = (
    "தகவல் வழிகாட்டுதலுக்கு மட்டுமே: தகுதி மதிப்பீடுகள் வெளியிடப்பட்ட திட்ட விதிகளை அடிப்படையாகக் கொண்டவை; "
    "அதிகாரப்பூர்வ அரசு ஒப்புதல் அல்ல."
)


def serialize_user(user: User, roles: List[str], permissions: List[str]) -> dict:
    p = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "preferred_language": user.preferred_language,
        "roles": roles,
        "permissions": permissions,
        "created_at": user.created_at,
        "profile": (
            {
                "age": p.age,
                "state": p.state,
                "district": p.district,
                "occupation": p.occupation,
                "education_level": p.education_level,
                "annual_income": p.annual_income,
                "employment_status": p.employment_status,
                "gender": p.gender,
                "is_farmer": p.is_farmer,
                "has_disability": p.has_disability,
                "disability_percentage": p.disability_percentage,
                "residence_type": p.residence_type,
                "family_size": p.family_size,
                "interests": p.interests or [],
                "consent_save_profile": p.consent_save_profile,
                "consent_personalization": p.consent_personalization,
                "consent_save_assessments": p.consent_save_assessments,
                "notification_preferences": p.notification_preferences or {},
            }
            if p
            else None
        ),
    }


def serialize_scheme_summary(
    s: Scheme,
    match_score: Optional[float] = None,
    match_reasons: Optional[List[str]] = None,
) -> dict:
    ta_tr = next(
        (t for t in s.translations if t.language_code == "ta" and t.review_status == "verified"),
        None,
    )
    return {
        "id": s.id,
        "scheme_code": s.scheme_code,
        "official_name": s.official_name,
        "short_title": s.short_title,
        "slug": s.slug,
        "description": s.description,
        "department_id": s.department_id,
        "department_name_en": s.department.name_en if s.department else "",
        "department_name_ta": s.department.name_ta if s.department else "",
        "category_id": s.category_id,
        "category_slug": s.category.slug if s.category else "",
        "category_name_en": s.category.name_en if s.category else "",
        "category_name_ta": s.category.name_ta if s.category else "",
        "government_level": s.government_level,
        "state_applicability": s.state_applicability,
        "district_applicability": s.district_applicability,
        "beneficiary_groups": s.beneficiary_groups or [],
        "eligibility_summary": s.eligibility_summary,
        "benefits_summary": s.benefits_summary,
        "benefit_amount_text": s.benefit_amount_text,
        "official_information_url": s.official_information_url,
        "official_application_url": s.official_application_url,
        "application_end_date": s.application_end_date,
        "scheme_status": s.scheme_status,
        "last_verified_date": s.last_verified_date,
        "verification_status": s.verification_status,
        "is_published": s.is_published,
        "has_calculator": bool(s.benefit_calc_config),
        "tamil_translation": (
            {
                "id": ta_tr.id,
                "language_code": ta_tr.language_code,
                "short_title": ta_tr.short_title,
                "description": ta_tr.description,
                "eligibility_summary": ta_tr.eligibility_summary,
                "benefits_summary": ta_tr.benefits_summary,
                "application_process": ta_tr.application_process,
                "review_status": ta_tr.review_status,
                "reviewed_at": ta_tr.reviewed_at,
            }
            if ta_tr
            else None
        ),
        "match_score": match_score,
        "match_reasons": match_reasons or [],
    }


def serialize_scheme_detail(s: Scheme, related: List[Scheme]) -> dict:
    base = serialize_scheme_summary(s)
    base.update(
        {
            "age_requirements": s.age_requirements,
            "income_requirements": s.income_requirements,
            "occupation_requirements": s.occupation_requirements,
            "education_requirements": s.education_requirements,
            "other_conditions": s.other_conditions,
            "application_process": s.application_process,
            "application_start_date": s.application_start_date,
            "source_publication_date": s.source_publication_date,
            "current_version": s.current_version,
            "benefit_calc_config": s.benefit_calc_config,
            "sources": [
                {
                    "id": src.id,
                    "source_url": src.source_url,
                    "source_organisation": src.source_organisation,
                    "source_type": src.source_type,
                    "last_checked_date": src.last_checked_date,
                    "last_verified_date": src.last_verified_date,
                    "verification_status": src.verification_status,
                    "link_status": src.link_status,
                    "review_notes": src.review_notes,
                    "is_primary": src.is_primary,
                }
                for src in s.sources
            ],
            "eligibility_rules": [
                {
                    "id": r.id,
                    "rule_key": r.rule_key,
                    "field_name": r.field_name,
                    "operator": r.operator,
                    "expected_value": r.expected_value,
                    "description_en": r.description_en,
                    "description_ta": r.description_ta,
                    "official_rule_reference": r.official_rule_reference,
                    "is_mandatory": r.is_mandatory,
                    "is_verified": r.is_verified,
                }
                for r in s.eligibility_rules
            ],
            "documents": [
                {
                    "id": d.id,
                    "document_name_en": d.document_name_en,
                    "document_name_ta": d.document_name_ta,
                    "why_needed_en": d.why_needed_en,
                    "why_needed_ta": d.why_needed_ta,
                    "is_required": d.is_required,
                    "accepted_formats": d.accepted_formats,
                    "instructions_en": d.instructions_en,
                    "instructions_ta": d.instructions_ta,
                }
                for d in s.documents
            ],
            "faqs": [
                {
                    "id": f.id,
                    "question_en": f.question_en,
                    "question_ta": f.question_ta,
                    "answer_en": f.answer_en,
                    "answer_ta": f.answer_ta,
                }
                for f in sorted(s.faqs, key=lambda x: x.display_order)
            ],
            "updates": [
                {
                    "id": u.id,
                    "scheme_id": s.id,
                    "scheme_title": s.short_title,
                    "department_name": s.department.name_en if s.department else "",
                    "title_en": u.title_en,
                    "title_ta": u.title_ta,
                    "summary_en": u.summary_en,
                    "summary_ta": u.summary_ta,
                    "source_url": u.source_url,
                    "published_date": u.published_date,
                    "verified_date": u.verified_date,
                    "is_verified": u.is_verified,
                }
                for u in sorted(s.updates, key=lambda x: x.published_date, reverse=True)
                if u.is_verified
            ],
            "related_schemes": [serialize_scheme_summary(r) for r in related],
            "disclaimer": DISCLAIMER_EN,
        }
    )
    return base
