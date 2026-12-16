from app.services.decision_engine import DecisionEngine
from app.services.document_verifier import DocumentVerifier

def test_decision_engine_dti_calculation():
    # Monthly debt $3,000 on $120,000 annual income ($10k/mo) -> 30.0%
    dti = DecisionEngine.calculate_dti(3000.0, 120000.0)
    assert dti == 30.0

    # Zero income edge case
    assert DecisionEngine.calculate_dti(1000.0, 0.0) == 100.0

def test_decision_engine_monthly_payment():
    # $100,000 at 6% for 36 months
    payment = DecisionEngine.calculate_monthly_payment(100000.0, 6.0, 36)
    assert payment > 2500.0 and payment < 3500.0

    # 0% interest rate
    assert DecisionEngine.calculate_monthly_payment(36000.0, 0.0, 36) == 1000.0

def test_decision_engine_auto_approval_tier_a():
    app_data = {
        "annual_income": 180000.0,
        "monthly_debt": 2500.0,
        "requested_amount": 100000.0,
        "loan_term_months": 36,
        "loan_purpose": "Working Capital"
    }
    result = DecisionEngine.evaluate_application(app_data)
    assert result["risk_tier"] == "Tier A"
    assert result["status"] == "Auto-Approved"
    assert result["credit_score"] >= 740
    assert result["dti_ratio"] < 35.0
    assert len(result["rule_logs"]) >= 3

def test_decision_engine_high_dti_rejection():
    app_data = {
        "annual_income": 40000.0,
        "monthly_debt": 2000.0, # 60% DTI
        "requested_amount": 150000.0,
        "loan_term_months": 36,
        "loan_purpose": "Expansion"
    }
    result = DecisionEngine.evaluate_application(app_data)
    assert result["status"] == "Rejected"
    assert result["dti_ratio"] > 43.0
    assert any(r["rule_result"] == "FAIL" for r in result["rule_logs"])

def test_decision_engine_large_loan_underwriting_review():
    app_data = {
        "annual_income": 250000.0,
        "monthly_debt": 4000.0,
        "requested_amount": 400000.0, # > $250k
        "loan_term_months": 60,
        "loan_purpose": "Commercial Acquisition"
    }
    result = DecisionEngine.evaluate_application(app_data)
    assert result["status"] == "Under Review"
    assert result["risk_tier"] == "Tier A"
    assert any(r["rule_category"] == "Underwriting Desk" for r in result["rule_logs"])

def test_document_verifier_valid_paystub():
    doc = DocumentVerifier.process_document("Pay Stub", "borrower_paystub_2026.pdf")
    assert doc["verification_status"] == "Verified"
    assert doc["category"] == "Income Verification"
    assert doc["fraud_checks"]["is_suspicious"] is False

def test_document_verifier_fraud_detection():
    doc = DocumentVerifier.process_document("Bank Statement", "fake_statement_test_fraud.pdf")
    assert doc["verification_status"] == "Flagged"
    assert doc["fraud_checks"]["is_suspicious"] is True
