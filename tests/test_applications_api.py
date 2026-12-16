import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_ac1_underwriter_queue_search_filter_sort():
    """AC-1: Underwriters can search, filter, and sort applications in the queue by status and risk tier."""
    # List all
    res = client.get("/api/v1/applications")
    assert res.status_code == 200
    data = res.json()
    assert "total" in data
    assert len(data["applications"]) >= 4

    # Filter by status: Auto-Approved
    res_filtered = client.get("/api/v1/applications?status=Auto-Approved")
    assert res_filtered.status_code == 200
    apps = res_filtered.json()["applications"]
    assert len(apps) > 0
    assert all(a["status"] == "Auto-Approved" for a in apps)

    # Filter by risk tier: Tier A
    res_tier = client.get("/api/v1/applications?risk_tier=Tier A")
    assert res_tier.status_code == 200
    tier_apps = res_tier.json()["applications"]
    assert all(a["risk_tier"] == "Tier A" for a in tier_apps)

    # Search for Marcus
    res_search = client.get("/api/v1/applications?search=Marcus")
    assert res_search.status_code == 200
    assert any("Marcus" in a["applicant_name"] for a in res_search.json()["applications"])

    # Sort by loan amount descending
    res_sort = client.get("/api/v1/applications?sort_by=loan_amount&order=desc")
    assert res_sort.status_code == 200
    amounts = [a["requested_amount"] for a in res_sort.json()["applications"]]
    assert amounts == sorted(amounts, reverse=True)

def test_ac2_detailed_review_dossier():
    """AC-2: The detailed review screen displays applicant profile, credit score breakdown, automated rule results, and document previews."""
    res = client.get("/api/v1/applications/APP-2026-8841")
    assert res.status_code == 200
    data = res.json()

    # Applicant profile
    assert data["application_id"] == "APP-2026-8841"
    assert data["applicant"]["full_name"] == "Marcus Sterling"
    assert data["applicant"]["annual_income"] == 185000.0

    # Credit score breakdown
    scores = data["credit_bureau_scores"]
    assert scores["experian_score"] == 785
    assert scores["average_score"] == 785
    assert scores["open_credit_lines"] >= 10

    # Automated rule results
    rule_logs = data["automated_rule_logs"]
    assert len(rule_logs) >= 3
    assert any(r["rule_result"] == "PASS" for r in rule_logs)

    # Document previews
    docs = data["verified_documents"]
    assert len(docs) >= 2
    assert any(d["verification_status"] == "Verified" for d in docs)

def test_ac3_decision_override_requires_mandatory_notes_and_audit():
    """AC-3: The decision override modal requires mandatory notes and creates an immutable audit trail entry."""
    # Attempt override with missing rationale notes -> should fail with 400 Bad Request
    invalid_payload = {
        "decision": "Approved",
        "rationale": "   ",
        "compliance_acknowledgment": True
    }
    res_invalid = client.post("/api/v1/applications/APP-2026-8841/decision", json=invalid_payload)
    assert res_invalid.status_code == 400
    assert "mandatory" in res_invalid.json()["detail"].lower()

    # Valid override with mandatory rationale notes
    valid_payload = {
        "decision": "Approved",
        "rationale": "Compensating factor: 10 years verified commercial expansion revenue with 35% cash buffer.",
        "compliance_acknowledgment": True,
        "underwriter_id": "Senior Desk Officer"
    }
    res_valid = client.post("/api/v1/applications/APP-2026-8841/decision", json=valid_payload)
    assert res_valid.status_code == 200
    res_data = res_valid.json()
    assert res_data["status"] == "Approved"

    # Verify immutable audit trail entry was created
    dossier_res = client.get("/api/v1/applications/APP-2026-8841")
    audit_trail = dossier_res.json()["audit_trail"]
    assert any(
        "Decision Override: Approved" in a["action"] and "Compensating factor" in (a["rationale"] or "")
        for a in audit_trail
    )

def test_ac4_borrower_multi_step_submission_and_documents():
    """AC-4: Borrower self-service multi-step application captures all applicant details and supports document uploads."""
    new_app_payload = {
        "first_name": "Jordan",
        "last_name": "Hayes",
        "email": "jordan.hayes@hayeslogistics.com",
        "phone": "+1-555-0182",
        "ssn": "XXX-XX-7819",
        "employer": "Hayes Global Logistics",
        "annual_income": 175000.0,
        "monthly_debt": 3200.0,
        "requested_amount": 150000.0,
        "loan_term_months": 36,
        "loan_purpose": "Warehouse Automation System"
    }
    res = client.post("/api/v1/applications", json=new_app_payload)
    assert res.status_code == 201
    created = res.json()
    assert "application_id" in created
    new_id = created["application_id"]
    assert created["status"] in ("Auto-Approved", "Under Review")

    # Document upload for the created application
    doc_payload = {
        "document_type": "Income Verification",
        "filename": "hayes_2025_paystub_w2.pdf",
        "file_size_bytes": 1048576
    }
    doc_res = client.post(f"/api/v1/applications/{new_id}/documents", json=doc_payload)
    assert doc_res.status_code == 201
    doc_data = doc_res.json()
    assert doc_data["application_id"] == new_id
    assert doc_data["verification_status"] == "Verified"
    assert doc_data["ocr_extracted_data"]["direct_deposit_verified"] is True

def test_ac5_real_time_status_tracker_milestones():
    """AC-5: Borrower application status tracker renders milestone progress and condition items in real time."""
    res = client.get("/api/v1/applications/APP-2026-8842")
    assert res.status_code == 200
    data = res.json()
    assert "milestones" in data
    milestones = data["milestones"]
    assert len(milestones) == 4
    assert milestones[0]["title"].startswith("1. Application Received")
    assert milestones[0]["status"] == "completed"

def test_ac6_operations_analytics_dashboard_metrics():
    """AC-6: Operations dashboard visualizes key metrics (auto-approval %, SLA turnaround, risk tier breakdown)."""
    res = client.get("/api/v1/analytics/metrics")
    assert res.status_code == 200
    metrics = res.json()
    assert "total_applications" in metrics
    assert metrics["total_applications"] > 0
    assert "auto_approval_rate_percent" in metrics
    assert 0.0 <= metrics["auto_approval_rate_percent"] <= 100.0
    assert "average_sla_turnaround_hours" in metrics
    assert metrics["average_sla_turnaround_hours"] > 0.0
    assert "risk_tier_distribution" in metrics
    assert "Tier A" in metrics["risk_tier_distribution"]
    assert "hourly_throughput" in metrics
    assert len(metrics["hourly_throughput"]) > 0
