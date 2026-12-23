"""Loan Evaluation and Business Logic Test Suite."""
import time
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import ensure_db_initialized
from app.services.evaluator import evaluate_loan, compute_dti

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    ensure_db_initialized()

def test_valid_applicant_approval_under_p95():
    """[ARCH-11952-AC1] Given valid applicant inputs, when submitted via wizard,

    then response is received in < 1.5s (P95) and DecisionResultCard renders
    approved APR and SHA-256 checksum.
    """
    payload = {
        "applicant_name": "Elena Rostova",
        "requested_amount": 25000.00,
        "term_months": 36,
        "annual_income": 95000.00,
        "monthly_debt": 1200.00,
        "credit_score": 740,
        "is_mock_data": False
    }

    start_time = time.perf_counter()
    res = client.post("/api/v1/applications", json=payload)
    elapsed = time.perf_counter() - start_time

    assert res.status_code == 201
    assert elapsed < 1.5, f"Response latency {elapsed:.3f}s exceeded 1.5s P95 threshold"

    data = res.json()
    assert data["decision_status"] == "APPROVED"
    assert data["approved_apr"] is not None
    assert float(data["approved_apr"]) == 6.5
    assert len(data["outcome_checksum"]) == 64
    assert data["application_id"].startswith("APP-")
    assert "ELIGIBILITY_CRITERIA_MET" in data["decision_reasons"]

def test_dti_exceeds_ceiling_rejection():
    """[ARCH-11952-AC3] Given DTI > max_dti_ratio, when evaluated,

    then decision is REJECTED with DTI rule trace.
    """
    # monthly_debt = $2,000, annual_income = $40,000 -> DTI = 2000*12/40000 = 60.0% > 40.0%
    payload = {
        "applicant_name": "High Debt Applicant",
        "requested_amount": 10000.00,
        "term_months": 24,
        "annual_income": 40000.00,
        "monthly_debt": 2000.00,
        "credit_score": 750
    }

    res = client.post("/api/v1/applications", json=payload)
    assert res.status_code == 201

    data = res.json()
    assert data["decision_status"] == "REJECTED"
    assert data["approved_apr"] is None
    assert float(data["dti_ratio"]) == 0.60
    assert "DTI_CEILING_EXCEEDED" in data["decision_reasons"]

    # Verify rule trace
    detail_res = client.get(f"/api/v1/applications/{data['application_id']}")
    assert detail_res.status_code == 200
    trace = detail_res.json()["rule_trace"]
    assert "DTI" in trace.get("rejection_reason", "")

def test_borderline_credit_manual_review():
    """[ARCH-11952-AC4] Given applicant meets income/DTI but credit score is in

    borderline band (650-669), when evaluated, then decision is MANUAL_REVIEW
    with approved_apr: null.
    """
    payload = {
        "applicant_name": "Borderline Borrower",
        "requested_amount": 15000.00,
        "term_months": 36,
        "annual_income": 65000.00,
        "monthly_debt": 800.00,
        "credit_score": 660  # Within 650-669 borderline band
    }

    res = client.post("/api/v1/applications", json=payload)
    assert res.status_code == 201

    data = res.json()
    assert data["decision_status"] == "MANUAL_REVIEW"
    assert data["approved_apr"] is None
    assert "BORDERLINE_CREDIT_SCORE" in data["decision_reasons"]
    assert len(data["outcome_checksum"]) == 64
