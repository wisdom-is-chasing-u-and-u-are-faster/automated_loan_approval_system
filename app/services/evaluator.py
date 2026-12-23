"""Deterministic Versioned Decision-Table Rule Engine.
Uses fixed-point Decimal arithmetic with ROUND_HALF_UP and SHA-256 outcome checksums.
"""
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from typing import Dict, Any, Tuple, Optional, List

def compute_dti(monthly_debt: Decimal, annual_income: Decimal) -> Decimal:
    """Calculates DTI ratio using (monthly_debt * 12) / annual_income with ROUND_HALF_UP."""
    if annual_income <= Decimal(0):
        return Decimal("1.0000")
    raw_dti = (monthly_debt * Decimal(12)) / annual_income
    return raw_dti.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

def compute_outcome_checksum(
    applicant_name: str,
    requested_amount: Decimal,
    term_months: int,
    annual_income: Decimal,
    monthly_debt: Decimal,
    credit_score: int,
    decision_status: str,
    approved_apr: Optional[Decimal],
    dti_ratio: Decimal,
    rule_version_id: str
) -> str:
    """Generates canonical SHA-256 outcome checksum for deterministic audit verification."""
    payload = {
        "applicant_name": applicant_name.strip(),
        "requested_amount": str(requested_amount),
        "term_months": term_months,
        "annual_income": str(annual_income),
        "monthly_debt": str(monthly_debt),
        "credit_score": credit_score,
        "decision_status": decision_status,
        "approved_apr": str(approved_apr) if approved_apr is not None else None,
        "dti_ratio": str(dti_ratio),
        "rule_version_id": str(rule_version_id)
    }
    canonical_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

def evaluate_loan(
    applicant_name: str,
    requested_amount: Decimal,
    term_months: int,
    annual_income: Decimal,
    monthly_debt: Decimal,
    credit_score: int,
    rule_version: Dict[str, Any]
) -> Tuple[str, Optional[Decimal], Decimal, str, List[str], Dict[str, Any]]:
    """Evaluates loan application against active rule thresholds."""
    max_loan_amount = Decimal(str(rule_version.get("max_loan_amount", "100000.00")))
    min_annual_income = Decimal(str(rule_version.get("min_annual_income", "30000.00")))
    max_dti_ratio = Decimal(str(rule_version.get("max_dti_ratio", "0.4000")))
    min_credit_score = int(rule_version.get("min_credit_score", 650))
    base_interest_rate = Decimal(str(rule_version.get("base_interest_rate", "6.5000")))
    borderline_min = int(rule_version.get("borderline_credit_min", 650))
    borderline_max = int(rule_version.get("borderline_credit_max", 669))
    rule_version_id = str(rule_version.get("rule_version_id", "rule-default"))

    dti = compute_dti(monthly_debt, annual_income)
    reasons: List[str] = []
    rule_trace: Dict[str, Any] = {
        "rule_version_id": rule_version_id,
        "calculated_dti": str(dti),
        "credit_score": credit_score,
        "max_dti_ratio": str(max_dti_ratio),
        "min_credit_score": min_credit_score,
        "borderline_band": [borderline_min, borderline_max]
    }

    # AC-03: DTI > max_dti_ratio -> REJECTED with DTI rule trace
    if dti > max_dti_ratio:
        decision = "REJECTED"
        approved_apr = None
        reasons.append("DTI_CEILING_EXCEEDED")
        rule_trace["rejection_reason"] = f"DTI {dti} exceeds maximum allowed ratio {max_dti_ratio}"
    # Credit score below minimum absolute threshold
    elif credit_score < min_credit_score:
        decision = "REJECTED"
        approved_apr = None
        reasons.append("CREDIT_SCORE_BELOW_MINIMUM")
        rule_trace["rejection_reason"] = f"Credit score {credit_score} is below minimum {min_credit_score}"
    # AC-04: Borderline credit band (650-669) -> MANUAL_REVIEW with approved_apr: null
    elif borderline_min <= credit_score <= borderline_max:
        decision = "MANUAL_REVIEW"
        approved_apr = None
        reasons.append("BORDERLINE_CREDIT_SCORE")
        rule_trace["manual_review_reason"] = (
            f"Credit score {credit_score} falls within borderline review band ({borderline_min}-{borderline_max})"
        )
    # Annual income check
    elif annual_income < min_annual_income:
        decision = "REJECTED"
        approved_apr = None
        reasons.append("INCOME_BELOW_FLOOR")
        rule_trace["rejection_reason"] = f"Annual income {annual_income} is below floor {min_annual_income}"
    # Loan amount check
    elif requested_amount > max_loan_amount:
        decision = "REJECTED"
        approved_apr = None
        reasons.append("LOAN_AMOUNT_EXCEEDS_CAP")
        rule_trace["rejection_reason"] = f"Requested amount {requested_amount} exceeds cap {max_loan_amount}"
    # AC-01: Approved loan with calculated APR
    else:
        decision = "APPROVED"
        reasons.append("ELIGIBILITY_CRITERIA_MET")
        
        # Risk adjustment calculation
        apr_delta = Decimal("0.0000")
        if credit_score < 700:
            apr_delta += Decimal("1.0000")
        elif credit_score < 740:
            apr_delta += Decimal("0.5000")
            
        if dti > Decimal("0.2500"):
            apr_delta += Decimal("1.2500")
            
        computed = base_interest_rate + apr_delta
        approved_apr = computed.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        rule_trace["apr_schedule"] = {
            "base_rate": str(base_interest_rate),
            "risk_adjustment": str(apr_delta),
            "approved_apr": str(approved_apr)
        }

    checksum = compute_outcome_checksum(
        applicant_name=applicant_name,
        requested_amount=requested_amount,
        term_months=term_months,
        annual_income=annual_income,
        monthly_debt=monthly_debt,
        credit_score=credit_score,
        decision_status=decision,
        approved_apr=approved_apr,
        dti_ratio=dti,
        rule_version_id=rule_version_id
    )

    return decision, approved_apr, dti, checksum, reasons, rule_trace
