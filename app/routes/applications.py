"""Loan Application REST Endpoints."""
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, status

from app.models.schemas import (
    LoanApplicationCreate,
    DecisionResult,
    LoanApplicationListItem,
    LoanApplicationDetail
)
from app.services.credit_check import MockSimulatedCreditProvider
from app.services.evaluator import evaluate_loan
from app.database import get_db_cursor

router = APIRouter(prefix="/api/v1", tags=["Applications"])
credit_provider = MockSimulatedCreditProvider()

@router.post(
    "/applications",
    response_model=DecisionResult,
    status_code=status.HTTP_201_CREATED,
    summary="Submit Loan Application for Deterministic Evaluation"
)
async def submit_application(payload: LoanApplicationCreate):
    # AC-05: Enforce active rule check -> 503 if none active
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM rule_versions WHERE status = 'ACTIVE' LIMIT 1;")
        active_rule_row = cursor.fetchone()
        
        if not active_rule_row:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No ACTIVE rule version available. Lending evaluations suspended."
            )
            
        rule_version = dict(active_rule_row)

    # Resolve credit score via Strategy provider
    credit_score = credit_provider.get_credit_score(
        applicant_name=payload.applicant_name,
        requested_score=payload.credit_score
    )

    # AC-01, AC-02, AC-03, AC-04: Deterministic evaluation
    decision, apr, dti, checksum, reasons, rule_trace = evaluate_loan(
        applicant_name=payload.applicant_name,
        requested_amount=payload.requested_amount,
        term_months=payload.term_months,
        annual_income=payload.annual_income,
        monthly_debt=payload.monthly_debt,
        credit_score=credit_score,
        rule_version=rule_version
    )

    app_id = f"APP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    now_iso = datetime.now(timezone.utc).isoformat()
    audit_id = f"audit-{uuid.uuid4().hex[:12]}"

    input_snapshot = {
        "applicant_name": payload.applicant_name,
        "requested_amount": float(payload.requested_amount),
        "term_months": payload.term_months,
        "annual_income": float(payload.annual_income),
        "monthly_debt": float(payload.monthly_debt),
        "credit_score": credit_score,
        "is_mock_data": payload.is_mock_data
    }

    with get_db_cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO loan_applications (
                application_id, applicant_name, applicant_user_id, requested_amount,
                term_months, annual_income, monthly_debt, credit_score, is_mock_data,
                decision_status, approved_apr, dti_ratio, credit_score_used,
                rule_version_id, outcome_checksum, decision_reasons, rule_trace, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                app_id,
                payload.applicant_name,
                "usr-applicant-01",
                float(payload.requested_amount),
                payload.term_months,
                float(payload.annual_income),
                float(payload.monthly_debt),
                credit_score,
                1 if payload.is_mock_data else 0,
                decision,
                float(apr) if apr is not None else None,
                float(dti),
                credit_score,
                rule_version["rule_version_id"],
                checksum,
                json.dumps(reasons),
                json.dumps(rule_trace),
                now_iso
            )
        )

        cursor.execute(
            """
            INSERT INTO evaluation_audit_logs (
                audit_id, application_id, rule_version_id, input_snapshot,
                rule_trace, decision_outcome, computed_apr, outcome_checksum, evaluated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                audit_id,
                app_id,
                rule_version["rule_version_id"],
                json.dumps(input_snapshot),
                json.dumps(rule_trace),
                decision,
                float(apr) if apr is not None else None,
                checksum,
                now_iso
            )
        )

    return DecisionResult(
        application_id=app_id,
        decision_status=decision,
        approved_apr=apr,
        dti_ratio=dti,
        credit_score_used=credit_score,
        rule_version_id=rule_version["rule_version_id"],
        outcome_checksum=checksum,
        decision_reasons=reasons,
        created_at=now_iso
    )

@router.get("/applications", summary="List Submitted Loan Applications")
async def list_applications():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM loan_applications ORDER BY created_at DESC;")
        rows = cursor.fetchall()
        
    items = []
    for r in rows:
        d = dict(r)
        items.append({
            "application_id": d["application_id"],
            "applicant_name": d["applicant_name"],
            "requested_amount": Decimal(str(d["requested_amount"])),
            "term_months": d["term_months"],
            "annual_income": Decimal(str(d["annual_income"])),
            "monthly_debt": Decimal(str(d["monthly_debt"])),
            "decision_status": d["decision_status"],
            "approved_apr": Decimal(str(d["approved_apr"])) if d["approved_apr"] is not None else None,
            "dti_ratio": Decimal(str(d["dti_ratio"])),
            "credit_score_used": d["credit_score_used"],
            "outcome_checksum": d["outcome_checksum"],
            "created_at": str(d["created_at"])
        })
    return {"items": items, "total": len(items)}

@router.get("/applications/{application_id}", response_model=LoanApplicationDetail, summary="Get Application Details")
async def get_application(application_id: str):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM loan_applications WHERE application_id = ?;", (application_id,))
        row = cursor.fetchone()
        
    if not row:
        raise HTTPException(status_code=404, detail=f"Loan application '{application_id}' not found")
        
    d = dict(row)
    reasons = json.loads(d["decision_reasons"]) if isinstance(d["decision_reasons"], str) else d["decision_reasons"]
    trace = json.loads(d["rule_trace"]) if isinstance(d["rule_trace"], str) else d["rule_trace"]

    return LoanApplicationDetail(
        application_id=d["application_id"],
        applicant_name=d["applicant_name"],
        requested_amount=Decimal(str(d["requested_amount"])),
        term_months=d["term_months"],
        annual_income=Decimal(str(d["annual_income"])),
        monthly_debt=Decimal(str(d["monthly_debt"])),
        decision_status=d["decision_status"],
        approved_apr=Decimal(str(d["approved_apr"])) if d["approved_apr"] is not None else None,
        dti_ratio=Decimal(str(d["dti_ratio"])),
        credit_score_used=d["credit_score_used"],
        rule_version_id=d["rule_version_id"],
        outcome_checksum=d["outcome_checksum"],
        decision_reasons=reasons or [],
        rule_trace=trace or {},
        created_at=str(d["created_at"])
    )
