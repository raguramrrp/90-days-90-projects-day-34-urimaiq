from __future__ import annotations

from typing import Dict, List, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session, joinedload

from app.models.auth import User, UserProfile
from app.models.citizen import Recommendation, SavedScheme, SearchLog
from app.models.schemes import Scheme


def generate_recommendations_for_user(
    db: Session,
    user: User,
    limit: int = 8,
) -> List[Dict]:
    """Rank verified schemes using user profile, interests, search intent, and saved schemes.

    Respects user consent (`consent_personalization`) and dismissed recommendations.
    Never infers protected characteristics or invents recommendations.
    """
    profile: Optional[UserProfile] = (
        db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    )
    if profile and not profile.consent_personalization:
        return []

    dismissed_ids = {
        r.scheme_id
        for r in db.query(Recommendation)
        .filter(Recommendation.user_id == user.id, Recommendation.is_dismissed.is_(True))
        .all()
    }

    schemes = (
        db.query(Scheme)
        .filter(
            Scheme.is_deleted.is_(False),
            Scheme.is_published.is_(True),
            Scheme.verification_status == "verified",
            Scheme.scheme_status == "active",
        )
        .options(
            joinedload(Scheme.category),
            joinedload(Scheme.department),
            joinedload(Scheme.translations),
            joinedload(Scheme.eligibility_rules),
        )
        .all()
    )
    if not schemes:
        return []

    saved_cat_ids = {
        s.category_id
        for sv in db.query(SavedScheme).filter(SavedScheme.user_id == user.id).all()
        for s in schemes
        if s.id == sv.scheme_id
    }
    recent_queries = [
        log.query_text
        for log in db.query(SearchLog)
        .filter(SearchLog.user_id == user.id)
        .order_by(SearchLog.created_at.desc())
        .limit(5)
        .all()
    ]

    # Build explicit user signal text only from user-provided profile & search history
    profile_parts: List[str] = []
    if profile:
        if profile.state:
            profile_parts.append(profile.state)
        if profile.occupation:
            profile_parts.append(profile.occupation)
        if profile.education_level:
            profile_parts.append(profile.education_level)
        if profile.residence_type:
            profile_parts.append(profile.residence_type)
        if profile.is_farmer:
            profile_parts.append("farmer agriculture kisan")
        if profile.has_disability:
            profile_parts.append("disability differently abled pension")
        if profile.interests:
            profile_parts.extend([str(i) for i in profile.interests])
    profile_parts.extend(recent_queries)
    user_query_text = " ".join(profile_parts).strip()

    if not user_query_text and not saved_cat_ids and (not profile or profile.age is None):
        return []

    corpus = [
        " ".join(
            [
                s.short_title,
                s.description,
                s.eligibility_summary,
                s.occupation_requirements or "",
                s.category.name_en if s.category else "",
                s.state_applicability,
                " ".join(s.beneficiary_groups or []),
            ]
        )
        for s in schemes
    ]

    vec = TfidfVectorizer(stop_words="english")
    if user_query_text:
        mat = vec.fit_transform(corpus + [user_query_text])
        sims = cosine_similarity(mat[:-1], mat[-1:]).ravel()
    else:
        sims = [0.0] * len(schemes)

    ranked: List[Dict] = []
    for idx, scheme in enumerate(schemes):
        if scheme.id in dismissed_ids:
            continue

        matched_factors: List[str] = []
        missing_confirmations: List[str] = []
        score = float(sims[idx]) * 0.55

        if profile:
            if profile.state and (
                profile.state.lower() in scheme.state_applicability.lower()
                or "all india" in scheme.state_applicability.lower()
            ):
                score += 0.15
                matched_factors.append("location")

            if profile.occupation:
                occ_hay = " ".join(
                    [
                        scheme.occupation_requirements or "",
                        scheme.eligibility_summary,
                        " ".join(scheme.beneficiary_groups or []),
                    ]
                ).lower()
                if profile.occupation.lower() in occ_hay:
                    score += 0.25
                    matched_factors.append("occupation")

            if profile.interests and scheme.category:
                int_lowers = [i.lower() for i in profile.interests]
                if scheme.category.slug.lower() in int_lowers or scheme.category.name_en.lower() in int_lowers:
                    score += 0.25
                    matched_factors.append("selected interests")

            if profile.is_farmer and scheme.category and scheme.category.slug == "agriculture-farmers":
                score += 0.30
                matched_factors.append("farmer status")

            if profile.has_disability and scheme.category and scheme.category.slug == "disability-support":
                score += 0.30
                matched_factors.append("disability support preference")

            # Check age / income rule exclusions gently without using protected bias
            excluded = False
            for rule in scheme.eligibility_rules:
                if rule.field_name == "age" and profile.age is not None:
                    exp = float(rule.expected_value.get("value", 0))
                    if rule.operator == "gte" and profile.age < exp:
                        excluded = True
                    elif rule.operator == "lte" and profile.age > exp:
                        excluded = True
                    else:
                        score += 0.08
                        matched_factors.append("age range")
                elif rule.field_name == "annual_income":
                    if profile.annual_income is None:
                        missing_confirmations.append("income eligibility")
                    else:
                        exp = float(rule.expected_value.get("value", 0))
                        if rule.operator == "lte" and profile.annual_income > exp:
                            excluded = True
                        else:
                            score += 0.10
                            matched_factors.append("income criteria")
                elif rule.field_name == "gender" and profile.gender is not None:
                    exp = str(rule.expected_value.get("value", "")).lower()
                    if rule.operator == "eq" and profile.gender.lower() != exp:
                        excluded = True

            if excluded:
                continue

        if scheme.category_id in saved_cat_ids:
            score += 0.15
            matched_factors.append("saved schemes")

        if recent_queries and float(sims[idx]) >= 0.15:
            matched_factors.append("search intent")

        # Only surface genuinely relevant recommendations
        unique_factors = list(dict.fromkeys(matched_factors))
        if score < 0.22 and not unique_factors:
            continue

        factor_text_en = ", ".join(unique_factors) if unique_factors else "your saved profile"
        explanation_en = f"This scheme appears relevant because your {factor_text_en} match the published beneficiary criteria."
        if missing_confirmations:
            explanation_en += f" Your {' and '.join(missing_confirmations)} still needs confirmation."

        explanation_ta = (
            f"உங்கள் சுயவிவரம் ({factor_text_en}) இத்திட்டத்தின் வெளியிடப்பட்ட நிபந்தனைகளுடன் பொருந்துவதால் இத்திட்டம் பரிந்துரைக்கப்படுகிறது."
        )
        if missing_confirmations:
            explanation_ta += " வருமானம் போன்ற கூடுதல் தகுதி விவரங்களை உறுதிப்படுத்தவும்."

        rec = (
            db.query(Recommendation)
            .filter(Recommendation.user_id == user.id, Recommendation.scheme_id == scheme.id)
            .first()
        )
        if rec:
            rec.relevance_score = round(min(1.0, score), 4)
            rec.explanation_en = explanation_en
            rec.explanation_ta = explanation_ta
            rec.matched_factors = unique_factors
        else:
            rec = Recommendation(
                user_id=user.id,
                scheme_id=scheme.id,
                relevance_score=round(min(1.0, score), 4),
                explanation_en=explanation_en,
                explanation_ta=explanation_ta,
                matched_factors=unique_factors,
            )
            db.add(rec)

        ranked.append(
            {
                "scheme": scheme,
                "relevance_score": round(min(1.0, score), 4),
                "explanation_en": explanation_en,
                "explanation_ta": explanation_ta,
                "matched_factors": unique_factors,
            }
        )

    db.flush()
    ranked.sort(key=lambda x: x["relevance_score"], reverse=True)
    return ranked[:limit]
