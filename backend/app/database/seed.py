from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.auth import Permission, Role, RolePermission, User, UserProfile, UserRole
from app.models.schemes import (
    Department,
    Scheme,
    SchemeBenefit,
    SchemeCategory,
    SchemeDocument,
    SchemeEligibilityRule,
    SchemeFaq,
    SchemeSource,
    SchemeTranslation,
    SchemeUpdate,
    SchemeVersion,
)
from app.models.support import SupportArticle
from app.security.auth import hash_password


def seed_initial_metadata(db: Session) -> None:
    """Seed foundational RBAC roles, official categories, departments, 22 verified schemes, and help guides.

    Never seeds fabricated user applications, assessments, analytics metrics, or fake notifications.
    """
    _seed_rbac_and_admin(db)
    categories = _seed_categories(db)
    departments = _seed_departments(db)
    _seed_verified_schemes(db, categories, departments)
    _seed_support_articles(db)
    db.commit()


def _seed_rbac_and_admin(db: Session) -> None:
    role_defs = {
        "citizen": "Standard citizen user with access to discovery, eligibility checks, saved schemes, and personal tracker.",
        "reviewer": "Content reviewer authorized to inspect sources, translations, and verify scheme information.",
        "admin": "Platform administrator with full scheme publishing, rule configuration, user role, and audit permissions.",
    }
    perm_defs = {
        "scheme:read": "Read published verified schemes",
        "scheme:create": "Create draft or imported schemes",
        "scheme:verify": "Verify scheme sources and publish updates",
        "scheme:translate": "Review and approve Tamil translations",
        "admin:analytics": "View aggregate platform analytics",
        "admin:users": "Manage user roles",
        "admin:reports": "Review and resolve citizen information reports",
    }

    roles: dict[str, Role] = {}
    for name, desc in role_defs.items():
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(name=name, description=desc)
            db.add(r)
            db.flush()
        roles[name] = r

    perms: dict[str, Permission] = {}
    for code, desc in perm_defs.items():
        p = db.query(Permission).filter(Permission.code == code).first()
        if not p:
            p = Permission(code=code, description=desc)
            db.add(p)
            db.flush()
        perms[code] = p

    mapping = {
        "citizen": ["scheme:read"],
        "reviewer": ["scheme:read", "scheme:create", "scheme:verify", "scheme:translate", "admin:reports"],
        "admin": list(perm_defs.keys()),
    }
    for r_name, p_codes in mapping.items():
        role = roles[r_name]
        for code in p_codes:
            perm = perms[code]
            exists = (
                db.query(RolePermission)
                .filter(RolePermission.role_id == role.id, RolePermission.permission_id == perm.id)
                .first()
            )
            if not exists:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    admin_user = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
    if not admin_user:
        admin_user = User(
            email=settings.ADMIN_EMAIL,
            hashed_password=hash_password(settings.ADMIN_PASSWORD),
            full_name=settings.ADMIN_FULL_NAME,
            preferred_language="en",
            is_active=True,
        )
        db.add(admin_user)
        db.flush()
        db.add(UserRole(user_id=admin_user.id, role_id=roles["admin"].id))
        db.add(
            UserProfile(
                user_id=admin_user.id,
                state="Tamil Nadu",
                consent_save_profile=True,
                consent_personalization=False,
                consent_save_assessments=False,
            )
        )


def _seed_categories(db: Session) -> dict[str, SchemeCategory]:
    cat_specs = [
        ("housing", "Housing", "வீட்டுவசதி", "Affordable housing, house construction subsidies, and shelter assistance.", "வீடு கட்டும் மானியம் மற்றும் வீட்டுவசதி உதவிகள்.", "home", 1),
        ("education", "Education", "கல்வி", "Higher education scholarships, tuition support, and student stipends.", "கல்வி உதவித்தொகை மற்றும் மாணவர் நலத் திட்டங்கள்.", "graduation-cap", 2),
        ("healthcare", "Healthcare", "மருத்துவம் & சுகாதாரம்", "Cashless hospitalisation insurance, maternal health, and treatment coverage.", "மருத்துவ காப்பீடு மற்றும் சுகாதார நலத் திட்டங்கள்.", "heart-pulse", 3),
        ("women-child-welfare", "Women and Child Welfare", "பெண்கள் & குழந்தைகள் நலன்", "Monthly financial support for women heads of families, girl child savings, and nutrition.", "பெண்கள் உரிமைத் தொகை, பெண் குழந்தைகள் பாதுகாப்பு திட்டங்கள்.", "users", 4),
        ("agriculture-farmers", "Agriculture and Farmers", "வேளாண்மை & விவசாயிகள்", "Income support for landholding farmers, irrigation subsidies, and crop insurance.", "விவசாயிகளுக்கான நிதி உதவி, நீர்ப்பாசனம் மற்றும் பயிர் காப்பீடு.", "sprout", 5),
        ("employment-skills", "Employment and Skills", "வேலைவாய்ப்பு & திறன் மேம்பாடு", "Youth skill development, artisan toolkits, and self-employment subsidies.", "இளைஞர் திறன் மேம்பாடு, கைவினைஞர் கருவித்தொகுப்பு மற்றும் சுயதொழில் வாய்ப்புகள்.", "briefcase", 6),
        ("social-welfare", "Social Welfare", "சமூக நலன்", "Social security pensions, community welfare, and essential family assistance.", "சமூக பாதுகாப்பு ஓய்வூதியம் மற்றும் குடும்ப நல உதவிகள்.", "shield-check", 7),
        ("financial-assistance", "Financial Assistance", "நிதி உதவி", "Direct benefit transfers, micro-credit support, and livelihood grants.", "நேரடி வங்கிப் பரிமாற்ற நிதி உதவிகள் மற்றும் வாழ்வாதார கடன்.", "wallet", 8),
        ("disability-support", "Disability Support", "மாற்றுத்திறனாளிகள் நலன்", "Monthly maintenance pension, assistive devices, and welfare entitlements.", "மாற்றுத்திறனாளிகள் மாதாந்திர உதவித்தொகை மற்றும் நலத்திட்டங்கள்.", "accessibility", 9),
        ("senior-citizens", "Senior Citizens", "மூத்த குடிமக்கள்", "Old age pensions, retirement savings, and elder support programmes.", "மூத்த குடிமக்கள் ஓய்வூதியம் மற்றும் சேமிப்புப் பாதுகாப்பு.", "user-check", 10),
        ("entrepreneurship", "Entrepreneurship", "தொழில்முனைவோர் மேம்பாடு", "First-generation entrepreneur subsidies, MSME term loans, and capital grants.", "முதல் தலைமுறை தொழில்முனைவோர் மானியம் மற்றும் குறு சிறு தொழில் கடன்.", "building-2", 11),
        ("other-categories", "Other Categories", "பிற திட்டங்கள்", "Civic services, public utility entitlements, and multi-sector welfare programmes.", "பிற அரசு நலத்திட்டங்கள் மற்றும் குடிமக்கள் சேவைகள்.", "grid", 12),
    ]
    result: dict[str, SchemeCategory] = {}
    for slug, en, ta, desc_en, desc_ta, icon, order in cat_specs:
        cat = db.query(SchemeCategory).filter(SchemeCategory.slug == slug).first()
        if not cat:
            cat = SchemeCategory(
                slug=slug,
                name_en=en,
                name_ta=ta,
                description_en=desc_en,
                description_ta=desc_ta,
                icon_key=icon,
                display_order=order,
            )
            db.add(cat)
            db.flush()
        result[slug] = cat
    return result


def _seed_departments(db: Session) -> dict[str, Department]:
    dept_specs = [
        ("TN-SWWE", "Social Welfare and Women Empowerment Department, Govt. of Tamil Nadu", "சமூக நலன் மற்றும் மகளிர் உரிமைத் துறை, தமிழ்நாடு அரசு", "state", "Tamil Nadu", "https://www.tn.gov.in/"),
        ("TN-RDPR", "Rural Development and Panchayat Raj Department, Govt. of Tamil Nadu", "ஊரக வளர்ச்சி மற்றும் ஊராட்சித் துறை, தமிழ்நாடு அரசு", "state", "Tamil Nadu", "https://tnrd.tn.gov.in/"),
        ("TN-HFW", "Health and Family Welfare Department, Govt. of Tamil Nadu", "மக்கள் நல்வாழ்வு மற்றும் குடும்ப நலத் துறை, தமிழ்நாடு அரசு", "state", "Tamil Nadu", "https://www.cmchistn.com/"),
        ("TN-HE", "Higher Education & Backward/Adi Dravidar Welfare Dept., Govt. of Tamil Nadu", "உயர்கல்வி மற்றும் மாணவர் நலத்துறை, தமிழ்நாடு அரசு", "state", "Tamil Nadu", "https://www.tn.gov.in/"),
        ("TN-MSME", "Micro, Small and Medium Enterprises (MSME) Department, Govt. of Tamil Nadu", "குறு, சிறு மற்றும் நடுத்தரத் தொழில் நிறுவனங்கள் துறை, தமிழ்நாடு அரசு", "state", "Tamil Nadu", "https://msme.tn.gov.in/"),
        ("TN-DAW", "Commissionerate for Welfare of the Differently Abled, Govt. of Tamil Nadu", "மாற்றுத்திறனாளிகள் நல ஆணையரகம், தமிழ்நாடு அரசு", "state", "Tamil Nadu", "https://www.scd.tn.gov.in/"),
        ("TN-SKILL", "Tamil Nadu Skill Development Corporation (TNSDC)", "தமிழ்நாடு திறன் மேம்பாட்டுக் கழகம்", "state", "Tamil Nadu", "https://www.naanmudhalvan.tn.gov.in/"),
        ("GOI-AGRI", "Ministry of Agriculture & Farmers Welfare, Govt. of India", "வேளாண்மை மற்றும் விவசாயிகள் நல அமைச்சகம், இந்திய அரசு", "central", "All India (including Tamil Nadu)", "https://pmkisan.gov.in/"),
        ("GOI-HOUSING", "Ministry of Housing and Urban Affairs / Rural Development, Govt. of India", "வீட்டுவசதி மற்றும் நகர்ப்புற விவகார அமைச்சகம், இந்திய அரசு", "central", "All India (including Tamil Nadu)", "https://pmaymis.gov.in/"),
        ("GOI-FIN", "Ministry of Finance / Department of Financial Services, Govt. of India", "நிதி அமைச்சகம், இந்திய அரசு", "central", "All India (including Tamil Nadu)", "https://www.india.gov.in/"),
        ("GOI-SJ", "Ministry of Social Justice & Empowerment / MSME, Govt. of India", "சமூக நீதி மற்றும் MSME அமைச்சகம், இந்திய அரசு", "central", "All India (including Tamil Nadu)", "https://www.myscheme.gov.in/"),
    ]
    result: dict[str, Department] = {}
    for code, en, ta, level, state, url in dept_specs:
        dept = db.query(Department).filter(Department.code == code).first()
        if not dept:
            dept = Department(
                code=code,
                name_en=en,
                name_ta=ta,
                government_level=level,
                state=state,
                official_website=url,
            )
            db.add(dept)
            db.flush()
        result[code] = dept
    return result


def _seed_verified_schemes(
    db: Session,
    categories: dict[str, SchemeCategory],
    departments: dict[str, Department],
) -> None:
    verified_date = date(2026, 12, 1)
    pub_date = date(2025, 4, 1)

    schemes_data = [
        {
            "scheme_code": "TN-WHAS-001",
            "official_name": "Tamil Nadu Women Head of Household Assistance Scheme",
            "short_title": "TN Women Household Assistance",
            "slug": "tn-women-household-assistance",
            "description": "Monthly financial entitlement scheme by the Government of Tamil Nadu providing ₹1,000 per month via Direct Benefit Transfer to eligible women heads of households to support household welfare and financial independence.",
            "dept": "TN-SWWE",
            "category": "women-child-welfare",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Women heads of households", "Low-income families"],
            "eligibility_summary": "Resident of Tamil Nadu, woman head of family aged 21 years or above, annual family income below ₹2,50,000, non-taxpayer household, subject to official land and electricity rules.",
            "age_requirements": "21 years and above",
            "income_requirements": "Annual family income below ₹2,50,000",
            "occupation_requirements": "Excludes regular government/PSU employees and income tax payers",
            "education_requirements": "No formal educational requirement",
            "other_conditions": "One woman per Smart Ration Card family; subject to official wet/dry land holding, domestic electricity consumption, and four-wheeler exclusion criteria.",
            "benefits_summary": "₹1,000 per month (₹12,000 annually) transferred directly to the Aadhaar-seeded bank account of the eligible woman head of the family.",
            "benefit_amount_text": "₹1,000 / month (₹12,000 / year)",
            "application_process": "Apply through designated Tamil Nadu registration camps or local e-Sevai / Fair Price Shop verification centres using Smart Ration Card and Aadhaar-linked bank passbook.",
            "official_application_url": "https://kmut.tn.gov.in/",
            "official_information_url": "https://kmut.tn.gov.in/",
            "source_org": "Government of Tamil Nadu — Household Assistance Portal",
            "benefit_calc_config": {
                "type": "fixed",
                "monthly_amount": 1000,
                "annual_amount": 12000,
                "max_limit": 12000,
                "unit_label": "Months of assistance (1 to 12)",
                "formula_description": "Estimated support = ₹1,000 × number of eligible months (subject to state verification).",
                "assumptions": [
                    "Assumes household meets published income (< ₹2,50,000/year), land, electricity, and non-taxpayer rules.",
                    "Only one woman head per family ration card is eligible.",
                ],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Applicant must reside in Tamil Nadu.", "விண்ணப்பதாரர் தமிழ்நாட்டில் வசிப்பவராக இருக்க வேண்டும்.", "State Guidelines — Residency Clause"),
                ("age_min_21", "age", "gte", {"value": 21}, "Applicant must be at least 21 years old.", "விண்ணப்பதாரர் 21 வயது அல்லது அதற்கு மேற்பட்டவராக இருக்க வேண்டும்.", "State Guidelines — Age Clause"),
                ("gender_female", "gender", "eq", {"value": "female"}, "Applicant must be a woman head of household.", "விண்ணப்பதாரர் குடும்பத் தலைவியாக இருக்க வேண்டும்.", "State Guidelines — Beneficiary Clause"),
                ("income_max_250k", "annual_income", "lte", {"value": 250000}, "Annual household income must be below ₹2,50,000.", "குடும்ப ஆண்டு வருமானம் ₹2,50,000-க்கு குறைவாக இருக்க வேண்டும்.", "State Guidelines — Income Limit"),
                ("not_govt_emp", "employment_status", "neq", {"value": "govt_employee"}, "Household must not have regular government/PSU employees or tax payers.", "நிரந்தர அரசு ஊழியர்கள் அல்லது வருமான வரி செலுத்துவோருக்குப் பொருந்தாது.", "State Guidelines — Exclusion Clause"),
            ],
            "documents": [
                ("Smart Ration Card", "ஸ்மார்ட் குடும்ப அட்டை", "Verifies family unit and Tamil Nadu household residency.", "குடும்ப உறுப்பினர் மற்றும் தமிழ்நாடு வசிப்பிடத்தை உறுதி செய்ய.", True, "PDF, JPG (verify on portal)", "Ensure applicant is listed on the family ration card."),
                ("Aadhaar Card", "ஆதார் அட்டை", "Used for identity verification and DBT seeding.", "அடையாளம் மற்றும் வங்கி இணைப்பு சரிபார்ப்பிற்கு.", True, "Original at verification camp", "Verify Aadhaar mobile/bank seeding status before applying."),
                ("Bank Passbook (Aadhaar-seeded)", "வங்கி கணக்குப் புத்தகம் (ஆதார் இணைக்கப்பட்டது)", "Required to receive monthly Direct Benefit Transfer.", "மாதாந்திர நேரடி வங்கிப் பரிமாற்றம் பெற.", True, "PDF, JPG", "Account must be active and seeded with Aadhaar."),
                ("Electricity Consumer Number / Bill", "மின்சார இணைப்பு எண் / கட்டண ரசீது", "Verifies household electricity consumption eligibility.", "வீட்டு மின் பயன்பாடு தகுதி வரம்பிற்குள் உள்ளதை சரிபார்க்க.", True, "PDF, JPG", "Check domestic meter reading details on official portal."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு குடும்பத் தலைவி நிதி உதவித் திட்டம்",
                "description": "தமிழ்நாடு அரசால் தகுதியான குடும்பத் தலைவிகளுக்கு மாதம் ₹1,000 நேரடி வங்கிப் பரிமாற்றம் மூலம் வழங்கப்படும் மாதாந்திர நிதி உதவித் திட்டம்.",
                "eligibility_summary": "தமிழ்நாட்டில் வசிக்கும் 21 வயது நிரம்பிய குடும்பத் தலைவி, ஆண்டு குடும்ப வருமானம் ₹2.5 லட்சத்திற்கு குறைவாக உள்ளவர் (அரசு விதிகளுக்கு உட்பட்டது).",
                "benefits_summary": "மாதம் ₹1,000 (ஆண்டுக்கு ₹12,000) தகுதியான குடும்பத் தலைவியின் வங்கிக் கணக்கில் நேரடியாக வரவு வைக்கப்படும்.",
                "application_process": "நியமிக்கப்பட்ட பதிவு முகாம்கள் அல்லது உள்ளூர் இ-சேவை / நியாய விலைக் கடை சரிபார்ப்பு மையங்கள் மூலம் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [
                ("Can more than one woman in the same ration card receive this assistance?", "ஒரே குடும்ப அட்டையில் ஒன்றுக்கு மேற்பட்ட பெண்கள் இத்திட்டத்தில் பயன்பெற முடியுமா?", "According to published scheme guidelines, only one eligible woman head per family ration card is covered.", "வெளியிடப்பட்ட திட்ட விதிகளின்படி, ஒரு குடும்ப அட்டையில் தகுதியான ஒரு குடும்பத் தலைவிக்கு மட்டுமே இத்திட்டம் பொருந்தும்."),
            ],
        },
        {
            "scheme_code": "TN-GHEA-002",
            "official_name": "Tamil Nadu Girls Higher Education Assurance Scheme",
            "short_title": "TN Girls Higher Education Support",
            "slug": "tn-girls-higher-education-support",
            "description": "Tamil Nadu higher education assurance scheme providing ₹1,000 per month to girl students who studied Classes 6 to 12 in Tamil Nadu government schools (or government-aided Tamil medium schools) and enroll in higher education.",
            "dept": "TN-SWWE",
            "category": "education",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Girl students", "Higher education students"],
            "eligibility_summary": "Girl students who studied Classes 6–12 in TN Government schools (or eligible TN Govt-aided Tamil medium schools) and are enrolled in their first regular UG degree, diploma, ITI, or professional course.",
            "age_requirements": "Higher education enrollment age (typically 17+)",
            "income_requirements": "No upper income cap stated for government school stream",
            "occupation_requirements": "Student (regular full-time higher education)",
            "education_requirements": "Completed Class 12 in TN Govt / eligible Govt-aided Tamil medium school; pursuing UG/Diploma/ITI",
            "other_conditions": "Distance education and open university courses are excluded; verified via school EMIS ID and college UMIS portal.",
            "benefits_summary": "₹1,000 per month directly transferred to the student's bank account throughout the normal duration of the eligible course.",
            "benefit_amount_text": "₹1,000 / month during course",
            "application_process": "Apply digitally through the college/university nodal officer via the UMIS portal using your school EMIS ID.",
            "official_application_url": "https://pudhumaipenn.tn.gov.in/",
            "official_information_url": "https://www.tn.gov.in/",
            "source_org": "Government of Tamil Nadu — Social Welfare Department",
            "benefit_calc_config": {
                "type": "unit",
                "unit_rate": 12000,
                "max_limit": 60000,
                "unit_label": "Course duration in years (1 to 5)",
                "formula_description": "Estimated support = ₹1,000/month × 12 months × course duration years (verified regular enrollment).",
                "assumptions": [
                    "Assumes continuous regular attendance and academic enrollment across each year.",
                    "Actual disbursement follows UMIS/institution nodal verification.",
                ],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Must be enrolled under Tamil Nadu school/higher education guidelines.", "தமிழ்நாடு திட்ட விதிகளின் கீழ் தகுதியான கல்வி நிறுவனத்தில் பயில வேண்டும்.", "Girls Higher Education Guidelines"),
                ("gender_female", "gender", "eq", {"value": "female"}, "Scheme applies to girl students.", "மாணவிகளுக்கு மட்டுமே பொருந்தும்.", "Beneficiary Rule"),
                ("occ_student", "occupation", "eq", {"value": "student"}, "Applicant must be a student pursuing higher education.", "விண்ணப்பதாரர் உயர்கல்வி பயிலும் மாணவியாக இருக்க வேண்டும்.", "Enrollment Clause"),
                ("school_govt", "school_type", "in", {"value": ["tn_govt", "tn_aided_tamil"]}, "Must have studied Classes 6–12 in a TN Government or eligible Govt-aided Tamil medium school.", "அரசு அல்லது அரசு உதவிபெறும் தமிழ் வழிப் பள்ளியில் பயின்றிருக்க வேண்டும்.", "Schooling Background Clause"),
            ],
            "documents": [
                ("School EMIS ID / Transfer Certificate (Classes 6–12)", "பள்ளி EMIS எண் / மாற்றுச் சான்றிதழ் (6–12 வகுப்பு)", "Verifies Class 6 to 12 study in eligible TN Government / aided Tamil medium school.", "6 முதல் 12 ஆம் வகுப்பு வரை அரசுப் பள்ளியில் படித்ததை உறுதி செய்ய.", True, "PDF", "Verify EMIS ID with your school or college nodal officer."),
                ("College Admission / Bonafide Certificate", "கல்லூரி சேர்க்கை / மாணவர் சான்றிதழ்", "Confirms enrollment in a regular UG degree, diploma, or ITI course.", "முழுநேர பட்டப்படிப்பு அல்லது டிப்ளோமா சேர்க்கையை உறுதி செய்ய.", True, "PDF", "Submitted via college UMIS nodal officer."),
                ("Student Bank Passbook & Aadhaar", "மாணவி வங்கி கணக்கு & ஆதார்", "Used for Direct Benefit Transfer.", "உதவித்தொகை நேரடி வங்கிப் பரிமாற்றத்திற்காக.", True, "PDF, JPG", "Student's individual Aadhaar-linked bank account."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு மாணவிகள் உயர்கல்வி உதவித் திட்டம்",
                "description": "தமிழ்நாடு அரசுப் பள்ளிகளில் 6 முதல் 12 ஆம் வகுப்பு வரை பயின்று உயர்கல்வியில் சேரும் மாணவிகளுக்கு மாதம் ₹1,000 வழங்கும் திட்டம்.",
                "eligibility_summary": "அரசுப் பள்ளிகளில் 6–12 பயின்று முதல் பட்டப்படிப்பு, டிப்ளோமா அல்லது ஐடிஐ படிப்பில் சேரும் மாணவிகள்.",
                "benefits_summary": "படிப்பு முடியும் வரை மாதம் ₹1,000 மாணவியின் வங்கிக் கணக்கில் நேரடியாக வரவு வைக்கப்படும்.",
                "application_process": "கல்லூரி ஒருங்கிணைப்பு அலுவலர் மூலம் UMIS இணையதளத்தில் EMIS எண்ணுடன் விண்ணப்பிக்க வேண்டும்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-BHEA-003",
            "official_name": "Tamil Nadu Boys Higher Education Assurance Scheme",
            "short_title": "TN Boys Higher Education Support",
            "slug": "tn-boys-higher-education-support",
            "description": "Tamil Nadu higher education financial assistance scheme providing ₹1,000 per month to boy students who studied Classes 6 to 12 in Tamil Nadu government or eligible government-aided Tamil medium schools and enroll in higher education.",
            "dept": "TN-SWWE",
            "category": "education",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Boy students", "Higher education students"],
            "eligibility_summary": "Boy students who completed Classes 6–12 in TN Government schools (or eligible Govt-aided Tamil medium schools) and are pursuing their first regular UG degree, diploma, ITI, or professional course.",
            "age_requirements": "Higher education enrollment age",
            "income_requirements": "No income ceiling for government school stream",
            "occupation_requirements": "Student",
            "education_requirements": "Classes 6–12 in TN Govt / eligible Govt-aided Tamil medium school; enrolled in first regular higher education course",
            "other_conditions": "Verified through school EMIS ID and college UMIS portal; distance education excluded.",
            "benefits_summary": "₹1,000 per month transferred directly to the student's Aadhaar-linked bank account during the course.",
            "benefit_amount_text": "₹1,000 / month during course",
            "application_process": "Register through the college/university nodal officer on the UMIS portal using your school EMIS ID.",
            "official_application_url": "https://www.tn.gov.in/",
            "official_information_url": "https://www.tn.gov.in/",
            "source_org": "Government of Tamil Nadu Official Portal",
            "benefit_calc_config": {
                "type": "unit",
                "unit_rate": 12000,
                "max_limit": 60000,
                "unit_label": "Course duration in years (1 to 5)",
                "formula_description": "Estimated support = ₹1,000/month × 12 months × course duration years.",
                "assumptions": ["Subject to UMIS enrollment verification and regular attendance."],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Residency and schooling under Tamil Nadu guidelines.", "தமிழ்நாடு திட்ட விதிகளின்படி தகுதி.", "Boys Higher Education Guidelines"),
                ("gender_male", "gender", "eq", {"value": "male"}, "Scheme applies to boy students.", "மாணவர்களுக்கு பொருந்தும்.", "Beneficiary Rule"),
                ("occ_student", "occupation", "eq", {"value": "student"}, "Applicant must be pursuing higher education.", "உயர்கல்வி பயிலும் மாணவராக இருக்க வேண்டும்.", "Enrollment Clause"),
                ("school_govt", "school_type", "in", {"value": ["tn_govt", "tn_aided_tamil"]}, "Must have studied Classes 6–12 in a TN Government or eligible Govt-aided Tamil medium school.", "அரசு அல்லது அரசு உதவிபெறும் தமிழ் வழிப் பள்ளியில் பயின்றிருக்க வேண்டும்.", "Schooling Background Clause"),
            ],
            "documents": [
                ("School EMIS ID & Marksheets", "பள்ளி EMIS எண் & மதிப்பெண் சான்றிதழ்", "Confirms Classes 6–12 schooling in eligible TN schools.", "6–12 அரசுப் பள்ளிப் படிப்பை உறுதி செய்ய.", True, "PDF", "Obtain EMIS ID from your former school if needed."),
                ("College Bonafide / Admission Proof", "கல்லூரி சேர்க்கைச் சான்றிதழ்", "Verifies regular enrollment in higher education.", "முழுநேர உயர்கல்வி சேர்க்கையை உறுதி செய்ய.", True, "PDF", "Verified by college UMIS officer."),
                ("Bank Passbook & Aadhaar", "வங்கி கணக்குப் புத்தகம் & ஆதார்", "For DBT transfer.", "நேரடி வங்கிப் பரிமாற்றத்திற்காக.", True, "PDF, JPG", "Student's Aadhaar-linked bank account."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு மாணவர்கள் உயர்கல்வி உதவித் திட்டம்",
                "description": "தமிழ்நாடு அரசு மற்றும் அரசு உதவிபெறும் தமிழ் வழிப் பள்ளிகளில் 6 முதல் 12 ஆம் வகுப்பு வரை பயின்று உயர்கல்வியில் சேரும் மாணவர்களுக்கு மாதம் ₹1,000 வழங்கும் திட்டம்.",
                "eligibility_summary": "அரசுப் பள்ளிகளில் 6–12 பயின்று முதல் பட்டப்படிப்பு, டிப்ளோமா அல்லது ஐடிஐ படிப்பில் சேரும் மாணவர்கள்.",
                "benefits_summary": "படிப்பு காலம் முழுவதும் மாதம் ₹1,000 நேரடியாக வங்கிக் கணக்கில் செலுத்தப்படும்.",
                "application_process": "கல்லூரி UMIS ஒருங்கிணைப்பு அலுவலர் மூலம் EMIS எண்ணுடன் விண்ணப்பிக்கவும்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-RCHS-004",
            "official_name": "Tamil Nadu Rural Concrete Housing Scheme",
            "short_title": "TN Rural Concrete Housing",
            "slug": "tn-rural-concrete-housing",
            "description": "Flagship rural housing scheme implemented by the Tamil Nadu Rural Development and Panchayat Raj Department to build durable concrete (RCC) houses for rural families living in huts.",
            "dept": "TN-RDPR",
            "category": "housing",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Rural households living in huts", "Economically vulnerable rural families"],
            "eligibility_summary": "Rural Tamil Nadu families living in thatched or temporary huts without a permanent pucca house, verified through Grama Sabha / Village Panchayat survey.",
            "age_requirements": "Adult head of household (18+)",
            "income_requirements": "Economically vulnerable rural households (verified via Panchayat/RDPR list)",
            "occupation_requirements": "Open to eligible rural households",
            "education_requirements": "No educational requirement",
            "other_conditions": "Applies to rural Village Panchayat areas; beneficiary selection is validated through Grama Sabha and official RDPR survey.",
            "benefits_summary": "Financial assistance released in construction stages via Direct Benefit Transfer to build an RCC concrete house (check current unit cost on tnrd.tn.gov.in).",
            "benefit_amount_text": "Stage-wise DBT housing construction assistance (verify current unit cost on tnrd.tn.gov.in)",
            "application_process": "Beneficiary verification occurs via Grama Sabha and Block Development Office / Village Panchayat survey under RDPR Tamil Nadu.",
            "official_application_url": "https://tnrd.tn.gov.in/",
            "official_information_url": "https://www.tn.gov.in/",
            "source_org": "Tamil Nadu Rural Development & Panchayat Raj Department",
            "benefit_calc_config": None,
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Household must be located in Tamil Nadu.", "குடும்பம் தமிழ்நாட்டில் உள்ளவராக இருக்க வேண்டும்.", "TNRD Guidelines"),
                ("rural_area", "residence_type", "eq", {"value": "rural"}, "Applies to rural Village Panchayat households.", "ஊரக / கிராமப் பஞ்சாயத்து பகுதிகளுக்குப் பொருந்தும்.", "Rural Housing Scope"),
                ("age_min_18", "age", "gte", {"value": 18}, "Adult head of household (18+).", "குடும்பத் தலைவர் 18 வயது நிரம்பியவராக இருக்க வேண்டும்.", "TNRD Adult Clause"),
            ],
            "documents": [
                ("Smart Ration Card & Aadhaar", "ஸ்மார்ட் குடும்ப அட்டை & ஆதார்", "Confirms household residency in the rural panchayat.", "ஊரக வசிப்பிடம் மற்றும் குடும்ப அடையாளத்திற்காக.", True, "Original / Copy", "Submit at Village Panchayat / BDO verification."),
                ("Land / Patta / Homestead Document", "நில பட்டா / வீட்டுமனை சான்று", "Confirms ownership or allotment of house site.", "வீடு கட்டும் மனையின் உரிமையை உறுதி செய்ய.", True, "PDF, Copy", "Verify patta details with Village Administrative Officer."),
                ("Bank Passbook", "வங்கி கணக்குப் புத்தகம்", "For stage-wise DBT construction disbursements.", "கட்டுமான நிலை அடிப்படையிலான நிதிப் பரிமாற்றத்திற்காக.", True, "PDF, Copy", "Must match applicant name."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு ஊரக கான்கிரீட் வீட்டுவசதித் திட்டம்",
                "description": "குடிசைகளில் வசிக்கும் ஊரகப் பகுதி குடும்பங்களுக்கு கான்கிரீட் (RCC) வீடுகள் கட்டித் தரும் தமிழ்நாடு அரசின் திட்டம்.",
                "eligibility_summary": "தமிழ்நாடு ஊரகப் பகுதிகளில் சொந்த கான்கிரீட் வீடின்றி குடிசை வீட்டில் வசிக்கும் தகுதியான குடும்பங்கள்.",
                "benefits_summary": "கட்டுமான நிலைகளுக்கு ஏற்ப நேரடி வங்கிப் பரிமாற்றம் மூலம் வீடு கட்ட நிதி உதவி வழங்கப்படும்.",
                "application_process": "கிராம சபை மற்றும் வட்டார வளர்ச்சி அலுவலகம் (BDO) மூலம் பயனாளிகள் சரிபார்ப்பு நடைபெறும்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-CHIS-005",
            "official_name": "Tamil Nadu Comprehensive Health Insurance Scheme (TNCHIS)",
            "short_title": "TN Comprehensive Health Insurance",
            "slug": "tn-comprehensive-health-insurance",
            "description": "Cashless medical and surgical treatment insurance scheme in Tamil Nadu (integrated with AB-PMJAY) providing coverage up to ₹5,00,000 per family per year at empanelled government and private hospitals.",
            "dept": "TN-HFW",
            "category": "healthcare",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Low-income families", "Tamil Nadu ration card holders"],
            "eligibility_summary": "Tamil Nadu resident families meeting the official annual income threshold or covered under designated priority welfare categories.",
            "age_requirements": "All family members covered under family card",
            "income_requirements": "Verify current annual income ceiling on cmchistn.com",
            "occupation_requirements": "Open to eligible families",
            "education_requirements": "No educational requirement",
            "other_conditions": "Covers listed secondary and tertiary surgical/medical procedures at empanelled hospitals across Tamil Nadu.",
            "benefits_summary": "Cashless hospitalisation coverage up to ₹5,00,000 per family per year for covered medical and surgical procedures.",
            "benefit_amount_text": "Up to ₹5,00,000 / family / year (cashless coverage)",
            "application_process": "Apply with Family Ration Card, Income Certificate from VAO/Tahsildar, and Aadhaar at the District Collectorate kiosk or check eligibility on cmchistn.com.",
            "official_application_url": "https://www.cmchistn.com/",
            "official_information_url": "https://www.cmchistn.com/",
            "source_org": "Health & Family Welfare Dept., Govt. of Tamil Nadu",
            "benefit_calc_config": {
                "type": "max_limit",
                "max_limit": 500000,
                "formula_description": "Cashless hospitalization coverage ceiling = ₹5,00,000 per family per policy year for approved package rates.",
                "assumptions": [
                    "Actual approved claim depends on treatment package rates at empanelled hospitals.",
                    "Requires valid health insurance e-card verification.",
                ],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Family must reside in Tamil Nadu with valid family card.", "தமிழ்நாட்டில் வசிக்கும் குடும்பமாக இருக்க வேண்டும்.", "TNCHIS Eligibility Guidelines"),
                ("income_cap", "annual_income", "lte", {"value": 120000}, "Income certificate verified per official rules (verify latest threshold on cmchistn.com).", "அதிகாரப்பூர்வ வருமான வரம்பிற்கு உட்பட்டிருக்க வேண்டும் (cmchistn.com-ல் சரிபார்க்கவும்).", "TNCHIS Official Portal"),
            ],
            "documents": [
                ("Smart Ration Card", "ஸ்மார்ட் குடும்ப அட்டை", "Establishes family membership for coverage.", "குடும்ப உறுப்பினர்களை உறுதி செய்ய.", True, "PDF, Original", "All covered family members should appear on the card."),
                ("Income Certificate", "வருமானச் சான்றிதழ்", "Issued by Tahsildar / VAO via e-Sevai.", "அதிகாரப்பூர்வ வருமான தகுதியை சரிபார்க்க.", True, "PDF", "Verify latest income threshold on cmchistn.com."),
                ("Aadhaar Card", "ஆதார் அட்டை", "Biometric / e-KYC verification for health e-card.", "e-KYC மற்றும் அடையாள சரிபார்ப்பிற்கு.", True, "Original at kiosk", "Bring family members if enrolling for e-card."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு விரிவான மருத்துவக் காப்பீட்டுத் திட்டம்",
                "description": "தமிழ்நாட்டில் தகுதியான குடும்பங்களுக்கு அங்கீகரிக்கப்பட்ட அரசு மற்றும் தனியார் மருத்துவமனைகளில் ஆண்டுக்கு ₹5 லட்சம் வரை கட்டணமில்லா சிகிச்சை வழங்கும் திட்டம்.",
                "eligibility_summary": "தமிழ்நாட்டில் வசிக்கும் தகுதியான வருமான வரம்பிற்குட்பட்ட குடும்பங்கள்.",
                "benefits_summary": "ஒரு குடும்பத்திற்கு ஆண்டுக்கு ₹5,00,000 வரை கட்டணமில்லா அறுவை சிகிச்சை மற்றும் மருத்துவ காப்பீடு.",
                "application_process": "வருமானச் சான்றிதழ், குடும்ப அட்டை மற்றும் ஆதாருடன் மாவட்ட ஆட்சியர் அலுவலக மையத்தில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-FDIS-006",
            "official_name": "National Farmer Direct Income Support Scheme",
            "short_title": "Farmer Direct Income Support",
            "slug": "farmer-direct-income-support",
            "description": "Central sector scheme funded 100% by the Government of India providing ₹6,000 per year in three equal four-monthly installments of ₹2,000 to eligible landholding farmer families.",
            "dept": "GOI-AGRI",
            "category": "agriculture-farmers",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Landholding farmer families"],
            "eligibility_summary": "Landholding farmer families holding cultivable land in their names, subject to exclusion rules (excludes institutional landholders, income tax payers, and higher-grade government officials).",
            "age_requirements": "Adult landholder (18+)",
            "income_requirements": "Excludes income tax payers",
            "occupation_requirements": "Farmer (cultivable landholder)",
            "education_requirements": "No educational requirement",
            "other_conditions": "Mandatory e-KYC and land seeding required for installment release.",
            "benefits_summary": "₹6,000 per year paid in three equal installments of ₹2,000 every four months directly into the beneficiary bank account.",
            "benefit_amount_text": "₹6,000 / year (3 × ₹2,000 installments)",
            "application_process": "Register online via pmkisan.gov.in (New Farmer Registration) or through your local CSC / Agriculture Department officer with Patta/Chitta and Aadhaar.",
            "official_application_url": "https://pmkisan.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/schemes/pm-kisan",
            "source_org": "myScheme / Ministry of Agriculture & Farmers Welfare",
            "benefit_calc_config": {
                "type": "fixed",
                "annual_amount": 6000,
                "max_limit": 6000,
                "unit_label": "Installments per year (1 to 3)",
                "formula_description": "Annual support = ₹2,000 × number of released 4-monthly installments (up to 3 per year = ₹6,000).",
                "assumptions": [
                    "Assumes cultivable land record seeding and e-KYC are verified.",
                    "Subject to central exclusion categories.",
                ],
            },
            "rules": [
                ("is_farmer", "is_farmer", "bool_true", {"value": True}, "Applicant must belong to a landholding farmer family.", "விண்ணப்பதாரர் சாகுபடி நிலம் கொண்ட விவசாய குடும்பத்தைச் சேர்ந்தவராக இருக்க வேண்டும்.", "Farmer Support Guidelines"),
                ("not_govt_emp", "employment_status", "neq", {"value": "govt_employee"}, "Excludes serving/retired regular government employees and tax payers.", "நிரந்தர அரசு ஊழியர்கள் மற்றும் வருமான வரி செலுத்துவோருக்குப் பொருந்தாது.", "Exclusion Clause"),
            ],
            "documents": [
                ("Land Ownership Record (Patta / Chitta)", "நில உரிமை ஆவணம் (பட்டா / சிட்டா)", "Verifies cultivable landholding in applicant's name.", "சாகுபடி நில உரிமையை உறுதி செய்ய.", True, "PDF", "Ensure land records are updated and seeded."),
                ("Aadhaar Card", "ஆதார் அட்டை", "Required for mandatory e-KYC and DBT.", "கட்டாய e-KYC மற்றும் வங்கிப் பரிமாற்றத்திற்காக.", True, "Original / e-KYC", "Complete e-KYC on pmkisan.gov.in."),
                ("Bank Account Details", "வங்கி கணக்கு விவரங்கள்", "Aadhaar-seeded bank account for ₹2,000 installments.", "தவணைத் தொகை நேரடியாக வரவு வைக்க.", True, "PDF, Copy", "Check NPCI/DBT mapping at bank."),
            ],
            "ta": {
                "short_title": "தேசிய விவசாயிகள் நேரடி வருமான உதவித் திட்டம்",
                "description": "சாகுபடி நிலம் கொண்ட தகுதியான விவசாய குடும்பங்களுக்கு ஆண்டுக்கு ₹6,000 மூன்று சம தவணைகளில் (தலா ₹2,000) வழங்கும் மத்திய அரசுத் திட்டம்.",
                "eligibility_summary": "சாகுபடி நிலம் வைத்திருக்கும் விவசாய குடும்பங்கள் (வருமான வரி செலுத்துவோர் மற்றும் விலக்கு பிரிவினருக்குப் பொருந்தாது).",
                "benefits_summary": "ஆண்டுக்கு ₹6,000 (4 மாதங்களுக்கு ஒருமுறை ₹2,000 வீதம் 3 தவணைகள்).",
                "application_process": "pmkisan.gov.in இணையதளம் அல்லது அருகிலுள்ள இ-சேவை / வேளாண்மை அலுவலகம் மூலம் பதிவு செய்யலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-YSCR-007",
            "official_name": "Tamil Nadu Youth Skill & Career Readiness Scheme",
            "short_title": "TN Youth Skill & Career Scheme",
            "slug": "tn-youth-skill-career-scheme",
            "description": "Tamil Nadu's statewide skilling, career guidance, and employability initiative integrating industry-aligned technical courses, language training, and competitive exam coaching for school/college students and youth.",
            "dept": "TN-SKILL",
            "category": "employment-skills",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["School students (Classes 9–12)", "College students", "Unemployed youth"],
            "eligibility_summary": "Students enrolled in Tamil Nadu government/aided/affiliated schools and colleges, and youth aged 15–35 registering for state-supported skill and competitive exam tracks.",
            "age_requirements": "15 to 35 years",
            "income_requirements": "No income restriction for core curriculum tracks",
            "occupation_requirements": "Student or job-seeking youth",
            "education_requirements": "10th/12th, Diploma/ITI, UG/PG, or graduate job seeker",
            "other_conditions": "Registration coordinated through educational institutions and the TNSDC skill portal.",
            "benefits_summary": "Free industry-certified skill courses, career guidance, placement drives, and competitive exam coaching support.",
            "benefit_amount_text": "Free certified training, career guidance & coaching support",
            "application_process": "Log in or register through your school/college nodal portal at naanmudhalvan.tn.gov.in.",
            "official_application_url": "https://www.naanmudhalvan.tn.gov.in/",
            "official_information_url": "https://www.naanmudhalvan.tn.gov.in/",
            "source_org": "Tamil Nadu Skill Development Corporation (TNSDC)",
            "benefit_calc_config": None,
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Available to students and youth in Tamil Nadu.", "தமிழ்நாட்டில் பயிலும் மாணவர்கள் மற்றும் இளைஞர்களுக்குப் பொருந்தும்.", "TNSDC Portal"),
                ("age_range_max", "age", "lte", {"value": 35}, "Targeted at school/college youth and early-career job seekers (up to 35).", "பள்ளி, கல்லூரி மாணவர்கள் மற்றும் இளைஞர்களுக்கானது (35 வயது வரை).", "TNSDC Guidelines"),
                ("occ_youth", "occupation", "in", {"value": ["student", "unemployed"]}, "Applicable to students and job-seeking youth.", "மாணவர்கள் மற்றும் வேலை தேடும் இளைஞர்களுக்குப் பொருந்தும்.", "TNSDC Beneficiary Rule"),
            ],
            "documents": [
                ("Student ID / College Roll Number / EMIS", "மாணவர் அடையாள அட்டை / EMIS", "Identifies student enrollment for skill tracks.", "கல்வி நிறுவன சேர்க்கையை உறுதி செய்ய.", True, "Portal Login", "Verified via institution login."),
                ("Aadhaar / Basic Profile Details", "ஆதார் / அடிப்படை விவரங்கள்", "For certification and exam support registration.", "சான்றிதழ் மற்றும் தேர்வு உதவிப் பதிவிற்காக.", False, "Digital", "Check specific track requirements on portal."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு இளைஞர் திறன் மற்றும் வேலைவாய்ப்புத் திட்டம்",
                "description": "தமிழ்நாடு மாணவர்கள் மற்றும் இளைஞர்களுக்கு தொழில் துறை சார்ந்த திறன் பயிற்சி, போட்டித் தேர்வு வழிகாட்டுதல் மற்றும் வேலைவாய்ப்பு பயிற்சி வழங்கும் திட்டம்.",
                "eligibility_summary": "தமிழ்நாடு பள்ளி, கல்லூரி மாணவர்கள் மற்றும் வேலை தேடும் இளைஞர்கள்.",
                "benefits_summary": "இலவச தொழில்நுட்ப திறன் பயிற்சி சான்றிதழ்கள், வேலைவாய்ப்பு முகாம்கள் மற்றும் போட்டித் தேர்வு பயிற்சி.",
                "application_process": "naanmudhalvan.tn.gov.in இணையதளத்தில் கல்வி நிறுவனத்தின் மூலம் பதிவு செய்யலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-UYEGP-008",
            "official_name": "Unemployed Youth Micro-Enterprise Employment Generation Programme (UYEGP)",
            "short_title": "Youth Micro-Enterprise Subsidy (UYEGP)",
            "slug": "tn-uyegp-micro-enterprise",
            "description": "Tamil Nadu MSME Department scheme supporting unemployed youth to start micro-enterprises in manufacturing, service, or business sectors with bank credit and a 25% state capital subsidy.",
            "dept": "TN-MSME",
            "category": "entrepreneurship",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Unemployed youth", "First-time micro-entrepreneurs"],
            "eligibility_summary": "Tamil Nadu residents aged 18–35 (up to 45 for special categories), minimum 8th standard pass, planning a micro-enterprise within official UYEGP guidelines.",
            "age_requirements": "18 to 35 years (up to 45 years for special categories)",
            "income_requirements": "Verify official family income ceiling on msme.tn.gov.in",
            "occupation_requirements": "Unemployed / aspiring micro-entrepreneur",
            "education_requirements": "Minimum 8th Standard pass",
            "other_conditions": "Mandatory Entrepreneurship Development Programme (EDP) training for selected applicants.",
            "benefits_summary": "Bank-financed micro-enterprise loan facilitated with 25% government capital subsidy (subject to official project cost caps).",
            "benefit_amount_text": "25% capital subsidy on eligible micro-enterprise project cost",
            "application_process": "Submit online application through District Industries Centre (DIC) / msme.tn.gov.in with project report and certificates.",
            "official_application_url": "https://msme.tn.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/schemes/uyegp",
            "source_org": "myScheme & TN MSME Department",
            "benefit_calc_config": {
                "type": "percentage",
                "percentage": 25.0,
                "max_limit": 375000,
                "unit_label": "Approved project cost (₹)",
                "formula_description": "Estimated capital subsidy = 25% of approved project cost (capped per MSME sector guidelines; verify exact cap with DIC).",
                "assumptions": [
                    "Assumes project viability approval by District Industries Centre (DIC) task force and financing bank.",
                    "Maximum project cost varies by manufacturing vs service/business activity.",
                ],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Must be a resident of Tamil Nadu.", "தமிழ்நாட்டில் வசிப்பவராக இருக்க வேண்டும்.", "UYEGP Guidelines"),
                ("age_min_18", "age", "gte", {"value": 18}, "Minimum age is 18 years.", "குறைந்தபட்ச வயது 18.", "UYEGP Age Limit"),
                ("age_max_45", "age", "lte", {"value": 45}, "Maximum age is 35 (45 for special categories).", "அதிகபட்ச வயது 35 (சிறப்புப் பிரிவினருக்கு 45).", "UYEGP Age Limit"),
                ("edu_8th", "education_level", "in", {"value": ["8th_to_10th", "12th_pass", "diploma_iti", "undergraduate", "postgraduate"]}, "Minimum educational qualification: 8th Standard pass.", "குறைந்தபட்ச கல்வித் தகுதி 8-ம் வகுப்பு தேர்ச்சி.", "UYEGP Education Rule"),
                ("ent_intent", "is_first_gen_entrepreneur", "bool_true", {"value": True}, "Intended for individuals starting a micro-enterprise.", "சிறு தொழில் தொடங்க விரும்புவோருக்கானது.", "UYEGP Enterprise Scope"),
            ],
            "documents": [
                ("Educational Qualification Certificate (8th Pass+)", "கல்வித் தகுதிச் சான்றிதழ் (8-ம் வகுப்பு தேர்ச்சி)", "Verifies minimum 8th standard completion.", "குறைந்தபட்சம் 8-ம் வகுப்பு தேர்ச்சியை உறுதி செய்ய.", True, "PDF", "Transfer certificate or marksheet."),
                ("Detailed Project Report (DPR)", "திட்ட அறிக்கை (Project Report)", "Outlines business activity, equipment, and working capital.", "தொழில் திட்டம் மற்றும் மூலதன செலவு விவரங்களுக்கு.", True, "PDF", "Prepared for bank and DIC appraisal."),
                ("Community & Income Certificates", "சாதி & வருமானச் சான்றிதழ்", "Determines age relaxation and income eligibility.", "வயது தளர்வு மற்றும் வருமான தகுதி சரிபார்ப்பிற்கு.", True, "PDF", "Issued via TN e-Sevai."),
            ],
            "ta": {
                "short_title": "வேலையற்ற இளைஞர்கள் குறு தொழில் மானியத் திட்டம் (UYEGP)",
                "description": "தமிழ்நாடு MSME துறையால் வேலையற்ற இளைஞர்கள் உற்பத்தி, சேவை அல்லது வணிகத் தொழில்கள் தொடங்க 25% அரசு மானியத்துடன் வங்கிக் கடன் வழங்கும் திட்டம்.",
                "eligibility_summary": "தமிழ்நாட்டைச் சேர்ந்த 18–35 வயது (சிறப்புப் பிரிவு 45 வயது), குறைந்தபட்சம் 8-ம் வகுப்பு தேர்ச்சி பெற்றவர்கள்.",
                "benefits_summary": "திட்டச் செலவில் 25% அரசு முதலீட்டு மானியம் மற்றும் தொழில் முனைவோர் பயிற்சி.",
                "application_process": "மாவட்ட தொழில் மையம் (DIC) மற்றும் msme.tn.gov.in மூலம் ஆன்லைனில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-NEEDS-009",
            "official_name": "New Entrepreneur-cum-Enterprise Development Scheme (NEEDS)",
            "short_title": "First-Gen Entrepreneur Subsidy (NEEDS)",
            "slug": "tn-needs-entrepreneur-scheme",
            "description": "Tamil Nadu government scheme supporting educated first-generation entrepreneurs to establish new manufacturing or service Micro and Small Enterprises with 25% capital subsidy (capped at ₹30 lakh) and 3% interest subsidy.",
            "dept": "TN-MSME",
            "category": "entrepreneurship",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["First-generation entrepreneurs", "Educated youth (Degree/Diploma/ITI)"],
            "eligibility_summary": "Resident of Tamil Nadu for at least 3 years, Degree/Diploma/ITI/Vocational qualification, aged 21–35 (relaxed up to 45 for special categories), project cost ₹10 lakh to ₹5 crore.",
            "age_requirements": "21 to 35 years (up to 45 for special categories)",
            "income_requirements": "No fixed family income cap; first-generation entrepreneur criteria apply",
            "occupation_requirements": "First-generation entrepreneur",
            "education_requirements": "Degree, Diploma, ITI, or recognized Vocational Training",
            "other_conditions": "Applies to new Manufacturing or Service MSEs with project cost between ₹10 lakh and ₹5 crore; financed via TIIC/SIDBI/commercial banks.",
            "benefits_summary": "25% capital subsidy on project cost (up to ₹30,00,000) plus 3% back-ended interest subsidy and mandatory EDP training.",
            "benefit_amount_text": "25% capital subsidy (max ₹30 Lakhs) + 3% interest subsidy",
            "application_process": "Apply online through msme.tn.gov.in or TIIC (tiic.org) with DPR, educational certificates, and residency proof.",
            "official_application_url": "https://www.tiic.org/",
            "official_information_url": "https://msme.tn.gov.in/",
            "source_org": "TIIC & TN MSME Department",
            "benefit_calc_config": {
                "type": "percentage",
                "percentage": 25.0,
                "max_limit": 3000000,
                "unit_label": "Approved project cost (₹10,00,000 to ₹5,00,00,000)",
                "formula_description": "Capital subsidy = 25% of approved project cost, capped at ₹30,00,000 (plus 3% interest subsidy on term loan).",
                "assumptions": [
                    "Minimum eligible project cost is ₹10,00,000; maximum is ₹5,00,00,000.",
                    "Subject to TIIC/Bank appraisal and first-generation entrepreneur affidavit.",
                ],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Resident of Tamil Nadu for at least 3 years.", "குறைந்தபட்சம் 3 ஆண்டுகள் தமிழ்நாட்டில் வசிப்பவராக இருக்க வேண்டும்.", "NEEDS Residency Rule"),
                ("age_min_21", "age", "gte", {"value": 21}, "Minimum age is 21 years.", "குறைந்தபட்ச வயது 21.", "NEEDS Age Criteria"),
                ("age_max_45", "age", "lte", {"value": 45}, "Age limit 35 (general) or 45 (special categories).", "வயது வரம்பு 35 (சிறப்புப் பிரிவினருக்கு 45).", "NEEDS Age Criteria"),
                ("edu_higher", "education_level", "in", {"value": ["diploma_iti", "undergraduate", "postgraduate"]}, "Requires Degree, Diploma, or ITI qualification.", "பட்டம், டிப்ளோமா அல்லது ஐடிஐ தகுதி தேவை.", "NEEDS Education Clause"),
                ("ent_intent", "is_first_gen_entrepreneur", "bool_true", {"value": True}, "Must be planning a new first-generation enterprise.", "முதல் தலைமுறை தொழில் தொடங்கத் திட்டமிடுபவராக இருக்க வேண்டும்.", "NEEDS First-Gen Clause"),
            ],
            "documents": [
                ("Degree / Diploma / ITI Certificate", "பட்டம் / டிப்ளோமா / ஐடிஐ சான்றிதழ்", "Verifies technical or academic qualification.", "கல்வித் தகுதியை உறுதி செய்ய.", True, "PDF", "Issued by recognized university/board."),
                ("Detailed Project Report (DPR)", "விரிவான திட்ட அறிக்கை", "Financial and technical feasibility report for TIIC/bank.", "TIIC மற்றும் வங்கி ஒப்புதலுக்காக.", True, "PDF", "Include machinery quotations and cash flow."),
                ("Tamil Nadu Nativity / 3-Year Residence Proof", "தமிழ்நாடு இருப்பிடச் சான்றிதழ்", "Confirms 3+ years residency in Tamil Nadu.", "3 ஆண்டுகளுக்கு மேல் தமிழ்நாட்டில் வசிப்பதை உறுதி செய்ய.", True, "PDF", "Nativity certificate or ration card/voter ID."),
            ],
            "ta": {
                "short_title": "முதல் தலைமுறை தொழில்முனைவோர் மேம்பாட்டுத் திட்டம் (NEEDS)",
                "description": "கல்வித் தகுதி பெற்ற முதல் தலைமுறை தொழில்முனைவோர் புதிய உற்பத்தி அல்லது சேவை நிறுவனங்கள் தொடங்க 25% மானியம் (அதிகபட்சம் ₹30 லட்சம்) வழங்கும் திட்டம்.",
                "eligibility_summary": "பட்டம்/டிப்ளோமா/ஐடிஐ முடித்த 21–35 (சிறப்புப் பிரிவு 45) வயதுடைய தமிழ்நாடு குடியிருப்பாளர்கள்.",
                "benefits_summary": "திட்டச் செலவில் 25% முதலீட்டு மானியம் (அதிகபட்சம் ₹30 லட்சம்) மற்றும் 3% வட்டி மானியம்.",
                "application_process": "msme.tn.gov.in அல்லது TIIC இணையதளம் வழியாக விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-DAP-010",
            "official_name": "Tamil Nadu Differently Abled Maintenance Pension Scheme",
            "short_title": "TN Differently Abled Pension",
            "slug": "tn-differently-abled-pension",
            "description": "State social security pension scheme in Tamil Nadu providing ₹1,000 per month along with festival clothing and supplementary rice/nutrition support to eligible persons with benchmark disabilities (40% or above).",
            "dept": "TN-DAW",
            "category": "disability-support",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Persons with disabilities (40% or above)"],
            "eligibility_summary": "Tamil Nadu residents aged 18 years or above with 40% or higher benchmark disability, not in government service, and private/self-employed income within ₹3,00,000/year.",
            "age_requirements": "18 years and above",
            "income_requirements": "Annual income not exceeding ₹3,00,000 (for private/self-employed)",
            "occupation_requirements": "Not employed in government or government-affiliated organisations",
            "education_requirements": "No educational requirement",
            "other_conditions": "Requires valid UDID / National Identity Card for Differently Abled confirming 40%+ disability.",
            "benefits_summary": "Monthly pension of ₹1,000/-, festival saree/dhoti support, and supplementary nutritious meal/rice assistance as per state guidelines.",
            "benefit_amount_text": "₹1,000 / month + festival & rice support",
            "application_process": "Apply digitally via nearest Common Service Centre / Tamil Nadu e-Sevai Centre (tnega.tn.gov.in) with UDID card and biometric verification.",
            "official_application_url": "https://tnega.tn.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "Commissionerate for Welfare of the Differently Abled / myScheme",
            "benefit_calc_config": {
                "type": "fixed",
                "monthly_amount": 1000,
                "annual_amount": 12000,
                "max_limit": 12000,
                "unit_label": "Months of pension (1 to 12)",
                "formula_description": "Monthly maintenance pension = ₹1,000 × eligible months (₹12,000/year).",
                "assumptions": ["Requires verified 40%+ disability certificate/UDID and income compliance."],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Applicant must reside in Tamil Nadu.", "தமிழ்நாட்டில் வசிப்பவராக இருக்க வேண்டும்.", "TN Differently Abled Pension Rules"),
                ("age_min_18", "age", "gte", {"value": 18}, "Applicant must be 18 years or older.", "18 வயது அல்லது அதற்கு மேற்பட்டவராக இருக்க வேண்டும்.", "TN Differently Abled Pension Rules"),
                ("has_disability", "has_disability", "bool_true", {"value": True}, "Applicant must have a certified benchmark disability.", "சான்றளிக்கப்பட்ட மாற்றுத்திறன் கொண்டவராக இருக்க வேண்டும்.", "TN Disability Clause"),
                ("disability_40", "disability_percentage", "gte", {"value": 40}, "Benchmark disability must be 40% or above.", "மாற்றுத்திறன் அளவு 40% அல்லது அதற்கு மேல் இருக்க வேண்டும்.", "TN Disability 40% Rule"),
                ("income_300k", "annual_income", "lte", {"value": 300000}, "Annual income must not exceed ₹3,00,000.", "ஆண்டு வருமானம் ₹3,00,000-க்கு மிகாமல் இருக்க வேண்டும்.", "TN Income Clause"),
            ],
            "documents": [
                ("UDID Card / Disability Identity Card", "UDID அட்டை / மாற்றுத்திறனாளி அடையாள அட்டை", "Certifies 40% or higher benchmark disability.", "40% அல்லது அதற்கு மேற்பட்ட மாற்றுத்திறனை உறுதி செய்ய.", True, "PDF, Original", "Issued by District Differently Abled Welfare Office."),
                ("Aadhaar Card & Smart Ration Card", "ஆதார் & ஸ்மார்ட் குடும்ப அட்டை", "Identity and Tamil Nadu residency verification.", "அடையாளம் மற்றும் தமிழ்நாடு வசிப்பிட சரிபார்ப்பிற்கு.", True, "Original at e-Sevai", "Ensure bank account is Aadhaar-linked."),
                ("Bank Passbook & Income Declaration", "வங்கி கணக்குப் புத்தகம் & வருமானச் சான்று", "For monthly DBT pension transfer.", "மாதாந்திர ஓய்வூதிய பரிமாற்றத்திற்காக.", True, "PDF", "Income limit ₹3,00,000/year."),
            ],
            "ta": {
                "short_title": "மாற்றுத்திறனாளிகள் மாதாந்திர ஓய்வூதியத் திட்டம் (தமிழ்நாடு)",
                "description": "40% மற்றும் அதற்கு மேல் மாற்றுத்திறன் கொண்ட தமிழ்நாடு குடிமக்களுக்கு மாதம் ₹1,000 ஓய்வூதியம், பண்டிகை ஆடை மற்றும் உணவு தானிய உதவி வழங்கும் திட்டம்.",
                "eligibility_summary": "18 வயது நிரம்பிய, 40% அல்லது அதற்கு மேல் மாற்றுத்திறன் கொண்ட, ஆண்டு வருமானம் ₹3 லட்சத்திற்கு மிகாத தமிழ்நாடு குடிமக்கள்.",
                "benefits_summary": "மாதம் ₹1,000 ஓய்வூதியம் + பண்டிகை ஆடை மற்றும் அரிசி உதவி.",
                "application_process": "அருகிலுள்ள இ-சேவை மையம் (tnega.tn.gov.in) மூலம் UDID அட்டையுடன் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-NOAPS-011",
            "official_name": "National Old Age Social Security Pension Scheme (NOAPS)",
            "short_title": "Old Age Social Security Pension",
            "slug": "old-age-social-security-pension",
            "description": "National Social Assistance Programme pension implemented in Tamil Nadu providing monthly financial support to destitute senior citizens aged 60 years and above from Below Poverty Line households.",
            "dept": "GOI-SJ",
            "category": "senior-citizens",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Senior citizens (60+)", "BPL destitute elderly"],
            "eligibility_summary": "Citizens aged 60 years or above belonging to Below Poverty Line (BPL) / Priority households with little or no regular means of subsistence.",
            "age_requirements": "60 years and above",
            "income_requirements": "Below Poverty Line (BPL) / destitute household status",
            "occupation_requirements": "No regular source of livelihood",
            "education_requirements": "No educational requirement",
            "other_conditions": "Implemented in Tamil Nadu through the Revenue / Social Security Pension machinery and e-Sevai centres.",
            "benefits_summary": "Monthly social security pension (integrated with Tamil Nadu OAP baseline assistance; verify exact combined central+state rate with local Taluk/e-Sevai office).",
            "benefit_amount_text": "Monthly senior citizen pension (verify combined central+state rate at e-Sevai)",
            "application_process": "Apply at the nearest Tamil Nadu e-Sevai Centre or Taluk Social Security Tahsildar office with age proof, BPL/ration card, and bank passbook.",
            "official_application_url": "https://tnega.tn.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "myScheme — NSAP / Ministry of Rural Development",
            "benefit_calc_config": None,
            "rules": [
                ("age_min_60", "age", "gte", {"value": 60}, "Applicant must be aged 60 years or above.", "விண்ணப்பதாரர் 60 வயது அல்லது அதற்கு மேற்பட்டவராக இருக்க வேண்டும்.", "NSAP Age Rule"),
                ("bpl_req", "is_bpl_or_priority", "bool_true", {"value": True}, "Household must belong to BPL / Priority category.", "வறுமைக் கோட்டிற்குக் கீழ் (BPL) குடும்பமாக இருக்க வேண்டும்.", "NSAP BPL Rule"),
            ],
            "documents": [
                ("Age Proof / Aadhaar Card", "வயது சான்று / ஆதார் அட்டை", "Verifies age 60 years or older.", "60 வயது நிரம்பியதை உறுதி செய்ய.", True, "PDF, Original", "Birth certificate, voter ID, or Aadhaar."),
                ("BPL Card / Smart Ration Card", "வறுமைக் கோட்டிற்குக் கீழ் அட்டை / குடும்ப அட்டை", "Verifies household economic status.", "குடும்ப பொருளாதார நிலையை உறுதி செய்ய.", True, "PDF, Copy", "Subject to local revenue verification."),
                ("Bank Passbook", "வங்கி கணக்குப் புத்தகம்", "For DBT pension credit.", "ஓய்வூதியம் வங்கியில் வரவு வைக்க.", True, "PDF, Copy", "Aadhaar-seeded savings account."),
            ],
            "ta": {
                "short_title": "தேசிய முதியோர் சமூகப் பாதுகாப்பு ஓய்வூதியத் திட்டம்",
                "description": "வறுமைக் கோட்டிற்குக் கீழ் உள்ள ஆதரவற்ற 60 வயது மற்றும் அதற்கு மேற்பட்ட மூத்த குடிமக்களுக்கு மாதாந்திர ஓய்வூதியம் வழங்கும் திட்டம்.",
                "eligibility_summary": "60 வயது நிரம்பிய, வறுமைக் கோட்டிற்குக் கீழ் உள்ள (BPL) மூத்த குடிமக்கள்.",
                "benefits_summary": "மாதாந்திர சமூகப் பாதுகாப்பு ஓய்வூதியம் (மாநில ஒருங்கிணைந்த தொகை விவரங்களை இ-சேவை/வட்டாட்சியர் அலுவலகத்தில் சரிபார்க்கவும்).",
                "application_process": "அருகிலுள்ள இ-சேவை மையம் அல்லது வட்டாட்சியர் சமூக பாதுகாப்புப் பிரிவில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-MUDRA-012",
            "official_name": "Micro-Enterprise Collateral-Free Credit Scheme (MUDRA)",
            "short_title": "Micro-Enterprise Credit (MUDRA)",
            "slug": "micro-enterprise-credit-scheme",
            "description": "Central micro-credit scheme enabling collateral-free institutional loans up to ₹20 lakh (across Shishu, Kishore, Tarun, and Tarun Plus tiers) for non-corporate, non-farm micro and small businesses.",
            "dept": "GOI-FIN",
            "category": "financial-assistance",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Small traders", "Micro-enterprises", "Artisans", "Service providers"],
            "eligibility_summary": "Indian citizens aged 18+ with a viable business plan for income-generating non-farm activities in manufacturing, trading, services, or activities allied to agriculture.",
            "age_requirements": "18 years and above",
            "income_requirements": "No minimum income floor; bank credit appraisal applies",
            "occupation_requirements": "Self-employed / micro-enterprise owner / artisan / trader",
            "education_requirements": "No formal educational requirement",
            "other_conditions": "Loan tiers: Shishu (up to ₹50,000), Kishore (₹50,001–₹5 lakh), Tarun (₹5–₹10 lakh), Tarun Plus (₹10–₹20 lakh for repeat eligible borrowers).",
            "benefits_summary": "Collateral-free working capital or term loans across Shishu (up to ₹50,000), Kishore (up to ₹5 lakh), Tarun (up to ₹10 lakh), and Tarun Plus (up to ₹20 lakh).",
            "benefit_amount_text": "Collateral-free credit up to ₹20,00,000 (tiered)",
            "application_process": "Apply through JanSamarth portal (jansamarth.in) or directly at any participating public/private sector bank, RRB, or MFI.",
            "official_application_url": "https://www.jansamarth.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "Department of Financial Services / myScheme",
            "benefit_calc_config": None,
            "rules": [
                ("age_min_18", "age", "gte", {"value": 18}, "Applicant must be at least 18 years old.", "விண்ணப்பதாரர் 18 வயது நிரம்பியவராக இருக்க வேண்டும்.", "MUDRA Bank Eligibility"),
                ("ent_intent", "is_first_gen_entrepreneur", "bool_true", {"value": True}, "Applicant must be starting or expanding a micro/small enterprise.", "சிறு தொழில் அல்லது வணிகம் தொடங்க/விரிவுபடுத்த விரும்புபவராக இருக்க வேண்டும்.", "MUDRA Enterprise Rule"),
            ],
            "documents": [
                ("Identity & Address Proof (Aadhaar / Voter ID / PAN)", "அடையாளம் & முகவரிச் சான்று", "Standard KYC required by lending banks.", "வங்கி KYC சரிபார்ப்பிற்காக.", True, "PDF, Original", "Carry originals to the bank branch."),
                ("Business Plan & Machinery/Stock Quotations", "வணிகத் திட்டம் & விலைப்பட்டியல்", "Supports loan sizing under Shishu/Kishore/Tarun.", "கடன் தொகை மதிப்பீட்டிற்காக.", True, "PDF", "Prepared based on business activity."),
            ],
            "ta": {
                "short_title": "சிறு தொழில் பிணையில்லா கடன் திட்டம் (MUDRA)",
                "description": "சிறு வியாபாரிகள், கைவினைஞர்கள் மற்றும் குறு தொழில் முனைவோருக்கு பிணையில்லாமல் ₹20 லட்சம் வரை கடன் வழங்கும் மத்திய அரசுத் திட்டம்.",
                "eligibility_summary": "18 வயது நிரம்பிய, வேளாண் சாரா சிறு தொழில் அல்லது வணிகம் தொடங்க விரும்பும் இந்தியக் குடிமக்கள்.",
                "benefits_summary": "சிசு (₹50,000 வரை), கிஷோர் (₹5 லட்சம் வரை), தருண் (₹10 லட்சம் வரை), தருண் பிளஸ் (₹20 லட்சம் வரை) பிணையில்லா கடன்.",
                "application_process": "jansamarth.in இணையதளம் அல்லது அருகிலுள்ள வங்கிக் கிளையில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-GCSS-013",
            "official_name": "Girl Child Long-Term Education & Savings Scheme",
            "short_title": "Girl Child Savings Scheme",
            "slug": "girl-child-savings-scheme",
            "description": "Government-backed small savings scheme for the financial and educational security of a girl child, openable by parents or legal guardians before the girl turns 10 years old.",
            "dept": "GOI-FIN",
            "category": "social-welfare",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Girl child (under 10 years)", "Parents / legal guardians"],
            "eligibility_summary": "Account may be opened by a parent or legal guardian in the name of a girl child below 10 years of age (maximum two accounts per family, with standard twin/triplet exceptions).",
            "age_requirements": "Guardian 18+, girl child under 10 years at opening",
            "income_requirements": "No income restriction; deposit ₹250 to ₹1,50,000/year",
            "occupation_requirements": "Open to all eligible families",
            "education_requirements": "Not applicable",
            "other_conditions": "Matures at 21 years from opening or marriage after age 18; partial withdrawal allowed for higher education after age 18 per official rules.",
            "benefits_summary": "Government-notified small savings interest rate, EEE tax benefit under Section 80C (verify current quarterly interest rate on nsiindia.gov.in).",
            "benefit_amount_text": "Small savings deposits ₹250–₹1,50,000/year (tax-exempt interest)",
            "application_process": "Open an account at any India Post Office or authorized public/private bank branch with the girl child's birth certificate and parent KYC.",
            "official_application_url": "https://www.nsiindia.gov.in/",
            "official_information_url": "https://www.india.gov.in/",
            "source_org": "National Savings Institute / India.gov.in",
            "benefit_calc_config": None,
            "rules": [
                ("guardian_age", "age", "gte", {"value": 18}, "Parent or legal guardian opening the account must be an adult (18+).", "கணக்குத் தொடங்கும் பெற்றோர்/பாதுகாவலர் 18 வயது நிரம்பியவராக இருக்க வேண்டும்.", "Guardian Age Rule"),
                ("girl_child", "has_girl_child_under_10", "bool_true", {"value": True}, "Applicant must be parent/guardian of a girl child under 10 years old.", "10 வயதுக்குட்பட்ட பெண் குழந்தையின் பெற்றோர் அல்லது பாதுகாவலராக இருக்க வேண்டும்.", "Girl Child Age Rule"),
            ],
            "documents": [
                ("Girl Child Birth Certificate", "பெண் குழந்தையின் பிறப்புச் சான்றிதழ்", "Verifies girl child is under 10 years at opening.", "குழந்தை 10 வயதிற்குட்பட்டவர் என்பதை உறுதி செய்ய.", True, "Original & Copy", "Issued by Municipal/Panchayat Registrar."),
                ("Parent / Guardian KYC (Aadhaar & PAN)", "பெற்றோர்/பாதுகாவலர் KYC ஆவணங்கள்", "Identity and address verification at Post Office or bank.", "அஞ்சலகம் அல்லது வங்கி KYC சரிபார்ப்பிற்கு.", True, "Original & Copy", "Required at account opening."),
            ],
            "ta": {
                "short_title": "பெண் குழந்தை கல்வி மற்றும் சேமிப்புத் திட்டம்",
                "description": "10 வயதுக்குட்பட்ட பெண் குழந்தையின் எதிர்கால கல்வி மற்றும் நலனுக்காக பெற்றோர் தொடங்கக்கூடிய மத்திய அரசின் சேமிப்புத் திட்டம்.",
                "eligibility_summary": "10 வயதுக்குட்பட்ட பெண் குழந்தையின் பெயரில் பெற்றோர் அல்லது சட்டப்பூர்வ பாதுகாவலர் தொடங்கலாம்.",
                "benefits_summary": "ஆண்டுக்கு ₹250 முதல் ₹1,50,000 வரை சேமிப்பு; பிரிவு 80C வரி விலக்கு மற்றும் அரசு அறிவிக்கும் வட்டி.",
                "application_process": "அருகிலுள்ள அஞ்சலகம் அல்லது அங்கீகரிக்கப்பட்ட வங்கிக் கிளையில் பிறப்புச் சான்றிதழுடன் கணக்கு தொடங்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-ESEVAI-014",
            "official_name": "Tamil Nadu e-Sevai Digital Citizen Certificates",
            "short_title": "TN e-Sevai Certificate Services",
            "slug": "tn-esevai-citizen-services",
            "description": "Official Tamil Nadu e-Governance Agency digital portal enabling citizens to apply online for Community, Income, Nativity, First Graduate, and Deserted Woman certificates required across welfare schemes.",
            "dept": "TN-SWWE",
            "category": "other-categories",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["All Tamil Nadu residents"],
            "eligibility_summary": "All residents of Tamil Nadu seeking verified revenue and welfare certificates needed for scholarship, housing, pension, and subsidy applications.",
            "age_requirements": "All residents",
            "income_requirements": "Not applicable",
            "occupation_requirements": "All citizens",
            "education_requirements": "No requirement",
            "other_conditions": "Nominal official service fee applies per certificate type; check exact fees on tnesevai.tn.gov.in.",
            "benefits_summary": "Digitally signed, QR-verifiable Tamil Nadu government certificates without multiple physical office visits.",
            "benefit_amount_text": "Official digital certificates for scheme applications",
            "application_process": "Register via Citizen Portal on tnesevai.tn.gov.in or visit any nearby Common Service / e-Sevai Centre.",
            "official_application_url": "https://tnega.tn.gov.in/",
            "official_information_url": "https://www.tn.gov.in/",
            "source_org": "Tamil Nadu e-Governance Agency (TNeGA)",
            "benefit_calc_config": None,
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Available to residents of Tamil Nadu.", "தமிழ்நாட்டில் வசிப்பவர்களுக்குப் பொருந்தும்.", "TNeGA Service Scope"),
            ],
            "documents": [
                ("Aadhaar Card & Smart Ration Card", "ஆதார் & ஸ்மார்ட் குடும்ப அட்டை", "Required for citizen e-Sevai registration and address check.", "இ-சேவை பதிவு மற்றும் முகவரி சரிபார்ப்பிற்கு.", True, "PDF, JPG", "Keep mobile number linked for OTP."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு இ-சேவை குடிமக்கள் சான்றிதழ் சேவைகள்",
                "description": "நலத்திட்ட விண்ணப்பங்களுக்குத் தேவையான வருமானம், சாதி, இருப்பிடம் மற்றும் முதல் பட்டதாரி சான்றிதழ்களை ஆன்லைனில் பெற உதவும் தமிழ்நாடு அரசு சேவை.",
                "eligibility_summary": "தமிழ்நாட்டில் வசிக்கும் அனைத்து குடிமக்களும் பயன்படுத்தலாம்.",
                "benefits_summary": "QR குறியீட்டுடன் கூடிய டிஜிட்டல் அரசுச் சான்றிதழ்கள்.",
                "application_process": "tnesevai.tn.gov.in அல்லது அருகிலுள்ள இ-சேவை மையத்தில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        # --- 8 NEW VERIFIED SCHEMES ---
        {
            "scheme_code": "TN-PMS-SCST-015",
            "official_name": "Tamil Nadu Post-Matric Scholarship for SC / SCA / ST Students",
            "short_title": "TN SC/ST Post-Matric Scholarship",
            "slug": "tn-sc-st-post-matric-scholarship",
            "description": "Centrally sponsored and state-administered scholarship supporting SC, SCA, and ST students in Tamil Nadu pursuing post-matriculation, diploma, undergraduate, postgraduate, and doctoral courses.",
            "dept": "TN-HE",
            "category": "education",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["SC / SCA / ST students", "Low-income higher education students"],
            "eligibility_summary": "Tamil Nadu resident SC/SCA/ST students pursuing recognized post-matric courses with annual family income not exceeding ₹2,50,000.",
            "age_requirements": "Post-matriculation student age",
            "income_requirements": "Annual family income not exceeding ₹2,50,000",
            "occupation_requirements": "Student",
            "education_requirements": "Passed Class 10+; enrolled in Class 11/12, ITI, Diploma, UG, PG, or Ph.D.",
            "other_conditions": "Requires valid Community Certificate and current-year Income Certificate verified through college nodal officer.",
            "benefits_summary": "Full coverage of compulsory non-refundable tuition/academic fees plus monthly day-scholar or hosteller maintenance allowance via DBT.",
            "benefit_amount_text": "Compulsory fee reimbursement + monthly maintenance allowance",
            "application_process": "Apply through your college scholarship nodal officer via the Tamil Nadu State Scholarship Portal / NSP.",
            "official_application_url": "https://www.tn.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "Adi Dravidar & Tribal Welfare Dept., TN / myScheme",
            "benefit_calc_config": None,
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Applicant must be domiciled in Tamil Nadu.", "தமிழ்நாட்டில் வசிப்பவராக இருக்க வேண்டும்.", "TN Post-Matric Guidelines"),
                ("occ_student", "occupation", "eq", {"value": "student"}, "Applicant must be an enrolled student.", "கல்வி பயிலும் மாணவராக இருக்க வேண்டும்.", "Student Status Rule"),
                ("edu_postmatric", "education_level", "in", {"value": ["8th_to_10th", "12th_pass", "diploma_iti", "undergraduate", "postgraduate"]}, "Must have completed at least Class 10 / post-matric entry.", "மெட்ரிக் படிப்பிற்குப் பிந்தைய உயர்கல்வி பயில்பவராக இருக்க வேண்டும்.", "Post-Matric Level Rule"),
                ("income_250k", "annual_income", "lte", {"value": 250000}, "Annual family income must not exceed ₹2,50,000.", "குடும்ப ஆண்டு வருமானம் ₹2,50,000-க்கு மிகாமல் இருக்க வேண்டும்.", "Income Ceiling Rule"),
            ],
            "documents": [
                ("SC / SCA / ST Community Certificate", "சாதிச் சான்றிதழ்", "Verifies category eligibility.", "சமூகப் பிரிவு தகுதியை உறுதி செய்ய.", True, "PDF", "Digital e-Sevai certificate."),
                ("Income Certificate", "வருமானச் சான்றிதழ்", "Confirms annual parental income ≤ ₹2,50,000.", "ஆண்டு வருமானம் ₹2.5 லட்சத்திற்குள் உள்ளதை உறுதி செய்ய.", True, "PDF", "Issued by Tahsildar."),
                ("Bonafide & Fee Receipt", "மாணவர் சான்றிதழ் & கட்டண ரசீது", "Confirms admission and compulsory fee structure.", "கல்லூரி சேர்க்கை மற்றும் கட்டண விவரங்களுக்கு.", True, "PDF", "Issued by institution."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு SC/ST உயர்கல்வி உதவித்தொகை திட்டம்",
                "description": "10-ம் வகுப்புக்குப் பிறகு டிப்ளோமா, இளங்கலை, முதுகலை மற்றும் ஆராய்ச்சிப் படிப்பு பயிலும் SC/SCA/ST மாணவர்களுக்கு கல்வி கட்டணம் மற்றும் மாதாந்திர உதவித்தொகை வழங்கும் திட்டம்.",
                "eligibility_summary": "தமிழ்நாட்டைச் சேர்ந்த SC/SCA/ST மாணவர்கள், குடும்ப ஆண்டு வருமானம் ₹2,50,000-க்குள் உள்ளவர்கள்.",
                "benefits_summary": "கட்டாயக் கல்வி கட்டணம் முழுமையாகத் திரும்பப் பெறுதல் மற்றும் மாதாந்திர பராமரிப்பு உதவித்தொகை.",
                "application_process": "கல்லூரி உதவித்தொகை ஒருங்கிணைப்பு அலுவலர் மூலம் தமிழ்நாடு மாநில உதவித்தொகை இணையதளத்தில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-PMS-BCMBC-016",
            "official_name": "Tamil Nadu Post-Matric Scholarship for BC / MBC / DNC Students",
            "short_title": "TN BC/MBC Post-Matric Scholarship",
            "slug": "tn-bc-mbc-post-matric-scholarship",
            "description": "State scholarship by the Backward Classes, Most Backward Classes and Minorities Welfare Department providing tuition fee concessions, exam fee reimbursement, and maintenance allowances for BC/MBC/DNC students.",
            "dept": "TN-HE",
            "category": "education",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["BC / MBC / DNC students", "Higher education students"],
            "eligibility_summary": "Tamil Nadu native BC/MBC/DNC students pursuing ITI, Polytechnic, UG, PG, or professional courses with annual family income up to ₹2,50,000.",
            "age_requirements": "Post-matric student age",
            "income_requirements": "Annual parental income up to ₹2,50,000",
            "occupation_requirements": "Student",
            "education_requirements": "Enrolled in ITI, Diploma, UG, PG, or Ph.D. after Class 10",
            "other_conditions": "Applies to regular courses in recognized government, aided, or self-financing institutions.",
            "benefits_summary": "Tuition and special/examination fee reimbursement plus maintenance allowance directly transferred to student bank account.",
            "benefit_amount_text": "Fee waiver/reimbursement + maintenance allowance",
            "application_process": "Apply through your college nodal officer on the Tamil Nadu State Scholarship Portal.",
            "official_application_url": "https://www.tn.gov.in/",
            "official_information_url": "https://www.tn.gov.in/",
            "source_org": "BC, MBC & Minorities Welfare Dept., Govt. of Tamil Nadu",
            "benefit_calc_config": None,
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Must be a native/resident of Tamil Nadu.", "தமிழ்நாட்டில் வசிப்பவராக இருக்க வேண்டும்.", "BC/MBC Welfare Guidelines"),
                ("occ_student", "occupation", "eq", {"value": "student"}, "Applicant must be an enrolled student.", "மாணவராக இருக்க வேண்டும்.", "Enrollment Rule"),
                ("edu_postmatric", "education_level", "in", {"value": ["8th_to_10th", "12th_pass", "diploma_iti", "undergraduate", "postgraduate"]}, "Pursuing post-matriculation higher/technical education.", "10-ம் வகுப்புக்குப் பிந்தைய படிப்பு.", "Academic Level Rule"),
                ("income_250k", "annual_income", "lte", {"value": 250000}, "Annual parental income must not exceed ₹2,50,000.", "பெற்றோர் ஆண்டு வருமானம் ₹2,50,000-க்கு மிகாமல் இருக்க வேண்டும்.", "Income Rule"),
            ],
            "documents": [
                ("BC / MBC / DNC Community Certificate", "சமூகச் சான்றிதழ்", "Verifies BC/MBC/DNC eligibility.", "சமூகப் பிரிவை உறுதி செய்ய.", True, "PDF", "Digital e-Sevai certificate."),
                ("Income Certificate & Bank Passbook", "வருமானச் சான்றிதழ் & வங்கி கணக்கு", "Verifies parental income and DBT bank account.", "வருமானம் மற்றும் வங்கி இணைப்பு சரிபார்ப்பிற்கு.", True, "PDF", "Tahsildar-issued income certificate."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு BC/MBC/DNC உயர்கல்வி உதவித்தொகை திட்டம்",
                "description": "பிற்படுத்தப்பட்ட, மிகவும் பிற்படுத்தப்பட்ட மற்றும் சீர்மரபினர் வகுப்பு மாணவர்களுக்கு உயர்கல்வி கட்டண சலுகை மற்றும் உதவித்தொகை வழங்கும் திட்டம்.",
                "eligibility_summary": "தமிழ்நாட்டைச் சேர்ந்த BC/MBC/DNC மாணவர்கள், ஆண்டு வருமானம் ₹2,50,000-க்குள் உள்ளவர்கள்.",
                "benefits_summary": "கல்விக் கட்டண சலுகை, தேர்வுக் கட்டணம் மற்றும் பராமரிப்பு உதவித்தொகை.",
                "application_process": "கல்லூரி ஒருங்கிணைப்பு அலுவலர் மூலம் தமிழ்நாடு மாநில உதவித்தொகை இணையதளத்தில் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-UHA-017",
            "official_name": "National Urban Housing Assistance Scheme (PMAY-U)",
            "short_title": "Urban Housing Assistance",
            "slug": "national-urban-housing-scheme",
            "description": "Ministry of Housing and Urban Affairs mission supporting urban Economically Weaker Section (EWS), Low Income Group (LIG), and Middle Income Group households without a pucca house to build or purchase affordable urban housing.",
            "dept": "GOI-HOUSING",
            "category": "housing",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Urban EWS/LIG families", "Families without a pucca house"],
            "eligibility_summary": "Urban resident families not owning a pucca house anywhere in India, with EWS income up to ₹3,00,000/year or LIG up to ₹6,00,000/year.",
            "age_requirements": "Adult head of household (18+)",
            "income_requirements": "EWS up to ₹3,00,000/year; LIG ₹3,00,001 to ₹6,00,000/year (verify MIG slabs on pmaymis.gov.in)",
            "occupation_requirements": "Open to eligible urban households",
            "education_requirements": "No educational requirement",
            "other_conditions": "Beneficiary family must not own a pucca house anywhere in India; implemented in TN urban local bodies via TNUHDB.",
            "benefits_summary": "Financial assistance / interest subsidy across Beneficiary-Led Construction (BLC), AHP, and Interest Subsidy verticals (up to ₹2.50 lakh under eligible BLC/PMAY-U 2.0 terms).",
            "benefit_amount_text": "Up to ₹2,50,000 urban housing support (verify vertical terms on pmaymis.gov.in)",
            "application_process": "Apply online via pmaymis.gov.in / pmay-urban.gov.in or through your Municipal Corporation / Urban Local Body office.",
            "official_application_url": "https://pmaymis.gov.in/",
            "official_information_url": "https://pmay-urban.gov.in/",
            "source_org": "Ministry of Housing & Urban Affairs / myScheme",
            "benefit_calc_config": None,
            "rules": [
                ("urban_area", "residence_type", "eq", {"value": "urban"}, "Household must reside in an urban municipality or corporation area.", "நகராட்சி அல்லது மாநகராட்சி பகுதியில் வசிப்பவராக இருக்க வேண்டும்.", "PMAY-U Urban Scope"),
                ("age_min_18", "age", "gte", {"value": 18}, "Adult applicant (18+).", "விண்ணப்பதாரர் 18 வயது நிரம்பியவராக இருக்க வேண்டும்.", "PMAY-U Adult Rule"),
                ("income_600k", "annual_income", "lte", {"value": 600000}, "EWS/LIG household income up to ₹6,00,000/year (verify MIG eligibility separately on portal).", "குடும்ப ஆண்டு வருமானம் ₹6,00,000-க்குள் இருக்க வேண்டும் (EWS/LIG).", "PMAY-U EWS/LIG Rule"),
            ],
            "documents": [
                ("Aadhaar & Family Identity Proof", "ஆதார் & குடும்ப அடையாள ஆவணம்", "Mandatory KYC and non-duplication check.", "அடையாளம் மற்றும் குடும்ப சரிபார்ப்பிற்கு.", True, "PDF", "Required for all adult family members."),
                ("Income Proof & Urban Land/Patta (for BLC)", "வருமானச் சான்றிதழ் & நகர்ப்புற மனை ஆவணம்", "Verifies EWS/LIG category and site ownership.", "வருமானப் பிரிவு மற்றும் மனை உரிமையை உறுதி செய்ய.", True, "PDF", "Issued by revenue/municipal authority."),
            ],
            "ta": {
                "short_title": "தேசிய நகர்ப்புற வீட்டுவசதி உதவித் திட்டம்",
                "description": "நகர்ப்புறங்களில் சொந்த கான்கிரீட் வீடு இல்லாத குறைந்த மற்றும் நடுத்தர வருமானக் குடும்பங்களுக்கு வீடு கட்ட அல்லது வாங்க நிதி உதவி வழங்கும் மத்திய அரசுத் திட்டம்.",
                "eligibility_summary": "நகராட்சி/மாநகராட்சி பகுதியில் வசிக்கும், சொந்த கான்கிரீட் வீடு இல்லாத EWS/LIG குடும்பங்கள் (₹6 லட்சத்திற்குள்).",
                "benefits_summary": "தகுதியான பிரிவுகளுக்கு ₹2.50 லட்சம் வரை வீட்டுவசதி மானியம் / வட்டி மானியம்.",
                "application_process": "pmaymis.gov.in இணையதளம் அல்லது உள்ளூர் நகராட்சி/மாநகராட்சி அலுவலகம் மூலம் விண்ணப்பிக்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-CFBI-018",
            "official_name": "National Crop Loss Insurance Scheme (Fasal Bima)",
            "short_title": "National Crop Insurance Scheme",
            "slug": "national-crop-insurance-scheme",
            "description": "Government-sponsored agricultural crop insurance scheme protecting farmers against crop yield loss from natural calamities, pests, diseases, prevented sowing, and post-harvest damage.",
            "dept": "GOI-AGRI",
            "category": "agriculture-farmers",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Loanee and non-loanee farmers", "Tenant/sharecropper farmers"],
            "eligibility_summary": "Farmers growing notified crops in notified areas during Kharif or Rabi seasons with valid land cultivation/tenancy records.",
            "age_requirements": "Adult cultivator (18+)",
            "income_requirements": "No income ceiling",
            "occupation_requirements": "Farmer / cultivator",
            "education_requirements": "No educational requirement",
            "other_conditions": "Must enroll before the notified seasonal cut-off date for the specific crop and district.",
            "benefits_summary": "Heavily subsidized crop insurance: farmers pay at most 2% premium for Kharif food/oilseeds, 1.5% for Rabi crops, and 5% for annual commercial/horticultural crops.",
            "benefit_amount_text": "Subsidized crop loss insurance (1.5%–5% farmer premium cap)",
            "application_process": "Enroll via pmfby.gov.in, your cooperative/crop loan bank branch, or nearest CSC/e-Sevai centre before seasonal cut-off.",
            "official_application_url": "https://pmfby.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "National Crop Insurance Portal (PMFBY) / myScheme",
            "benefit_calc_config": None,
            "rules": [
                ("is_farmer", "is_farmer", "bool_true", {"value": True}, "Applicant must be actively cultivating agricultural land.", "விண்ணப்பதாரர் விவசாய சாகுபடி செய்பவராக இருக்க வேண்டும்.", "PMFBY Cultivator Rule"),
                ("age_min_18", "age", "gte", {"value": 18}, "Applicant must be an adult (18+).", "18 வயது நிரம்பியவராக இருக்க வேண்டும்.", "PMFBY Adult Rule"),
            ],
            "documents": [
                ("Land Patta / Chitta / Tenancy Agreement", "நில பட்டா / சிட்டா / குத்தகை ஒப்பந்தம்", "Verifies cultivated crop area.", "சாகுபடி நிலப் பரப்பை உறுதி செய்ய.", True, "PDF", "Required with sowing certificate / Adangal."),
                ("Aadhaar & Bank Passbook", "ஆதார் & வங்கி கணக்குப் புத்தகம்", "For claim settlement via DBT.", "இழப்பீட்டுத் தொகை வங்கியில் வரவு வைக்க.", True, "PDF", "Ensure bank IFSC is active."),
            ],
            "ta": {
                "short_title": "தேசிய பயிர் காப்பீட்டுத் திட்டம்",
                "description": "இயற்கை பேரிடர், பூச்சி தாக்குதல் மற்றும் வறட்சியால் ஏற்படும் பயிர் இழப்புகளிலிருந்து விவசாயிகளைப் பாதுகாக்கும் அரசு பயிர் காப்பீட்டுத் திட்டம்.",
                "eligibility_summary": "அறிவிக்கப்பட்ட பகுதிகளில் பயிர் சாகுபடி செய்யும் அனைத்து விவசாயிகள் மற்றும் குத்தகை விவசாயிகள்.",
                "benefits_summary": "மிகக் குறைந்த காப்பீட்டுக் கட்டணம் (காரீப் 2%, ரபி 1.5%, தோட்டக்கலை 5%); மீதமுள்ள தொகை அரசு மானியம்.",
                "application_process": "pmfby.gov.in, தொடக்க வேளாண்மை கூட்டுறவு வங்கி அல்லது இ-சேவை மையம் மூலம் பருவ காலத்திற்குள் பதிவு செய்யலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "TN-MNFS-019",
            "official_name": "Tamil Nadu Maternal Nutrition & Financial Support Scheme",
            "short_title": "TN Maternal Nutrition Support",
            "slug": "tn-maternal-nutrition-support",
            "description": "Tamil Nadu Health & Family Welfare maternity assistance programme (converged with central maternity support) providing up to ₹18,000 financial aid across pregnancy/immunisation milestones plus two maternal nutrition kits.",
            "dept": "TN-HFW",
            "category": "healthcare",
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "beneficiary_groups": ["Pregnant and lactating women"],
            "eligibility_summary": "Pregnant women in Tamil Nadu aged 19 years or above registered on the PICME portal (applicable up to first two deliveries, subject to official eligibility norms).",
            "age_requirements": "19 years and above",
            "income_requirements": "Economically vulnerable households (verify exclusions at primary health centre)",
            "occupation_requirements": "Expectant / lactating mother",
            "education_requirements": "No educational requirement",
            "other_conditions": "Must register pregnancy early through Village Health Nurse (VHN) / Urban Health Nurse (UHN) to receive PICME ID.",
            "benefits_summary": "Up to ₹18,000 disbursed in structured stages plus two nutritional kits containing health mix, iron syrup, dates, protein biscuits, and ghee.",
            "benefit_amount_text": "Up to ₹18,000 + 2 Maternal Nutrition Kits",
            "application_process": "Register via PICME portal or nearest Government Primary Health Centre / VHN / Anganwadi worker.",
            "official_application_url": "https://www.tn.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "Health & Family Welfare Dept., Govt. of Tamil Nadu",
            "benefit_calc_config": {
                "type": "max_limit",
                "max_limit": 18000,
                "formula_description": "Total stage-wise maternity assistance ceiling = ₹18,000 across ANC, institutional delivery, and child immunisation milestones (plus 2 nutrition kits).",
                "assumptions": ["Applicable for up to the first two live births with timely PICME registration."],
            },
            "rules": [
                ("state_tn", "state", "eq", {"value": "Tamil Nadu"}, "Registered under Tamil Nadu health services.", "தமிழ்நாட்டில் வசிக்கும் கர்ப்பிணிப் பெண்ணாக இருக்க வேண்டும்.", "TN Maternal Health Rule"),
                ("gender_female", "gender", "eq", {"value": "female"}, "Applies to expectant/lactating mothers.", "கர்ப்பிணி மற்றும் பாலூட்டும் தாய்மார்களுக்குப் பொருந்தும்.", "Beneficiary Rule"),
                ("age_min_19", "age", "gte", {"value": 19}, "Expectant mother must be 19 years or older.", "குறைந்தபட்ச வயது 19 நிரம்பியிருக்க வேண்டும்.", "Age Threshold"),
                ("expectant", "is_expectant_mother", "bool_true", {"value": True}, "Applicant must be assessing maternity support for pregnancy/postnatal care.", "மகப்பேறு உதவிக்குத் தகுதியான கர்ப்பிணி / தாய்.", "Maternity Scope"),
            ],
            "documents": [
                ("PICME Registration Number & Mother-Child Card", "PICME பதிவு எண் & தாய்-சேய் நல அட்டை", "Tracks antenatal checkups and immunisation milestones.", "மருத்துவப் பரிசோதனை மற்றும் தடுப்பூசி நிலைகளைப் பதிவு செய்ய.", True, "Digital / Card", "Obtain from local VHN / PHC."),
                ("Aadhaar & Bank Passbook", "ஆதார் & வங்கி கணக்குப் புத்தகம்", "For installment-based DBT disbursements.", "தவணை நிதி நேரடியாக வங்கியில் வரவு வைக்க.", True, "PDF, Copy", "Aadhaar-linked account in mother's name."),
            ],
            "ta": {
                "short_title": "தமிழ்நாடு மகப்பேறு ஊட்டச்சத்து மற்றும் நிதி உதவித் திட்டம்",
                "description": "கர்ப்பிணிப் பெண்களின் ஊட்டச்சத்து மற்றும் மருத்துவப் பராமரிப்பிற்காக ₹18,000 வரை நிதி உதவியும் 2 ஊட்டச்சத்து பெட்டகங்களும் வழங்கும் திட்டம்.",
                "eligibility_summary": "தமிழ்நாட்டில் PICME பதிவு பெற்ற 19 வயதுக்கு மேற்பட்ட கர்ப்பிணி மற்றும் பாலூட்டும் தாய்மார்கள் (முதல் இரு பிரசவங்களுக்கு).",
                "benefits_summary": "படிப்படியாக ₹18,000 வரை நிதி உதவி மற்றும் 2 மகப்பேறு ஊட்டச்சத்து பெட்டகங்கள்.",
                "application_process": "அருகிலுள்ள அரசு ஆரம்ப சுகாதார நிலையம் அல்லது கிராம சுகாதார செவிலியர் மூலம் PICME பதிவு செய்யவும்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-ARTISAN-020",
            "official_name": "National Traditional Artisan Toolkit & Credit Support Scheme",
            "short_title": "Traditional Artisan Toolkit & Loan",
            "slug": "traditional-artisan-toolkit-scheme",
            "description": "Central sector MSME scheme supporting traditional artisans and craftspeople (carpenters, blacksmiths, potters, goldsmiths, tailors, masons, weavers, cobblers) with skill certification, ₹15,000 toolkit grant, and concessional credit.",
            "dept": "GOI-SJ",
            "category": "employment-skills",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Traditional artisans", "Self-employed craftspeople"],
            "eligibility_summary": "Artisans aged 18 years or above working with hands and tools in one of the notified traditional trades, not in government service.",
            "age_requirements": "18 years and above",
            "income_requirements": "Not applicable; one member per family eligible",
            "occupation_requirements": "Traditional artisan / craftsperson",
            "education_requirements": "No formal educational requirement",
            "other_conditions": "Excludes government employees and their family members; requires Gram Panchayat / ULB verification.",
            "benefits_summary": "Official Artisan ID card, 5–15 days skill training with stipend, toolkit incentive up to ₹15,000, and collateral-free enterprise loan up to ₹3,00,000 (₹1L + ₹2L) at 5% concessional interest.",
            "benefit_amount_text": "₹15,000 toolkit grant + up to ₹3,00,000 concessional credit",
            "application_process": "Register through any Common Service / e-Sevai Centre with Aadhaar biometric authentication.",
            "official_application_url": "https://www.myscheme.gov.in/",
            "official_information_url": "https://www.india.gov.in/",
            "source_org": "Ministry of MSME / myScheme",
            "benefit_calc_config": None,
            "rules": [
                ("age_min_18", "age", "gte", {"value": 18}, "Artisan must be 18 years or older.", "கைவினைஞர் 18 வயது நிரம்பியவராக இருக்க வேண்டும்.", "Artisan Age Rule"),
                ("occ_artisan", "occupation", "eq", {"value": "artisan"}, "Must be engaged in a traditional hands-on craft or trade.", "பாரம்பரிய கைவினைத் தொழில் செய்பவராக இருக்க வேண்டும்.", "Artisan Trade Rule"),
                ("not_govt_emp", "employment_status", "neq", {"value": "govt_employee"}, "Government employees and immediate family are excluded.", "அரசு ஊழியர்களுக்குப் பொருந்தாது.", "Exclusion Rule"),
            ],
            "documents": [
                ("Aadhaar & Smart Ration Card", "ஆதார் & குடும்ப அட்டை", "Verifies identity and one-per-family rule.", "அடையாளம் மற்றும் குடும்ப சரிபார்ப்பிற்கு.", True, "Biometric at CSC", "Mobile must be linked to Aadhaar."),
                ("Bank Account Details", "வங்கி கணக்கு விவரங்கள்", "For training stipend, toolkit voucher, and loan credit.", "பயிற்சி உதவித்தொகை மற்றும் கடன் வசதிக்கு.", True, "PDF, Copy", "Active savings account."),
            ],
            "ta": {
                "short_title": "தேசிய பாரம்பரிய கைவினைஞர் கருவித்தொகுப்பு & கடன் திட்டம்",
                "description": "தச்சர், கொல்லர், குயவர், தையல்காரர், கொத்தனார் உள்ளிட்ட பாரம்பரிய கைவினைஞர்களுக்கு பயிற்சி, ₹15,000 கருவி மானியம் மற்றும் குறைந்த வட்டி கடன் வழங்கும் திட்டம்.",
                "eligibility_summary": "18 வயது நிரம்பிய, அறிவிக்கப்பட்ட பாரம்பரிய கைவினைத் தொழிலில் ஈடுபட்டுள்ளவர்கள்.",
                "benefits_summary": "அடையாள அட்டை, பயிற்சி உதவித்தொகை, ₹15,000 கருவித்தொகுப்பு மானியம் மற்றும் ₹3 லட்சம் வரை கடன்.",
                "application_process": "அருகிலுள்ள இ-சேவை / CSC மையத்தில் ஆதாருடன் பதிவு செய்யலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-SCSS-021",
            "official_name": "Senior Citizen Regular Income Savings Scheme (SCSS)",
            "short_title": "Senior Citizen Savings Scheme",
            "slug": "senior-citizen-savings-scheme",
            "description": "Government-backed small savings investment scheme operated via India Post and authorized banks providing safe, regular quarterly interest income to senior citizens aged 60 and above.",
            "dept": "GOI-FIN",
            "category": "senior-citizens",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Senior citizens (60+)", "Retirees (55–60 under VRS norms)"],
            "eligibility_summary": "Resident Indian citizens aged 60 years or above (or retired civilian employees aged 55–60 within prescribed timelines).",
            "age_requirements": "60 years and above",
            "income_requirements": "No income ceiling; deposit ₹1,000 to maximum statutory limit",
            "occupation_requirements": "Senior citizen / retired",
            "education_requirements": "No educational requirement",
            "other_conditions": "5-year tenure (extendable by 3 years); Section 80C tax deduction applicable per Income Tax rules.",
            "benefits_summary": "Sovereign-backed quarterly interest payouts at government-notified rates (verify current quarterly rate and maximum deposit cap on nsiindia.gov.in).",
            "benefit_amount_text": "Quarterly sovereign-backed interest payouts (Section 80C eligible)",
            "application_process": "Open an account at any India Post Office or authorized public/private bank branch with KYC and age proof.",
            "official_application_url": "https://www.nsiindia.gov.in/",
            "official_information_url": "https://www.india.gov.in/",
            "source_org": "National Savings Institute / India.gov.in",
            "benefit_calc_config": None,
            "rules": [
                ("age_min_60", "age", "gte", {"value": 60}, "Applicant must be 60 years or older (55+ for eligible retirees).", "விண்ணப்பதாரர் 60 வயது அல்லது அதற்கு மேற்பட்டவராக இருக்க வேண்டும்.", "SCSS Age Rule"),
            ],
            "documents": [
                ("Age Proof, Aadhaar & PAN", "வயது சான்று, ஆதார் & PAN", "Standard KYC and senior age verification.", "வயது மற்றும் வங்கி KYC சரிபார்ப்பிற்கு.", True, "Original & Copy", "Carry passport photos to Post Office/bank."),
            ],
            "ta": {
                "short_title": "மூத்த குடிமக்கள் நிரந்தர வருமான சேமிப்புத் திட்டம்",
                "description": "60 வயது மற்றும் அதற்கு மேற்பட்ட மூத்த குடிமக்களுக்கு பாதுகாப்பான காலாண்டு வட்டி வருமானம் வழங்கும் மத்திய அரசு சேமிப்புத் திட்டம்.",
                "eligibility_summary": "60 வயது நிரம்பிய இந்தியக் குடிமக்கள் (அஞ்சலகம் அல்லது அங்கீகரிக்கப்பட்ட வங்கிகளில் தொடங்கலாம்).",
                "benefits_summary": "அரசு உத்தரவாதத்துடன் காலாண்டு வட்டி வருமானம் மற்றும் பிரிவு 80C வரிச் சலுகை.",
                "application_process": "அருகிலுள்ள அஞ்சலகம் அல்லது வங்கிக் கிளையில் KYC ஆவணங்களுடன் கணக்கு தொடங்கலாம்.",
            },
            "faqs": [],
        },
        {
            "scheme_code": "GOI-USSP-022",
            "official_name": "Unorganised Sector Voluntary Retirement Pension Scheme",
            "short_title": "Unorganised Sector Pension",
            "slug": "unorganised-sector-pension-scheme",
            "description": "Voluntary contributory pension scheme targeted at unorganised sector workers aged 18 to 40 years, providing a guaranteed monthly pension between ₹1,000 and ₹5,000 after reaching age 60.",
            "dept": "GOI-FIN",
            "category": "social-welfare",
            "government_level": "central",
            "state_applicability": "All India (including Tamil Nadu)",
            "beneficiary_groups": ["Unorganised sector workers", "Young earners (18–40)"],
            "eligibility_summary": "Indian citizens aged 18 to 40 years with a savings bank or post office account who are not income tax payers.",
            "age_requirements": "18 to 40 years at entry",
            "income_requirements": "Must not be an income tax payer",
            "occupation_requirements": "Private, self-employed, artisan, farmer, or informal worker",
            "education_requirements": "No educational requirement",
            "other_conditions": "Monthly contribution depends on joining age and chosen pension slab (₹1,000 to ₹5,000/month at age 60).",
            "benefits_summary": "Guaranteed monthly pension of ₹1,000, ₹2,000, ₹3,000, ₹4,000, or ₹5,000 starting at age 60, with spouse continuation and corpus return options.",
            "benefit_amount_text": "Guaranteed ₹1,000–₹5,000 / month pension from age 60",
            "application_process": "Enroll through your bank branch, net banking, or India Post savings account.",
            "official_application_url": "https://www.india.gov.in/",
            "official_information_url": "https://www.myscheme.gov.in/",
            "source_org": "Department of Financial Services / myScheme",
            "benefit_calc_config": None,
            "rules": [
                ("age_min_18", "age", "gte", {"value": 18}, "Joining age must be at least 18 years.", "குறைந்தபட்ச வயது 18.", "Entry Age Min"),
                ("age_max_40", "age", "lte", {"value": 40}, "Joining age must be 40 years or below.", "சேரும்போது வயது 40-க்குள் இருக்க வேண்டும்.", "Entry Age Max"),
                ("not_taxpayer", "employment_status", "neq", {"value": "govt_employee"}, "Must not be an income tax payer / regular government service pensioner.", "வருமான வரி செலுத்துபவராக இருக்கக் கூடாது.", "Non-Taxpayer Rule"),
            ],
            "documents": [
                ("Savings Bank Account & Aadhaar", "சேமிப்பு வங்கி கணக்கு & ஆதார்", "Auto-debit of monthly pension contribution.", "மாதாந்திர பங்களிப்பு பிடித்தத்திற்காக.", True, "Bank KYC", "Verify mobile number for SMS alerts."),
            ],
            "ta": {
                "short_title": "அமைப்புசாரா தொழிலாளர் விருப்ப ஓய்வூதியத் திட்டம்",
                "description": "18 முதல் 40 வயதுடைய அமைப்புசாரா தொழிலாளர்களுக்கு 60 வயதுக்குப் பிறகு மாதம் ₹1,000 முதல் ₹5,000 வரை உத்தரவாத ஓய்வூதியம் வழங்கும் திட்டம்.",
                "eligibility_summary": "18–40 வயதுடைய, வங்கிக் கணக்கு கொண்ட, வருமான வரி செலுத்தாத இந்தியக் குடிமக்கள்.",
                "benefits_summary": "60 வயதுக்குப் பிறகு மாதம் ₹1,000–₹5,000 உத்தரவாத ஓய்வூதியம்.",
                "application_process": "உங்கள் வங்கிக் கிளை அல்லது அஞ்சலக சேமிப்புக் கணக்கு மூலம் பதிவு செய்யலாம்.",
            },
            "faqs": [],
        },
    ]

    for item in schemes_data:
        existing = db.query(Scheme).filter(Scheme.scheme_code == item["scheme_code"]).first()
        if existing:
            continue

        dept = departments[item["dept"]]
        cat = categories[item["category"]]
        scheme = Scheme(
            scheme_code=item["scheme_code"],
            official_name=item["official_name"],
            short_title=item["short_title"],
            slug=item["slug"],
            description=item["description"],
            department_id=dept.id,
            category_id=cat.id,
            government_level=item["government_level"],
            state_applicability=item["state_applicability"],
            beneficiary_groups=item["beneficiary_groups"],
            eligibility_summary=item["eligibility_summary"],
            age_requirements=item["age_requirements"],
            income_requirements=item["income_requirements"],
            occupation_requirements=item["occupation_requirements"],
            education_requirements=item["education_requirements"],
            other_conditions=item["other_conditions"],
            benefits_summary=item["benefits_summary"],
            benefit_amount_text=item["benefit_amount_text"],
            application_process=item["application_process"],
            official_application_url=item["official_application_url"],
            official_information_url=item["official_information_url"],
            scheme_status="active",
            source_publication_date=pub_date,
            last_verified_date=verified_date,
            verification_status="verified",
            is_published=True,
            current_version=1,
            benefit_calc_config=item["benefit_calc_config"],
        )
        db.add(scheme)
        db.flush()

        db.add(
            SchemeSource(
                scheme_id=scheme.id,
                source_url=item["official_information_url"],
                source_organisation=item["source_org"],
                source_type="official_portal",
                last_checked_date=verified_date,
                last_verified_date=verified_date,
                verification_status="verified",
                link_status="valid_official_domain",
                review_notes="Verified against official government portal documentation.",
                is_primary=True,
            )
        )

        db.add(
            SchemeVersion(
                scheme_id=scheme.id,
                version_number=1,
                snapshot={
                    "official_name": scheme.official_name,
                    "short_title": scheme.short_title,
                    "benefits_summary": scheme.benefits_summary,
                    "eligibility_summary": scheme.eligibility_summary,
                    "official_information_url": scheme.official_information_url,
                },
                changed_fields=["initial_verified_publication"],
                review_notes="Initial verified seed publication from official portal.",
                verification_status="verified",
            )
        )

        db.add(
            SchemeBenefit(
                scheme_id=scheme.id,
                benefit_type="primary",
                title_en=item["short_title"],
                title_ta=item["ta"]["short_title"],
                description_en=item["benefits_summary"],
                description_ta=item["ta"]["benefits_summary"],
                is_verified=True,
            )
        )

        for rule_key, field, op, expected, desc_en, desc_ta, ref in item["rules"]:
            db.add(
                SchemeEligibilityRule(
                    scheme_id=scheme.id,
                    rule_key=rule_key,
                    field_name=field,
                    operator=op,
                    expected_value=expected,
                    description_en=desc_en,
                    description_ta=desc_ta,
                    official_rule_reference=ref,
                    is_mandatory=True,
                    is_verified=True,
                )
            )

        for doc_en, doc_ta, why_en, why_ta, req, fmt, instr_en in item["documents"]:
            db.add(
                SchemeDocument(
                    scheme_id=scheme.id,
                    document_name_en=doc_en,
                    document_name_ta=doc_ta,
                    why_needed_en=why_en,
                    why_needed_ta=why_ta,
                    is_required=req,
                    accepted_formats=fmt,
                    instructions_en=instr_en,
                    instructions_ta=why_ta,
                )
            )

        ta = item["ta"]
        db.add(
            SchemeTranslation(
                scheme_id=scheme.id,
                language_code="ta",
                short_title=ta["short_title"],
                description=ta["description"],
                eligibility_summary=ta["eligibility_summary"],
                benefits_summary=ta["benefits_summary"],
                application_process=ta["application_process"],
                review_status="verified",
                reviewed_at=datetime.now(timezone.utc),
            )
        )

        db.add(
            SchemeUpdate(
                scheme_id=scheme.id,
                title_en=f"{item['short_title']} — Verified Guidelines Active",
                title_ta=f"{ta['short_title']} — சரிபார்க்கப்பட்ட வழிகாட்டுதல்கள்",
                summary_en=f"Official portal reference checked and verified for {item['official_name']}.",
                summary_ta=f"{ta['short_title']} திட்டத்தின் அதிகாரப்பூர்வ விவரங்கள் சரிபார்க்கப்பட்டன.",
                source_url=item["official_information_url"],
                published_date=pub_date,
                verified_date=verified_date,
                is_verified=True,
            )
        )

        for idx, (q_en, q_ta, a_en, a_ta) in enumerate(item.get("faqs", [])):
            db.add(
                SchemeFaq(
                    scheme_id=scheme.id,
                    question_en=q_en,
                    question_ta=q_ta,
                    answer_en=a_en,
                    answer_ta=a_ta,
                    display_order=idx + 1,
                )
            )


def _seed_support_articles(db: Session) -> None:
    articles = [
        (
            "how-eligibility-assessment-works",
            "eligibility",
            "How the Eligibility Assessment Works (Informational Only)",
            "தகுதி மதிப்பீடு எவ்வாறு செயல்படுகிறது (தகவலுக்காக மட்டுமே)",
            "URIMAIQ evaluates your voluntary profile answers against verified rules published in official scheme guidelines. Outcomes such as 'Appears eligible based on provided information' or 'More information required' help you prepare before visiting an official portal or e-Sevai centre. URIMAIQ does not issue official government eligibility decisions or approvals.",
            "நீங்கள் வழங்கும் விவரங்களை அதிகாரப்பூர்வ திட்ட விதிகளுடன் ஒப்பிட்டு URIMAIQ தகுதி மதிப்பீட்டை வழங்குகிறது. இது வழிகாட்டுதலுக்கு மட்டுமே; இறுதி அரசு முடிவோ ஒப்புதலோ அல்ல.",
            True,
            1,
        ),
        (
            "using-application-tracker-safely",
            "applications",
            "Using the Personal Application Tracker",
            "விண்ணப்ப கண்காணிப்பு வசதியைப் பயன்படுத்துவது எப்படி",
            "The Application Tracker lets you manually record schemes you are preparing for or have applied to on official portals (such as tn.gov.in, tnega.tn.gov.in, or myscheme.gov.in). Statuses in URIMAIQ are manually maintained by you for personal organization and do not connect live to government back-end servers.",
            "நீங்கள் அதிகாரப்பூர்வ இணையதளங்களில் சமர்ப்பித்த விண்ணப்பங்களின் நிலைகளை உங்கள் தனிப்பட்ட பதிவிற்காக இங்கே சேமிக்கலாம். இது அரசு இணையதளத்துடன் நேரடியாக இணைக்கப்படவில்லை.",
            True,
            2,
        ),
        (
            "document-checklist-privacy",
            "privacy",
            "Document Privacy & Why We Do Not Ask for Aadhaar Numbers",
            "ஆவணப் பாதுகாப்பு மற்றும் ஆதார் எண்கள் கேட்கப்படாததன் காரணம்",
            "URIMAIQ does not ask for your Aadhaar number, bank account number, or sensitive financial credentials to discover schemes or assess eligibility. Uploaded files in the document assistant are optional, stored only under your personal workspace, and can be permanently deleted by you at any time.",
            "திட்டங்களைக் கண்டறிய ஆதார் எண் அல்லது வங்கி கணக்கு விவரங்களை URIMAIQ கேட்பதில்லை. நீங்கள் பதிவேற்றும் ஆவணங்களை எப்போது வேண்டுமானாலும் நிரந்தரமாக நீக்கலாம்.",
            True,
            3,
        ),
        (
            "how-to-verify-official-sources",
            "schemes",
            "How Scheme Sources Are Verified",
            "திட்ட ஆதாரங்கள் எவ்வாறு சரிபார்க்கப்படுகின்றன",
            "Every scheme visible to citizens displays its official government portal link (such as tn.gov.in, myscheme.gov.in, or india.gov.in) and the last verification date. Unreviewed imports remain separated in the review queue until verified by an authorized reviewer.",
            "குடிமக்களுக்கு காட்டப்படும் ஒவ்வொரு திட்டமும் அதிகாரப்பூர்வ அரசு இணையதள இணைப்பு மற்றும் கடைசி சரிபார்ப்பு தேதியுடன் வெளியிடப்படுகிறது.",
            False,
            4,
        ),
    ]
    for slug, cat, t_en, t_ta, b_en, b_ta, is_faq, order in articles:
        if not db.query(SupportArticle).filter(SupportArticle.slug == slug).first():
            db.add(
                SupportArticle(
                    slug=slug,
                    category=cat,
                    title_en=t_en,
                    title_ta=t_ta,
                    body_en=b_en,
                    body_ta=b_ta,
                    is_faq=is_faq,
                    display_order=order,
                )
            )
