"""Audit Replay and Deterministic Parity Verification Service."""
from decimal import Decimal
import json
from typing import Dict, Any, Tuple
from app.services.evaluator import evaluate_loan

def replay_and_verify(
    audit_record: Dict[str, Any],
    rule_version: Dict[str, Any]
) -> Tuple[bool, str, str, str, Any]:
    """Recomputes evaluation outcome and verifies cryptographic parity against historical checksum."""
    raw_snapshot = audit_record.get("input_snapshot", "{}")
    if isinstance(raw_snapshot, str):
        snapshot = json.loads(raw_snapshot)
    else:
        snapshot = raw_snapshot

    applicant_name = snapshot["applicant_name"]
    requested_amount = Decimal(str(snapshot["requested_amount"]))
    term_months = int(snapshot["term_months"])
    annual_income = Decimal(str(snapshot["annual_income"]))
    monthly_debt = Decimal(str(snapshot["monthly_debt"]))
    credit_score = int(snapshot["credit_score"])

    decision, apr, dti, recomputed_checksum, reasons, rule_trace = evaluate_loan(
        applicant_name=applicant_name,
        requested_amount=requested_amount,
        term_months=term_months,
        annual_income=annual_income,
        monthly_debt=monthly_debt,
        credit_score=credit_score,
        rule_version=rule_version
    )

    historical_checksum = audit_record["outcome_checksum"]
    parity_verified = (recomputed_checksum == historical_checksum)

    return parity_verified, historical_checksum, recomputed_checksum, decision, apr
