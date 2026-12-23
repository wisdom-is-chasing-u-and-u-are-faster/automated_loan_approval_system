"""API and health probe tests including 503 error handling."""
import pytest
from decimal import Decimal
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db_cursor, ensure_db_initialized

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    ensure_db_initialized()

def test_health_check():
    """Verify container readiness and liveness health probe."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["version"] == "1.0.0"
    assert "timestamp" in data

def test_readiness_probe():
    """Verify database connectivity and active rule availability."""
    res = client.get("/health/ready")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ready"
    assert data["database"] == "connected"
    assert data["active_rule_version_id"] is not None

def test_evaluation_fails_503_when_no_active_rule():
    """[ARCH-11952-AC5] Given no ACTIVE rule version exists, when evaluation is attempted,

    then HTTP 503 Service Unavailable is returned.
    """
    with get_db_cursor() as cursor:
        cursor.execute("UPDATE rule_versions SET status = 'ARCHIVED' WHERE status = 'ACTIVE';")

    try:
        payload = {
            "applicant_name": "Test User",
            "requested_amount": 20000.00,
            "term_months": 36,
            "annual_income": 80000.00,
            "monthly_debt": 1000.00,
            "credit_score": 750
        }
        res = client.post("/api/v1/applications", json=payload)
        assert res.status_code == 503
        data = res.json()
        assert "No ACTIVE rule version available" in data["detail"]
    finally:
        # Restore active rule for subsequent tests
        with get_db_cursor() as cursor:
            cursor.execute("UPDATE rule_versions SET status = 'ACTIVE' WHERE rule_version_id = 'rule-v1-active-0001';")
