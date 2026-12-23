"""Audit Ledger and Parity Replay Test Suite."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db_cursor, ensure_db_initialized

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    ensure_db_initialized()

def test_audit_replay_parity_verification():
    """[ARCH-11952-AC7] Given an administrator on /admin/audit-logs, when 'Verify Replay'

    is clicked, then replay parity is verified against the historical SHA-256 checksum.
    """
    # 1. Fetch available audit logs
    list_res = client.get("/api/v1/audit-logs")
    assert list_res.status_code == 200
    logs = list_res.json()["items"]
    assert len(logs) > 0

    target_audit_id = logs[0]["audit_id"]

    # 2. Replay target execution
    replay_res = client.post(f"/api/v1/audit-logs/{target_audit_id}/replay")
    assert replay_res.status_code == 200

    data = replay_res.json()
    assert data["parity_verified"] is True
    assert data["historical_checksum"] == data["recomputed_checksum"]
    assert len(data["recomputed_checksum"]) == 64
    assert data["audit_id"] == target_audit_id

def test_audit_replay_detects_tampering():
    """Ensure that any manual database tampering in input_snapshot fails parity verification."""
    # Create an application
    create_res = client.post("/api/v1/applications", json={
        "applicant_name": "Tamper Test User",
        "requested_amount": 10000.00,
        "term_months": 24,
        "annual_income": 60000.00,
        "monthly_debt": 500.00,
        "credit_score": 750
    })
    assert create_res.status_code == 201

    # Find its audit record
    with get_db_cursor() as cursor:
        cursor.execute("SELECT * FROM evaluation_audit_logs ORDER BY evaluated_at DESC LIMIT 1;")
        audit_row = cursor.fetchone()
        audit_id = audit_row["audit_id"]

        # Tamper with the snapshot: increase monthly_debt to $2500
        cursor.execute(
            """
            UPDATE evaluation_audit_logs
            SET input_snapshot = replace(input_snapshot, '500', '2500')
            WHERE audit_id = ?;
            """,
            (audit_id,)
        )

    replay_res = client.post(f"/api/v1/audit-logs/{audit_id}/replay")
    assert replay_res.status_code == 200
    data = replay_res.json()
    assert data["parity_verified"] is False
    assert data["historical_checksum"] != data["recomputed_checksum"]
