import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.init_db import init_database

@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    test_db = "/tmp/test_loan_app_e2e.db"
    os.environ["SQLITE_DB_PATH"] = test_db
    init_database(test_db)
    yield
    if os.path.exists(test_db):
        try:
            os.remove(test_db)
        except Exception:
            pass

client = TestClient(app)

def test_full_loan_lifecycle_e2e():
    """E2E Test: Borrower application -> Queue -> Dossier -> Document Upload -> Underwriter Override -> Analytics."""
    # 1. Borrower multi-step application submission
    new_app = {
        "first_name": "Clarissa",
        "last_name": "Dalloway",
        "email": "c.dalloway@westminster.co.uk",
        "phone": "+1-555-0177",
        "ssn": "XXX-XX-7721",
        "employer": "Bond Street Boutique",
        "annual_income": 135000.0,
        "monthly_debt": 2100.0,
        "requested_amount": 55000.0,
        "loan_term_months": 36,
        "loan_purpose": "Inventory & Seasonal Stocking"
    }

    create_res = client.post("/api/v1/applications", json=new_app)
    assert create_res.status_code == 201
    created_data = create_res.json()
    app_id = created_data["application_id"]
    assert app_id.startswith("APP-")
    assert created_data["status"] in ("Auto-Approved", "Under Review")

    # 2. Check Underwriter Queue reflects the new application
    queue_res = client.get(f"/api/v1/applications?search={app_id}")
    assert queue_res.status_code == 200
    queue_data = queue_res.json()
    assert any(a["id"] == app_id for a in queue_data["applications"])

    # 3. Retrieve application review dossier
    dossier_res = client.get(f"/api/v1/applications/{app_id}")
    assert dossier_res.status_code == 200
    dossier = dossier_res.json()
    assert dossier["applicant"]["full_name"] == "Clarissa Dalloway"
    assert dossier["credit_bureau_scores"]["average_score"] > 600

    # 4. Upload applicant KYC Document
    doc_payload = {
        "document_type": "Government ID",
        "filename": "dalloway_passport.pdf",
        "file_size_bytes": 850000
    }
    doc_res = client.post(f"/api/v1/applications/{app_id}/documents", json=doc_payload)
    assert doc_res.status_code == 201
    assert doc_res.json()["verification_status"] == "Verified"

    # 5. Underwriter decision override
    override_payload = {
        "decision": "Approved",
        "rationale": "Strong corporate revenue, verified commercial tenancy, and verified clean tri-bureau report.",
        "compliance_acknowledgment": True,
        "underwriter_id": "Senior UW Desk"
    }
    decision_res = client.post(f"/api/v1/applications/{app_id}/decision", json=override_payload)
    assert decision_res.status_code == 200
    assert decision_res.json()["status"] == "Approved"

    # 6. Verify Dossier reflects approved status and audit trail
    updated_dossier_res = client.get(f"/api/v1/applications/{app_id}")
    assert updated_dossier_res.status_code == 200
    updated_dossier = updated_dossier_res.json()
    assert updated_dossier["status"] == "Approved"
    assert any("Decision Override: Approved" in a["action"] for a in updated_dossier["audit_trail"])

    # 7. Check Operations Analytics
    analytics_res = client.get("/api/v1/analytics/metrics")
    assert analytics_res.status_code == 200
    analytics_data = analytics_res.json()
    assert analytics_data["total_applications"] >= 1
