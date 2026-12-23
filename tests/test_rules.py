"""Rule Configuration and Simulator Drawer Test Suite."""
import pytest
from decimal import Decimal
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db_cursor, ensure_db_initialized

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    ensure_db_initialized()

def test_simulator_drawer_dry_run_isolation():
    """[ARCH-11952-AC6] Given an administrator on /admin/rules, when dry-run simulation

    is triggered in the simulator drawer, then evaluation runs against candidate
    rule inputs without writing to loan_applications.
    """
    with get_db_cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS total FROM loan_applications;")
        count_before = cursor.fetchone()["total"]

    sim_payload = {
        "annual_income": 95000.00,
        "monthly_debt": 1200.00,
        "credit_score": 740,
        "requested_amount": 25000.00,
        "term_months": 36
    }

    res = client.post("/api/v1/rules/rule-v1-active-0001/simulate", json=sim_payload)
    assert res.status_code == 200

    data = res.json()
    assert data["decision_outcome"] == "APPROVED"
    assert data["computed_apr"] is not None
    assert len(data["outcome_checksum"]) == 64
    assert data["rule_version_id"] == "rule-v1-active-0001"

    # CRITICAL: Verify loan_applications count remains unchanged (zero state persistence)
    with get_db_cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS total FROM loan_applications;")
        count_after = cursor.fetchone()["total"]

    assert count_before == count_after, "Dry-run simulation leaked records into loan_applications table!"

def test_create_and_publish_rule_lifecycle():
    """Test full rule lifecycle: DRAFT creation and promotion to single ACTIVE version."""
    draft_payload = {
        "max_loan_amount": 150000.00,
        "min_annual_income": 35000.00,
        "max_dti_ratio": 0.4500,
        "min_credit_score": 640,
        "base_interest_rate": 6.2500,
        "borderline_credit_min": 640,
        "borderline_credit_max": 659
    }

    create_res = client.post("/api/v1/rules", json=draft_payload)
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["status"] == "DRAFT"
    rule_id = created["rule_version_id"]

    # Publish rule
    pub_res = client.post(f"/api/v1/rules/{rule_id}/publish", json={"mfa_code": "123456"})
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "ACTIVE"

    # Verify single active constraint in database
    with get_db_cursor() as cursor:
        cursor.execute("SELECT COUNT(*) AS active_count FROM rule_versions WHERE status = 'ACTIVE';")
        active_count = cursor.fetchone()["active_count"]
        cursor.execute("SELECT status FROM rule_versions WHERE rule_version_id = 'rule-v1-active-0001';")
        prev_status = cursor.fetchone()["status"]

    assert active_count == 1, "More than one ACTIVE rule exists in the database!"
    assert prev_status == "ARCHIVED", "Previous ACTIVE rule was not archived upon new rule publish!"
