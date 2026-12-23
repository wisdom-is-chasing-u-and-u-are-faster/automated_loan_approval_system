"""End-to-End Integration Flow Test Suite."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import ensure_db_initialized

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    ensure_db_initialized()

def test_full_loan_lifecycle_e2e():
    """Verifies end-to-end flow:

    1. Liveness & Readiness probes
    2. Applicant submits loan via wizard
    3. Verification in applicant dashboard query
    4. Verification in admin audit query
    5. Replay parity confirmation
    """
    # 1. Probes
    health = client.get("/health")
    assert health.status_code == 200
    ready = client.get("/health/ready")
    assert ready.status_code == 200

    # 2. Submit application
    app_payload = {
        "applicant_name": "E2E Test Borrower",
        "requested_amount": 30000.00,
        "term_months": 48,
        "annual_income": 90000.00,
        "monthly_debt": 1100.00,
        "credit_score": 750
    }
    sub_res = client.post("/api/v1/applications", json=app_payload)
    assert sub_res.status_code == 201
    decision = sub_res.json()
    assert decision["decision_status"] == "APPROVED"
    app_id = decision["application_id"]

    # 3. Query in dashboard
    list_res = client.get("/api/v1/applications")
    assert list_res.status_code == 200
    apps = list_res.json()["items"]
    assert any(a["application_id"] == app_id for a in apps)

    # 4. Query single application details
    detail_res = client.get(f"/api/v1/applications/{app_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["applicant_name"] == "E2E Test Borrower"

    # 5. Audit query and replay parity
    audit_res = client.get("/api/v1/audit-logs")
    assert audit_res.status_code == 200
    audits = audit_res.json()["items"]
    matching_audit = next(a for a in audits if a["application_id"] == app_id)

    replay_res = client.post(f"/api/v1/audit-logs/{matching_audit['audit_id']}/replay")
    assert replay_res.status_code == 200
    assert replay_res.json()["parity_verified"] is True
