"""Rule Version Lifecycle and Simulator Drawer REST Endpoints."""
import json
import uuid
import hashlib
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, status

from app.models.schemas import (
    RuleVersionCreate,
    RuleVersionResponse,
    SimulationRequest,
    SimulationResponse,
    RulePublishRequest
)
from app.services.evaluator import evaluate_loan
from app.database import get_db_cursor

router = APIRouter(prefix="/api/v1", tags=["Rules"])

@router.get("/rules", summary="List All Decision Rule Versions")
async def list_rules():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM rule_versions ORDER BY version_number DESC;")
        rows = cursor.fetchall()
        
    items = []
    for r in rows:
        d = dict(r)
        items.append({
            "rule_version_id": d["rule_version_id"],
            "version_number": d["version_number"],
            "status": d["status"],
            "max_loan_amount": Decimal(str(d["max_loan_amount"])),
            "min_annual_income": Decimal(str(d["min_annual_income"])),
            "max_dti_ratio": Decimal(str(d["max_dti_ratio"])),
            "min_credit_score": d["min_credit_score"],
            "base_interest_rate": Decimal(str(d["base_interest_rate"])),
            "borderline_credit_min": d["borderline_credit_min"],
            "borderline_credit_max": d["borderline_credit_max"],
            "config_checksum": d["config_checksum"],
            "created_at": str(d["created_at"])
        })
    return {"items": items, "total": len(items)}

@router.post(
    "/rules",
    response_model=RuleVersionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create Candidate DRAFT Rule Version"
)
async def create_draft_rule(payload: RuleVersionCreate):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT MAX(version_number) AS max_v FROM rule_versions;")
        row = cursor.fetchone()
        next_v = (row["max_v"] or 0) + 1 if row else 1

        v_id = f"rule-v{next_v}-draft-{uuid.uuid4().hex[:6]}"
        now_iso = datetime.now(timezone.utc).isoformat()

        cfg_str = json.dumps({
            "version": next_v,
            "max_loan_amount": str(payload.max_loan_amount),
            "min_annual_income": str(payload.min_annual_income),
            "max_dti_ratio": str(payload.max_dti_ratio),
            "min_credit_score": payload.min_credit_score,
            "base_interest_rate": str(payload.base_interest_rate)
        }, sort_keys=True)
        checksum = hashlib.sha256(cfg_str.encode("utf-8")).hexdigest()

        cursor.execute(
            """
            INSERT INTO rule_versions (
                rule_version_id, version_number, status, max_loan_amount,
                min_annual_income, max_dti_ratio, min_credit_score,
                base_interest_rate, borderline_credit_min, borderline_credit_max,
                formula_config, config_checksum, created_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                v_id,
                next_v,
                "DRAFT",
                float(payload.max_loan_amount),
                float(payload.min_annual_income),
                float(payload.max_dti_ratio),
                payload.min_credit_score,
                float(payload.base_interest_rate),
                payload.borderline_credit_min,
                payload.borderline_credit_max,
                cfg_str,
                checksum,
                "usr-admin-01",
                now_iso
            )
        )

    return RuleVersionResponse(
        rule_version_id=v_id,
        version_number=next_v,
        status="DRAFT",
        max_loan_amount=payload.max_loan_amount,
        min_annual_income=payload.min_annual_income,
        max_dti_ratio=payload.max_dti_ratio,
        min_credit_score=payload.min_credit_score,
        base_interest_rate=payload.base_interest_rate,
        borderline_credit_min=payload.borderline_credit_min,
        borderline_credit_max=payload.borderline_credit_max,
        config_checksum=checksum,
        created_at=now_iso
    )

@router.post(
    "/rules/{rule_version_id}/simulate",
    response_model=SimulationResponse,
    summary="Execute Dry-Run Simulation (Zero Application State Persistence)"
)
async def simulate_rule_evaluation(rule_version_id: str, payload: SimulationRequest):
    # AC-06: Runs evaluation against candidate rule inputs without writing to loan_applications
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM rule_versions WHERE rule_version_id = ?;", (rule_version_id,))
        row = cursor.fetchone()
        
    if not row:
        raise HTTPException(status_code=404, detail=f"Rule version '{rule_version_id}' not found")
        
    rule_version = dict(row)

    decision, apr, dti, checksum, reasons, rule_trace = evaluate_loan(
        applicant_name="Dry-Run Simulator Applicant",
        requested_amount=payload.requested_amount,
        term_months=payload.term_months,
        annual_income=payload.annual_income,
        monthly_debt=payload.monthly_debt,
        credit_score=payload.credit_score,
        rule_version=rule_version
    )

    return SimulationResponse(
        decision_outcome=decision,
        computed_apr=apr,
        dti_ratio=dti,
        credit_score=payload.credit_score,
        outcome_checksum=checksum,
        rule_trace=rule_trace,
        rule_version_id=rule_version_id
    )

@router.post("/rules/{rule_version_id}/publish", summary="Promote Rule to Live Production")
async def publish_rule(rule_version_id: str, payload: RulePublishRequest = None):
    # Single ACTIVE rule constraint: archive current active, promote candidate
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM rule_versions WHERE rule_version_id = ?;", (rule_version_id,))
        target_rule = cursor.fetchone()
        
        if not target_rule:
            raise HTTPException(status_code=404, detail=f"Rule version '{rule_version_id}' not found")
            
        if target_rule["status"] == "ACTIVE":
            return {"rule_version_id": rule_version_id, "status": "ACTIVE", "message": "Rule is already ACTIVE"}

        # Atomically archive current active rule(s)
        cursor.execute("UPDATE rule_versions SET status = 'ARCHIVED' WHERE status = 'ACTIVE';")
        # Promote target rule
        cursor.execute("UPDATE rule_versions SET status = 'ACTIVE' WHERE rule_version_id = ?;", (rule_version_id,))

    return {
        "rule_version_id": rule_version_id,
        "status": "ACTIVE",
        "message": f"Rule version '{rule_version_id}' successfully promoted to ACTIVE."
    }
