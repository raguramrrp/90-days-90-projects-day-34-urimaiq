from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.schemes import Scheme, SchemeEligibilityRule

OUTCOME_LABELS = {
    "appears_eligible": (
        "Appears eligible based on provided information",
        "வழங்கப்பட்ட தகவலின் அடிப்படையில் தகுதியுள்ளதாகத் தெரிகிறது",
    ),
    "appears_ineligible": (
        "Appears ineligible based on a specific condition",
        "குறிப்பிட்ட நிபந்தனையின் அடிப்படையில் தகுதியற்றதாகத் தெரிகிறது",
    ),
    "more_info_required": (
        "More information required",
        "மேலும் தகவல் தேவை",
    ),
    "cannot_assess": (
        "Cannot assess due to missing or outdated scheme information",
        "முழுமையற்ற அல்லது பழைய திட்டத் தகவல் காரணமாக மதிப்பிட இயலவில்லை",
    ),
}

QUESTION_CATALOG: Dict[str, Dict[str, Any]] = {
    "state": {
        "field": "state",
        "type": "select",
        "label_en": "State of Residence",
        "label_ta": "வசிக்கும் மாநிலம்",
        "options": [
            {"value": "Tamil Nadu", "label_en": "Tamil Nadu", "label_ta": "தமிழ்நாடு"},
            {"value": "Other State", "label_en": "Other State / UT", "label_ta": "பிற மாநிலம்"},
        ],
        "help_en": "Used to match state-specific and central schemes.",
        "help_ta": "மாநில மற்றும் மத்திய அரசுத் திட்டங்களைப் பொருத்த உதவுகிறது.",
    },
    "district": {
        "field": "district",
        "type": "select",
        "label_en": "District (for local / Tamil Nadu guidance)",
        "label_ta": "மாவட்டம் (தமிழ்நாடு வழிகாட்டுதலுக்கு)",
        "options": [
            {"value": "Chennai", "label_en": "Chennai", "label_ta": "சென்னை"},
            {"value": "Coimbatore", "label_en": "Coimbatore", "label_ta": "கோயம்புத்தூர்"},
            {"value": "Madurai", "label_en": "Madurai", "label_ta": "மதுரை"},
            {"value": "Tiruchirappalli", "label_en": "Tiruchirappalli", "label_ta": "திருச்சிராப்பள்ளி"},
            {"value": "Tirunelveli", "label_en": "Tirunelveli", "label_ta": "திருநெல்வேலி"},
            {"value": "Salem", "label_en": "Salem", "label_ta": "சேலம்"},
            {"value": "Vellore", "label_en": "Vellore", "label_ta": "வேலூர்"},
            {"value": "Other District", "label_en": "Other District in Tamil Nadu / India", "label_ta": "பிற மாவட்டம்"},
        ],
        "help_en": "Optional; helps tailor district-level office instructions.",
        "help_ta": "விருப்பத் தேர்வு; மாவட்ட அலுவலக வழிகாட்டுதலுக்கு உதவும்.",
    },
    "residence_type": {
        "field": "residence_type",
        "type": "select",
        "label_en": "Area of Residence",
        "label_ta": "வசிக்கும் பகுதி",
        "options": [
            {"value": "rural", "label_en": "Rural (Village Panchayat)", "label_ta": "ஊரகம் (கிராமப் பஞ்சாயத்து)"},
            {"value": "urban", "label_en": "Urban (Municipality / Corporation)", "label_ta": "நகர்ப்புறம் (நகராட்சி / மாநகராட்சி)"},
        ],
        "help_en": "Distinguishes rural housing schemes from urban housing schemes.",
        "help_ta": "ஊரக மற்றும் நகர்ப்புற வீட்டுவசதி திட்டங்களை வேறுபடுத்த உதவுகிறது.",
    },
    "age": {
        "field": "age",
        "type": "number",
        "label_en": "Age (in years)",
        "label_ta": "வயது (ஆண்டுகளில்)",
        "min": 0,
        "max": 120,
        "help_en": "Many pensions, scholarships, and youth schemes have age thresholds.",
        "help_ta": "ஓய்வூதியம் மற்றும் இளைஞர் திட்டங்களுக்கு வயது வரம்பு உள்ளது.",
    },
    "gender": {
        "field": "gender",
        "type": "select",
        "label_en": "Gender (for targeted student/women welfare schemes)",
        "label_ta": "பாலினம் (மாணவர்/மகளிர் சிறப்புத் திட்டங்களுக்கு)",
        "options": [
            {"value": "female", "label_en": "Female", "label_ta": "பெண்"},
            {"value": "male", "label_en": "Male", "label_ta": "ஆண்"},
            {"value": "other", "label_en": "Transgender / Other", "label_ta": "திருநங்கை / பிற"},
        ],
        "help_en": "Optional; checked only for gender-specific education, maternity, or household schemes.",
        "help_ta": "விருப்பத் தேர்வு; மகளிர் மற்றும் மாணவர் சிறப்புத் திட்டங்களுக்கு மட்டுமே.",
    },
    "occupation": {
        "field": "occupation",
        "type": "select",
        "label_en": "Primary Occupation / Role",
        "label_ta": "முதன்மைத் தொழில் / நிலை",
        "options": [
            {"value": "student", "label_en": "Student", "label_ta": "மாணவர்"},
            {"value": "farmer", "label_en": "Farmer / Cultivator", "label_ta": "விவசாயி"},
            {"value": "artisan", "label_en": "Traditional Artisan / Craftsperson", "label_ta": "கைவினைஞர் / பாரம்பரிய தொழிலாளர்"},
            {"value": "unemployed", "label_en": "Job Seeker / Unemployed Youth", "label_ta": "வேலை தேடுபவர்"},
            {"value": "self_employed", "label_en": "Self-Employed / Entrepreneur / Trader", "label_ta": "சுயதொழில் / தொழில்முனைவோர்"},
            {"value": "salaried", "label_en": "Private / Unorganised Sector Worker", "label_ta": "தனியார் / அமைப்புசாரா தொழிலாளர்"},
            {"value": "homemaker", "label_en": "Homemaker / Head of Household", "label_ta": "இல்லத்தரசி / குடும்பத் தலைவர்"},
            {"value": "retired", "label_en": "Senior Citizen / Retired", "label_ta": "மூத்த குடிமக்கள் / ஓய்வுபெற்றவர்"},
        ],
        "help_en": "Helps determine student, farmer, artisan, and employment scheme eligibility.",
        "help_ta": "மாணவர், விவசாயி, கைவினைஞர் மற்றும் வேலைவாய்ப்புத் திட்டங்களை மதிப்பிட உதவுகிறது.",
    },
    "education_level": {
        "field": "education_level",
        "type": "select",
        "label_en": "Highest Completed or Current Education Level",
        "label_ta": "தற்போதைய அல்லது முடித்த கல்வித் தகுதி",
        "options": [
            {"value": "below_8th", "label_en": "Below 8th Standard", "label_ta": "8-ம் வகுப்பிற்கு கீழ்"},
            {"value": "8th_to_10th", "label_en": "8th to 10th Standard Pass", "label_ta": "8 முதல் 10-ம் வகுப்பு தேர்ச்சி"},
            {"value": "12th_pass", "label_en": "12th Standard / Higher Secondary", "label_ta": "12-ம் வகுப்பு தேர்ச்சி"},
            {"value": "diploma_iti", "label_en": "ITI / Polytechnic Diploma", "label_ta": "ஐடிஐ / டிப்ளோமா"},
            {"value": "undergraduate", "label_en": "Undergraduate Degree (BA/BSc/BCom/BE/BTech)", "label_ta": "இளங்கலை பட்டப்படிப்பு"},
            {"value": "postgraduate", "label_en": "Postgraduate / Doctoral", "label_ta": "முதுகலை / ஆராய்ச்சிப் படிப்பு"},
        ],
        "help_en": "Used for scholarships, youth self-employment (8th pass+), and first-gen entrepreneur schemes.",
        "help_ta": "கல்வி உதவித்தொகை மற்றும் தொழில்முனைவோர் திட்டத் தகுதியை அறிய உதவுகிறது.",
    },
    "school_type": {
        "field": "school_type",
        "type": "select",
        "label_en": "Schooling Background (Classes 6 to 12, for TN Higher Education Support)",
        "label_ta": "பள்ளிப் படிப்பு (6–12 வகுப்புகள், உயர்கல்வி உதவித்தொகைக்கு)",
        "depends_on": {"field": "occupation", "value": "student"},
        "options": [
            {"value": "tn_govt", "label_en": "Tamil Nadu Government School", "label_ta": "தமிழ்நாடு அரசுப் பள்ளி"},
            {"value": "tn_aided_tamil", "label_en": "TN Govt-Aided School (Tamil Medium)", "label_ta": "அரசு உதவிபெறும் பள்ளி (தமிழ் வழி)"},
            {"value": "private_other", "label_en": "Private / CBSE / Other School", "label_ta": "தனியார் / பிற பள்ளி"},
        ],
        "help_en": "Checks Tamil Nadu higher education monthly assurance eligibility.",
        "help_ta": "தமிழ்நாடு உயர்கல்வி மாதாந்திர உதவித்தொகை தகுதியைச் சரிபார்க்க உதவுகிறது.",
    },
    "employment_status": {
        "field": "employment_status",
        "type": "select",
        "label_en": "Current Employment / Tax Status",
        "label_ta": "தற்போதைய வேலை / வருமான வரி நிலை",
        "options": [
            {"value": "not_taxpayer", "label_en": "Non-Taxpayer / Informal / Student / Homemaker", "label_ta": "வருமான வரி செலுத்தாதவர் / மாணவர்"},
            {"value": "self_employed_msme", "label_en": "Small Business / Micro-Enterprise", "label_ta": "சிறு வணிகம் / சுயதொழில்"},
            {"value": "private_salaried", "label_en": "Private Sector Salaried", "label_ta": "தனியார் துறை ஊழியர்"},
            {"value": "govt_employee", "label_en": "Regular Government / PSU Employee or Pensioner", "label_ta": "நிரந்தர அரசு / பொதுத்துறை ஊழியர்"},
        ],
        "help_en": "Several welfare schemes exclude regular government employees or income tax payers.",
        "help_ta": "சில நலத்திட்டங்கள் நிரந்தர அரசு ஊழியர்கள் மற்றும் வருமான வரி செலுத்துவோருக்குப் பொருந்தாது.",
    },
    "annual_income": {
        "field": "annual_income",
        "type": "number",
        "label_en": "Approximate Annual Household Income (₹)",
        "label_ta": "ஆண்டு குடும்ப வருமானம் (₹)",
        "min": 0,
        "help_en": "Used only to compare against published scheme income caps.",
        "help_ta": "அரசுத் திட்ட வருமான வரம்புகளுடன் ஒப்பிட மட்டுமே பயன்படுத்தப்படும்.",
    },
    "is_bpl_or_priority": {
        "field": "is_bpl_or_priority",
        "type": "boolean",
        "label_en": "Does your household hold a Priority / BPL / Antyodaya Ration Card?",
        "label_ta": "உங்கள் குடும்பத்தில் முன்னுரிமை (PHH) / வறுமைக் கோட்டுக்கு கீழ் (BPL) அட்டை உள்ளதா?",
        "help_en": "Required for BPL old-age pension and priority social security schemes.",
        "help_ta": "முதியோர் ஓய்வூதியம் மற்றும் சமூக பாதுகாப்புத் திட்டங்களைச் சரிபார்க்க உதவும்.",
    },
    "is_farmer": {
        "field": "is_farmer",
        "type": "boolean",
        "label_en": "Does your family cultivate or hold agricultural land?",
        "label_ta": "உங்கள் குடும்பம் விவசாய நிலம் சாகுபடி செய்கிறதா?",
        "help_en": "Required for farmer income-support and crop insurance schemes.",
        "help_ta": "விவசாயி நிதி உதவி மற்றும் பயிர் காப்பீட்டுத் திட்டங்களைச் சரிபார்க்கத் தேவை.",
    },
    "is_first_gen_entrepreneur": {
        "field": "is_first_gen_entrepreneur",
        "type": "boolean",
        "label_en": "Are you planning to start a new micro or small business / enterprise?",
        "label_ta": "நீங்கள் புதிய சிறு தொழில் அல்லது வணிகம் தொடங்கத் திட்டமிட்டுள்ளீர்களா?",
        "help_en": "Matches youth self-employment subsidies, first-gen entrepreneur grants, and micro-credit.",
        "help_ta": "தொழில்முனைவோர் மானியம் மற்றும் பிணையில்லா கடன் திட்டங்களைக் கண்டறிய உதவும்.",
    },
    "has_girl_child_under_10": {
        "field": "has_girl_child_under_10",
        "type": "boolean",
        "label_en": "Are you a parent or guardian of a girl child under 10 years old?",
        "label_ta": "10 வயதுக்குட்பட்ட பெண் குழந்தையின் பெற்றோர் அல்லது பாதுகாவலரா?",
        "help_en": "Matches girl child long-term education and savings schemes.",
        "help_ta": "பெண் குழந்தை சேமிப்புத் திட்டத் தகுதியைச் சரிபார்க்க உதவுகிறது.",
    },
    "is_expectant_mother": {
        "field": "is_expectant_mother",
        "type": "boolean",
        "label_en": "Are you assessing maternity or maternal nutrition benefits (pregnant / lactating mother)?",
        "label_ta": "மகப்பேறு ஊட்டச்சத்து மற்றும் நிதி உதவித் திட்டத்தைச் சரிபார்க்கிறீர்களா?",
        "depends_on": {"field": "gender", "value": "female"},
        "help_en": "Matches Tamil Nadu maternal nutrition and financial assistance schemes.",
        "help_ta": "மகப்பேறு ஊட்டச்சத்து மற்றும் நிதி உதவித் திட்டத்தைச் சரிபார்க்க உதவும்.",
    },
    "has_disability": {
        "field": "has_disability",
        "type": "boolean",
        "label_en": "Voluntary: Are you assessing disability-support eligibility?",
        "label_ta": "விருப்பத் தேர்வு: மாற்றுத்திறனாளி நலத் திட்ட தகுதியைச் சரிபார்க்கிறீர்களா?",
        "help_en": "Only asked when relevant to disability welfare schemes.",
        "help_ta": "மாற்றுத்திறனாளி நலத் திட்டங்களுக்கு மட்டுமே கேட்கப்படும்.",
    },
    "disability_percentage": {
        "field": "disability_percentage",
        "type": "number",
        "label_en": "Certified Disability Percentage (%) (if applicable)",
        "label_ta": "சான்றளிக்கப்பட்ட மாற்றுத்திறன் சதவீதம் (%)",
        "min": 0,
        "max": 100,
        "depends_on": {"field": "has_disability", "value": True},
        "help_en": "Benchmark disability thresholds (e.g., 40%+) are verified via UDID.",
        "help_ta": "UDID சான்றிதழின் அடிப்படையில் 40% அல்லது அதற்கு மேல் உள்ளதா எனச் சரிபார்க்கப்படும்.",
    },
}


def get_dynamic_questions(db: Session, scheme_ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
    q = db.query(Scheme).filter(
        Scheme.is_deleted.is_(False),
        Scheme.is_published.is_(True),
        Scheme.verification_status == "verified",
    )
    if scheme_ids:
        q = q.filter(Scheme.id.in_(scheme_ids))
    schemes = q.options(joinedload(Scheme.eligibility_rules)).all()

    needed_fields = []
    seen = set()
    priority = [
        "state",
        "district",
        "residence_type",
        "age",
        "gender",
        "occupation",
        "education_level",
        "school_type",
        "employment_status",
        "annual_income",
        "is_bpl_or_priority",
        "is_farmer",
        "is_first_gen_entrepreneur",
        "has_girl_child_under_10",
        "is_expectant_mother",
        "has_disability",
        "disability_percentage",
    ]
    rule_fields = {
        rule.field_name
        for s in schemes
        for rule in s.eligibility_rules
        if rule.is_verified
    }
    # Always include district when assessing across catalog (for local guidance)
    if not scheme_ids:
        rule_fields.add("district")

    for f in priority:
        if f in rule_fields and f in QUESTION_CATALOG and f not in seen:
            needed_fields.append(QUESTION_CATALOG[f])
            seen.add(f)
    for f in sorted(rule_fields):
        if f in QUESTION_CATALOG and f not in seen:
            needed_fields.append(QUESTION_CATALOG[f])
            seen.add(f)
    return needed_fields


def _evaluate_rule(rule: SchemeEligibilityRule, answers: Dict[str, Any]) -> str:
    """Return 'satisfied', 'unsatisfied', or 'missing'."""
    val = answers.get(rule.field_name, None)
    if val is None or val == "":
        return "missing"

    expected = rule.expected_value.get("value")
    op = rule.operator

    try:
        if op == "bool_true":
            b_val = val if isinstance(val, bool) else str(val).lower() in ("true", "1", "yes")
            return "satisfied" if b_val is True else "unsatisfied"
        if op == "eq":
            if isinstance(val, str) and isinstance(expected, str):
                return "satisfied" if val.strip().lower() == expected.strip().lower() else "unsatisfied"
            return "satisfied" if val == expected else "unsatisfied"
        if op == "neq":
            if isinstance(val, str) and isinstance(expected, str):
                return "satisfied" if val.strip().lower() != expected.strip().lower() else "unsatisfied"
            return "satisfied" if val != expected else "unsatisfied"
        if op == "gte":
            return "satisfied" if float(val) >= float(expected) else "unsatisfied"
        if op == "lte":
            return "satisfied" if float(val) <= float(expected) else "unsatisfied"
        if op == "in":
            opts = [str(x).lower() for x in (expected if isinstance(expected, list) else [expected])]
            return "satisfied" if str(val).strip().lower() in opts else "unsatisfied"
        if op == "not_in":
            opts = [str(x).lower() for x in (expected if isinstance(expected, list) else [expected])]
            return "satisfied" if str(val).strip().lower() not in opts else "unsatisfied"
        if op == "contains":
            return "satisfied" if str(expected).lower() in str(val).lower() else "unsatisfied"
    except (ValueError, TypeError):
        return "missing"
    return "missing"


def evaluate_schemes(
    db: Session,
    answers: Dict[str, Any],
    scheme_ids: Optional[List[int]] = None,
) -> List[Dict[str, Any]]:
    q = db.query(Scheme).filter(
        Scheme.is_deleted.is_(False),
        Scheme.is_published.is_(True),
    )
    if scheme_ids:
        q = q.filter(Scheme.id.in_(scheme_ids))
    else:
        q = q.filter(Scheme.verification_status == "verified")

    schemes = q.options(
        joinedload(Scheme.department),
        joinedload(Scheme.eligibility_rules),
        joinedload(Scheme.translations),
    ).all()

    results: List[Dict[str, Any]] = []
    stale_cutoff = date.today() - timedelta(days=540)

    for s in schemes:
        ta_title = next(
            (t.short_title for t in s.translations if t.language_code == "ta" and t.review_status == "verified"),
            "",
        )
        dept_name = s.department.name_en if s.department else ""

        verified_rules = [r for r in s.eligibility_rules if r.is_verified]
        is_outdated = (
            s.scheme_status in ("expired", "archived")
            or s.verification_status != "verified"
            or (s.last_verified_date is not None and s.last_verified_date < stale_cutoff)
        )

        if is_outdated or not verified_rules:
            outcome = "cannot_assess"
            label_en, label_ta = OUTCOME_LABELS[outcome]
            results.append(
                {
                    "scheme_id": s.id,
                    "scheme_title": s.short_title,
                    "scheme_title_ta": ta_title,
                    "scheme_slug": s.slug,
                    "department_name": dept_name,
                    "official_information_url": s.official_information_url,
                    "last_verified_date": s.last_verified_date,
                    "outcome": outcome,
                    "outcome_label_en": label_en,
                    "outcome_label_ta": label_ta,
                    "satisfied_conditions": [],
                    "unsatisfied_conditions": [],
                    "missing_information": [
                        {
                            "field": "scheme_verification",
                            "description_en": "Verified structured rules or current scheme status are unavailable for automated assessment.",
                            "description_ta": "மதிப்பீட்டிற்குத் தேவையான சரிபார்க்கப்பட்ட விதிகள் அல்லது நடப்பு நிலை கிடைக்கவில்லை.",
                        }
                    ],
                    "supporting_rules": [],
                    "verify_before_applying": [
                        f"Check current scheme guidelines directly on {s.official_information_url}."
                    ],
                    "score": 0.0,
                }
            )
            continue

        satisfied: List[Dict[str, str]] = []
        unsatisfied: List[Dict[str, str]] = []
        missing: List[Dict[str, str]] = []
        supporting: List[Dict[str, str]] = []

        for rule in verified_rules:
            # Skip disability_percentage rule check when user explicitly indicated has_disability=False
            if rule.field_name == "disability_percentage" and answers.get("has_disability") is False:
                continue

            status = _evaluate_rule(rule, answers)
            supporting.append(
                {
                    "rule_key": rule.rule_key,
                    "reference": rule.official_rule_reference or s.official_information_url,
                    "description_en": rule.description_en,
                    "description_ta": rule.description_ta or rule.description_en,
                }
            )
            item = {
                "field": rule.field_name,
                "description_en": rule.description_en,
                "description_ta": rule.description_ta or rule.description_en,
            }
            if status == "satisfied":
                satisfied.append(item)
            elif status == "unsatisfied":
                if rule.is_mandatory:
                    unsatisfied.append(item)
            else:
                q_meta = QUESTION_CATALOG.get(rule.field_name, {})
                missing.append(
                    {
                        "field": rule.field_name,
                        "description_en": q_meta.get("label_en", rule.field_name),
                        "description_ta": q_meta.get("label_ta", rule.field_name),
                    }
                )

        if unsatisfied:
            outcome = "appears_ineligible"
        elif missing:
            outcome = "more_info_required"
        else:
            outcome = "appears_eligible"

        label_en, label_ta = OUTCOME_LABELS[outcome]
        total_checked = max(1, len(satisfied) + len(unsatisfied) + len(missing))
        score = round(len(satisfied) / total_checked, 4)
        if unsatisfied:
            score = round(score * 0.25, 4)

        verify_list = [
            f"Confirm latest income, land, and category notifications at {s.official_information_url}.",
            "Keep original certificates ready; final eligibility is determined only by the sanctioning authority.",
        ]
        if s.other_conditions:
            verify_list.append(f"Additional published condition to verify: {s.other_conditions}")

        results.append(
            {
                "scheme_id": s.id,
                "scheme_title": s.short_title,
                "scheme_title_ta": ta_title,
                "scheme_slug": s.slug,
                "department_name": dept_name,
                "official_information_url": s.official_information_url,
                "last_verified_date": s.last_verified_date,
                "outcome": outcome,
                "outcome_label_en": label_en,
                "outcome_label_ta": label_ta,
                "satisfied_conditions": satisfied,
                "unsatisfied_conditions": unsatisfied,
                "missing_information": missing,
                "supporting_rules": supporting,
                "verify_before_applying": verify_list,
                "score": score,
            }
        )

    order = {
        "appears_eligible": 0,
        "more_info_required": 1,
        "appears_ineligible": 2,
        "cannot_assess": 3,
    }
    results.sort(key=lambda r: (order.get(r["outcome"], 9), -r["score"]))
    return results
