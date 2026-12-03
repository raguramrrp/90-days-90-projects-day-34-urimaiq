import io
import json
from datetime import date, timedelta
from app.core.config import settings


def _login(client, email: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _register_citizen(client, email: str, full_name: str = "Ananya Krishnan") -> str:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": full_name,
            "preferred_language": "en",
            "state": "Tamil Nadu",
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


def test_health_and_real_stats(client):
    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    stats = client.get("/api/v1/schemes/stats")
    assert stats.status_code == 200
    data = stats.json()
    assert data["verified_schemes_count"] >= 22
    assert data["categories_count"] == 12
    assert data["authenticated"] is False

    stats_tn = client.get("/api/v1/schemes/stats", params={"state": "Tamil Nadu"}).json()
    stats_all_india = client.get("/api/v1/schemes/stats", params={"state": "All India"}).json()
    assert stats_tn["verified_schemes_count"] == 22
    assert stats_all_india["verified_schemes_count"] == 9
    assert stats_all_india["verified_schemes_count"] < stats_tn["verified_schemes_count"]


def test_auth_password_reset_export_and_privacy(client):
    token = _register_citizen(client, "citizen.privacy@example.com", "Karthik S")
    headers = {"Authorization": f"Bearer {token}"}

    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["roles"] == ["citizen"]

    # Password reset flow
    req_reset = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "citizen.privacy@example.com"},
    )
    assert req_reset.status_code == 200
    raw_token = req_reset.json()["local_dev_reset_token"]
    conf = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "UpdatedPassword!456"},
    )
    assert conf.status_code == 200

    new_token = _login(client, "citizen.privacy@example.com", "UpdatedPassword!456")
    new_headers = {"Authorization": f"Bearer {new_token}"}

    # Update profile and opt out of saving profile
    prof = client.put(
        "/api/v1/auth/profile",
        headers=new_headers,
        json={"occupation": "student", "age": 20, "consent_save_profile": True},
    )
    assert prof.status_code == 200
    assert prof.json()["profile"]["occupation"] == "student"

    # Export data
    exp = client.get("/api/v1/auth/export", headers=new_headers)
    assert exp.status_code == 200
    assert exp.json()["account"]["email"] == "citizen.privacy@example.com"

    # Delete account permanently
    del_resp = client.delete("/api/v1/auth/me", headers=new_headers)
    assert del_resp.status_code == 200

    # Deleted account can no longer log in
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "citizen.privacy@example.com", "password": "UpdatedPassword!456"},
    )
    assert bad_login.status_code == 401


def test_rbac_blocks_citizen_from_admin_endpoints(client):
    token = _register_citizen(client, "normal.citizen@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    for method, path in [
        ("GET", "/api/v1/admin/schemes"),
        ("GET", "/api/v1/admin/analytics"),
        ("GET", "/api/v1/admin/users"),
        ("GET", "/api/v1/admin/audit-logs"),
    ]:
        r = client.request(method, path, headers=headers)
        assert r.status_code == 403


def test_search_semantic_english_and_tamil_and_filters(client):
    # English natural language query
    res_en = client.get(
        "/api/v1/schemes",
        params={"q": "I am a college student looking for scholarships"},
    )
    assert res_en.status_code == 200
    items_en = res_en.json()["items"]
    assert len(items_en) >= 1
    slugs = [s["slug"] for s in items_en]
    assert any("education" in sl or "scholarship" in sl or "skill" in sl for sl in slugs)
    assert len(items_en[0]["match_reasons"]) >= 1

    # Tamil query
    res_ta = client.get("/api/v1/schemes", params={"q": "விவசாயி", "language": "ta"})
    assert res_ta.status_code == 200
    items_ta = res_ta.json()["items"]
    assert any("farmer" in s["slug"] or "crop" in s["slug"] for s in items_ta)

    # Category filter
    res_cat = client.get("/api/v1/schemes", params={"category": "housing"})
    assert res_cat.status_code == 200
    assert all(s["category_slug"] == "housing" for s in res_cat.json()["items"])

    # Irrelevant query should not fill screen with unrelated items
    res_irrel = client.get("/api/v1/schemes", params={"q": "xyzzqwertynonexistent999"})
    assert res_irrel.status_code == 200
    assert res_irrel.json()["total"] == 0


def test_eligibility_engine_outcomes_and_consent(client):
    token = _register_citizen(client, "elig.citizen@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Verify expanded dynamic questions are returned
    q_resp = client.get("/api/v1/eligibility/questions")
    assert q_resp.status_code == 200
    q_fields = {q["field"] for q in q_resp.json()["questions"]}
    assert len(q_fields) >= 14
    assert {"school_type", "education_level", "employment_status", "is_bpl_or_priority", "is_first_gen_entrepreneur"}.issubset(q_fields)

    # 1) Full matching answers for TN Women Household Assistance
    whas = client.get("/api/v1/schemes/tn-women-household-assistance").json()
    r1 = client.post(
        "/api/v1/eligibility/evaluate",
        headers=headers,
        json={
            "scheme_ids": [whas["id"]],
            "answers": {
                "state": "Tamil Nadu",
                "age": 32,
                "gender": "female",
                "annual_income": 180000,
                "employment_status": "not_taxpayer",
            },
            "consent_to_save": True,
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["saved"] is True
    assert d1["results"][0]["outcome"] == "appears_eligible"
    assert len(d1["results"][0]["satisfied_conditions"]) == 5

    # 2) Ineligible condition (age under 21 & income > 250k)
    r2 = client.post(
        "/api/v1/eligibility/evaluate",
        json={
            "scheme_ids": [whas["id"]],
            "answers": {
                "state": "Tamil Nadu",
                "age": 19,
                "gender": "female",
                "annual_income": 400000,
                "employment_status": "not_taxpayer",
            },
        },
    )
    assert r2.status_code == 200
    assert r2.json()["results"][0]["outcome"] == "appears_ineligible"
    assert len(r2.json()["results"][0]["unsatisfied_conditions"]) >= 2

    # 3) Missing information
    r3 = client.post(
        "/api/v1/eligibility/evaluate",
        json={"scheme_ids": [whas["id"]], "answers": {"state": "Tamil Nadu"}},
    )
    assert r3.status_code == 200
    assert r3.json()["results"][0]["outcome"] == "more_info_required"
    assert len(r3.json()["results"][0]["missing_information"]) >= 1


def test_benefit_calculator_and_assistant(client):
    whas = client.get("/api/v1/schemes/tn-women-household-assistance").json()
    calc = client.post(
        "/api/v1/schemes/calculate-benefit",
        json={"scheme_id": whas["id"], "inputs": {"units": 6}},
    )
    assert calc.status_code == 200
    assert calc.json()["available"] is True
    assert calc.json()["estimated_amount"] == 6000.0

    rural_house = client.get("/api/v1/schemes/tn-rural-concrete-housing").json()
    calc_unavail = client.post(
        "/api/v1/schemes/calculate-benefit",
        json={"scheme_id": rural_house["id"], "inputs": {"units": 1}},
    )
    assert calc_unavail.status_code == 200
    assert calc_unavail.json()["available"] is False

    # Bilingual assistant grounded citations
    qa_en = client.post(
        "/api/v1/schemes/assistant",
        json={"question": "What documents are required for TN Women Household Assistance?", "language": "en", "scheme_id": whas["id"]},
    )
    assert qa_en.status_code == 200
    assert qa_en.json()["found"] is True
    assert "kmut.tn.gov.in" in qa_en.json()["citations"][0]["source_url"]

    qa_ta = client.post(
        "/api/v1/schemes/assistant",
        json={"question": "தேவையான ஆவணங்கள் என்ன?", "language": "ta", "scheme_id": whas["id"]},
    )
    assert qa_ta.status_code == 200
    assert qa_ta.json()["found"] is True


def test_recommendations_applications_documents_and_checklists(client):
    token = _register_citizen(client, "tracker.user@example.com", "Meena R")
    headers = {"Authorization": f"Bearer {token}"}

    # Update profile for recommendations
    client.put(
        "/api/v1/auth/profile",
        headers=headers,
        json={"occupation": "student", "state": "Tamil Nadu", "interests": ["education"]},
    )
    recs = client.get("/api/v1/citizen/recommendations", headers=headers)
    assert recs.status_code == 200
    assert len(recs.json()["items"]) >= 1
    assert "relevant because" in recs.json()["items"][0]["explanation_en"]

    # Dismiss recommendation
    first_rec_id = recs.json()["items"][0]["scheme"]["id"]
    fb = client.post(
        "/api/v1/citizen/recommendations/feedback",
        headers=headers,
        json={"scheme_id": first_rec_id, "dismissed": True, "reason": "Not needed"},
    )
    assert fb.status_code == 200
    recs_after = client.get("/api/v1/citizen/recommendations", headers=headers).json()["items"]
    assert all(r["scheme"]["id"] != first_rec_id for r in recs_after)

    # Document checklist & application tracker + file upload + secure delete
    whas = client.get("/api/v1/schemes/tn-women-household-assistance").json()
    doc_id = whas["documents"][0]["id"]
    cl_upd = client.put(
        "/api/v1/citizen/checklists",
        headers=headers,
        json={"scheme_id": whas["id"], "scheme_document_id": doc_id, "status": "available"},
    )
    assert cl_upd.status_code == 200

    app_create = client.post(
        "/api/v1/citizen/applications",
        headers=headers,
        json={"scheme_id": whas["id"], "status": "preparing_documents", "notes": "Collecting card"},
    )
    assert app_create.status_code == 201
    app_id = app_create.json()["id"]

    # Upload TXT/DOCX-like text file
    up = client.post(
        f"/api/v1/citizen/applications/{app_id}/documents",
        headers=headers,
        files={"file": ("ration_note.txt", io.BytesIO(b"Family Ration Card Verified Note"), "text/plain")},
    )
    assert up.status_code == 201
    assert "Family Ration Card" in up.json()["extracted_text_preview"]
    att_id = up.json()["id"]

    del_att = client.delete(
        f"/api/v1/citizen/applications/{app_id}/documents/{att_id}",
        headers=headers,
    )
    assert del_att.status_code == 200


def test_integration_workflow_1_admin_publish_citizen_discover_track_and_notify(client):
    admin_token = _login(client, settings.ADMIN_EMAIL, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    citizen_token = _register_citizen(client, "workflow1.citizen@example.com", "Senthil K")
    citizen_headers = {"Authorization": f"Bearer {citizen_token}"}

    cats = client.get("/api/v1/schemes/categories").json()
    depts = client.get("/api/v1/schemes/departments").json()

    # 1. Admin creates unverified scheme
    created = client.post(
        "/api/v1/admin/schemes",
        headers=admin_headers,
        json={
            "scheme_code": "TN-WF1-901",
            "official_name": "Tamil Nadu Solar Pump Irrigation Support",
            "short_title": "TN Solar Pump Support",
            "description": "Verified state agricultural solar irrigation pump subsidy pilot in Tamil Nadu.",
            "department_id": depts[0]["id"],
            "category_id": next(c["id"] for c in cats if c["slug"] == "agriculture-farmers"),
            "government_level": "state",
            "state_applicability": "Tamil Nadu",
            "eligibility_summary": "Farmers in Tamil Nadu owning cultivable agricultural land.",
            "benefits_summary": "Subsidized solar agricultural pump installation.",
            "official_information_url": "https://www.tn.gov.in/",
            "source_organisation": "Government of Tamil Nadu",
            "application_end_date": (date.today() + timedelta(days=60)).isoformat(),
        },
    )
    assert created.status_code == 201
    scheme_id = created.json()["id"]
    slug = created.json()["slug"]

    # Duplicate detection check
    dup = client.post(
        "/api/v1/admin/schemes",
        headers=admin_headers,
        json={
            "scheme_code": "TN-WF1-901",
            "official_name": "Tamil Nadu Solar Pump Irrigation Support",
            "short_title": "Duplicate",
            "description": "Duplicate test description.",
            "department_id": depts[0]["id"],
            "category_id": cats[0]["id"],
            "official_information_url": "https://www.tn.gov.in/",
            "source_organisation": "TN",
        },
    )
    assert dup.status_code == 409

    # Unverified scheme MUST NOT appear in citizen discovery
    pre_search = client.get("/api/v1/schemes", params={"q": "Solar Pump Irrigation"}).json()
    assert all(s["id"] != scheme_id for s in pre_search["items"])

    # 2. Admin adds eligibility rule & translation, checks source, and verifies + publishes
    r_add = client.post(
        f"/api/v1/admin/schemes/{scheme_id}/rules",
        headers=admin_headers,
        json={
            "rule_key": "farmer_required",
            "field_name": "is_farmer",
            "operator": "bool_true",
            "expected_value": {"value": True},
            "description_en": "Applicant must be a farmer.",
            "description_ta": "விண்ணப்பதாரர் விவசாயியாக இருக்க வேண்டும்.",
            "official_rule_reference": "TN Agri Solar Guidelines",
        },
    )
    assert r_add.status_code == 201

    chk = client.post(f"/api/v1/admin/schemes/{scheme_id}/check-source", headers=admin_headers)
    assert chk.status_code == 200
    assert chk.json()["is_official_domain"] is True

    ver = client.post(
        f"/api/v1/admin/schemes/{scheme_id}/verify",
        headers=admin_headers,
        json={"verification_status": "verified", "publish": True, "review_notes": "Source checked."},
    )
    assert ver.status_code == 200
    assert ver.json()["is_published"] is True

    # 3. Citizen discovers, evaluates eligibility, saves, and adds to application tracker
    post_search = client.get("/api/v1/schemes", params={"q": "Solar Pump Irrigation"}).json()
    assert any(s["slug"] == slug for s in post_search["items"])

    ev = client.post(
        "/api/v1/eligibility/evaluate",
        headers=citizen_headers,
        json={"scheme_ids": [scheme_id], "answers": {"is_farmer": True}, "consent_to_save": True},
    )
    assert ev.status_code == 200
    assert ev.json()["results"][0]["outcome"] == "appears_eligible"

    assert client.post(f"/api/v1/citizen/saved-schemes/{scheme_id}", headers=citizen_headers).status_code == 201
    assert (
        client.post(
            "/api/v1/citizen/applications",
            headers=citizen_headers,
            json={"scheme_id": scheme_id, "status": "preparing_documents"},
        ).status_code
        == 201
    )

    # 4. Admin updates scheme -> version history increments + citizen receives notification
    upd = client.put(
        f"/api/v1/admin/schemes/{scheme_id}",
        headers=admin_headers,
        json={
            "benefits_summary": "Updated verified solar pump subsidy with drip convergence.",
            "review_notes": "Clarified drip irrigation convergence.",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["current_version"] >= 3

    versions = client.get(f"/api/v1/admin/schemes/{scheme_id}/versions", headers=admin_headers).json()
    assert len(versions) >= 3

    notifs = client.get("/api/v1/citizen/notifications", headers=citizen_headers).json()
    assert notifs["unread_count"] >= 1
    assert any(n["scheme_id"] == scheme_id for n in notifs["items"])


def test_integration_workflow_2_query_compare_and_pdf_export_plus_imports_and_analytics(client):
    admin_token = _login(client, settings.ADMIN_EMAIL, settings.ADMIN_PASSWORD)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Citizen natural language search -> compare -> export PDF
    search = client.get("/api/v1/schemes", params={"q": "college student scholarship"}).json()
    ids = [s["id"] for s in search["items"][:2]]
    assert len(ids) == 2

    cmp_res = client.post(
        "/api/v1/schemes/compare",
        json={"scheme_ids": ids, "save_comparison": False},
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["comparison_matrix"]) >= 10

    pdf_res = client.post(
        "/api/v1/schemes/compare/export-pdf",
        json={"scheme_ids": ids, "save_comparison": False},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"

    # Admin JSON import goes to pending_review (never auto-published)
    sample_json = json.dumps(
        [
            {
                "scheme_code": "IMP-TEST-777",
                "official_name": "Imported Draft Welfare Scheme",
                "short_title": "Imported Draft Scheme",
                "description": "Pending review record imported from JSON.",
                "official_information_url": "https://www.tn.gov.in/",
            }
        ]
    ).encode("utf-8")
    imp = client.post(
        "/api/v1/admin/import/json",
        headers=admin_headers,
        files={"file": ("import.json", io.BytesIO(sample_json), "application/json")},
    )
    assert imp.status_code == 200
    assert imp.json()["imported_count"] == 1

    # Analytics & audit logs reflect real DB state
    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    a_data = analytics.json()
    assert a_data["verified_scheme_count"] >= 14
    assert a_data["unverified_scheme_count"] >= 1

    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 1
