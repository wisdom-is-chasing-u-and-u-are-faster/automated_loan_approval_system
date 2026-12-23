"""Audit Ledger and Parity Replay REST Endpoints."""
from decimal import Decimal
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, status

from app.models.schemas import AuditLogItem, ReplayResponse
from app.services.replay import replay_and_verify
from app.database import get_db_cursor

router = APIRouter(prefix="/api/v1", tags=["Audit"])

@router.get("/audit-logs", summary="Query Immutable Evaluation Audit Ledger")
async def list_audit_logs():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM evaluation_audit_logs ORDER BY evaluated_at DESC;")
        rows = cursor.fetchall()
        
    items = []
    for r in rows:
        d = dict(r)
        items.append({
            "audit_id": d["audit_id"],
            "application_id": d["application_id"],
            "rule_version_id": d["rule_version_id"],
            "decision_outcome": d["decision_outcome"],
            "computed_apr": Decimal(str(d["computed_apr"])) if d["computed_apr"] is not None else None,
            "outcome_checksum": d["outcome_checksum"],
            "evaluated_at": str(d["evaluated_at"])
        })
    return {"items": items, "total": len(items)}

@router.post(
    "/audit-logs/{audit_id}/replay",
    response_model=ReplayResponse,
    summary="Deterministic Parity Replay Verification"
)
async def replay_audit_log(audit_id: str):
    # AC-07: Replay parity verified against historical SHA-256 checksum
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM evaluation_audit_logs WHERE audit_id = ?;", (audit_id,))
        audit_row = cursor.fetchone()
        
        if not audit_row:
            raise HTTPException(status_code=404, detail=f"Audit execution '{audit_id}' not found")
            
        audit_record = dict(audit_row)
        rule_version_id = audit_record["rule_version_id"]

        cursor.execute("SELECT * FROM rule_versions WHERE rule_version_id = ?;", (rule_version_id,))
        rule_row = cursor.fetchone()
        
        if not rule_row:
            # Fallback to active rule if version missing
            cursor.execute("SELECT * FROM rule_versions WHERE status = 'ACTIVE' LIMIT 1;")
            rule_row = cursor.fetchone()
            
        rule_version = dict(rule_row) if rule_row else {}

    verified, hist_hash, recomp_hash, outcome, apr = replay_and_verify(
        audit_record=audit_record,
        rule_version=rule_version
    )

    return ReplayResponse(
        audit_id=audit_id,
        historical_checksum=hist_hash,
        recomputed_checksum=recomp_hash,
        parity_verified=verified,
        decision_outcome=outcome,
        computed_apr=apr
    )
