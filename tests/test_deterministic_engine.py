"""Deterministic Reproducibility and Decimal Fixed-Point Arithmetic Test Suite."""
from decimal import Decimal
import pytest
from app.services.evaluator import evaluate_loan, compute_dti, compute_outcome_checksum

rule_version_snapshot = {
    "rule_version_id": "rule-v1-active-0001",
    "max_loan_amount": "100000.00",
    "min_annual_income": "30000.00",
    "max_dti_ratio": "0.4000",
    "min_credit_score": 650,
    "base_interest_rate": "6.5000",
    "borderline_credit_min": 650,
    "borderline_credit_max": 669
}

def test_deterministic_reproducibility():
    """[ARCH-11952-AC2] Given identical applicant inputs and rule_version_id,

    when evaluated multiple times, then identical decision_outcome,
    computed_apr, and outcome_checksum are produced.
    """
    inputs = {
        "applicant_name": "Marcus Aurelius",
        "requested_amount": Decimal("40000.00"),
        "term_months": 48,
        "annual_income": Decimal("110000.00"),
        "monthly_debt": Decimal("1500.00"),
        "credit_score": 750,
        "rule_version": rule_version_snapshot
    }

    results = [evaluate_loan(**inputs) for _ in range(10)]

    first_decision, first_apr, first_dti, first_checksum, first_reasons, first_trace = results[0]

    for decision, apr, dti, checksum, reasons, trace in results[1:]:
        assert decision == first_decision
        assert apr == first_apr
        assert dti == first_dti
        assert checksum == first_checksum
        assert reasons == first_reasons

def test_fixed_point_decimal_dti_precision():
    """Ensure DTI computation does not suffer from IEEE-754 floating point rounding drift."""
    # (1234.56 * 12) / 87654.32 = 14814.72 / 87654.32 = 0.1690130048... -> quantize 0.1690
    dti = compute_dti(Decimal("1234.56"), Decimal("87654.32"))
    assert str(dti) == "0.1690"
    assert isinstance(dti, Decimal)

def test_outcome_checksum_uniqueness_across_inputs():
    """Verify that any mutation in input data produces a distinct cryptographic checksum."""
    h1 = compute_outcome_checksum(
        applicant_name="Alice Smith",
        requested_amount=Decimal("20000.00"),
        term_months=36,
        annual_income=Decimal("80000.00"),
        monthly_debt=Decimal("800.00"),
        credit_score=720,
        decision_status="APPROVED",
        approved_apr=Decimal("7.0000"),
        dti_ratio=Decimal("0.1200"),
        rule_version_id="v1"
    )

    h2 = compute_outcome_checksum(
        applicant_name="Alice Smith",
        requested_amount=Decimal("20001.00"),  # $1 difference
        term_months=36,
        annual_income=Decimal("80000.00"),
        monthly_debt=Decimal("800.00"),
        credit_score=720,
        decision_status="APPROVED",
        approved_apr=Decimal("7.0000"),
        dti_ratio=Decimal("0.1200"),
        rule_version_id="v1"
    )

    assert h1 != h2
    assert len(h1) == 64
    assert len(h2) == 64
