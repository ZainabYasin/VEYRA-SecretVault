import json
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import AuditLogCreate
from app.security.hmac_utils import hmac_sign_hex, hmac_verify_hex
from app.security.key_management import get_audit_hmac_key

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"]
)

audit_collection = db["audit_logs"]


def _canonical_audit_payload(
    actor_id: str,
    action: str,
    target_id: str,
    timestamp: str,
    previous_hash: str,
    key_version: int,
) -> str:
    return json.dumps(
        {
            "actor_id": actor_id,
            "action": action,
            "target_id": target_id,
            "timestamp": timestamp,
            "previous_hash": previous_hash,
            "key_version": key_version,
        },
        sort_keys=True,
        separators=(",", ":"),
    )


# Create a new audit log
@router.post("/")
def create_audit_log(log: AuditLogCreate):

    log_data = log.model_dump()

    last_log = audit_collection.find_one(sort=[("_id", -1)])
    last_hash = last_log.get("entry_hash", "") if last_log else ""
    if len(last_hash) == 64 and all(c in "0123456789abcdefABCDEF" for c in last_hash):
        previous_hash = last_hash
    else:
        previous_hash = "0" * 64

    timestamp = datetime.now(timezone.utc).isoformat()
    key_version = 1
    payload = _canonical_audit_payload(
        actor_id=log_data["actor_id"],
        action=log_data["action"],
        target_id=log_data["target_id"],
        timestamp=timestamp,
        previous_hash=previous_hash,
        key_version=key_version,
    )
    entry_hash = hmac_sign_hex(payload, get_audit_hmac_key())

    log_data["timestamp"] = timestamp
    log_data["previous_hash"] = previous_hash
    log_data["entry_hash"] = entry_hash
    log_data["key_version"] = key_version

    result = audit_collection.insert_one(log_data)

    return {
        "message": "Audit log created successfully",
        "log_id": str(result.inserted_id),
        "entry_hash": entry_hash,
    }


# Retrieve all audit logs
@router.get("/")
def get_all_audit_logs():

    logs = list(audit_collection.find().sort("timestamp", 1))

    for log in logs:
        log["_id"] = str(log["_id"])

    return logs


# Verify the HMAC hash chain integrity
@router.get("/verify-chain")
def verify_audit_chain():

    logs = list(audit_collection.find().sort("_id", 1))
    hmac_key = get_audit_hmac_key()
    expected_prev_hash = "0" * 64
    verified_count = 0

    for log in logs:
        if log.get("entry_hash") == "PHASE1_PLACEHOLDER_NOT_A_REAL_HMAC":
            continue

        if log.get("previous_hash") != expected_prev_hash:
            return {
                "status": "tampered",
                "broken_log_id": str(log["_id"]),
                "reason": "previous_hash does not match preceding entry_hash",
            }

        ts = log.get("timestamp")
        timestamp_str = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
        payload = _canonical_audit_payload(
            actor_id=log.get("actor_id", ""),
            action=log.get("action", ""),
            target_id=log.get("target_id", ""),
            timestamp=timestamp_str,
            previous_hash=log.get("previous_hash", ""),
            key_version=log.get("key_version", 1),
        )
        if not hmac_verify_hex(payload, log.get("entry_hash", ""), hmac_key):
            return {
                "status": "tampered",
                "broken_log_id": str(log["_id"]),
                "reason": "HMAC verification failed",
            }

        expected_prev_hash = log["entry_hash"]
        verified_count += 1

    return {
        "status": "intact",
        "verified_entries": verified_count,
    }


# Retrieve one audit log by ID
@router.get("/{log_id}")
def get_audit_log_by_id(log_id: str):

    if not ObjectId.is_valid(log_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid audit log ID"
        )

    log = audit_collection.find_one({
        "_id": ObjectId(log_id)
    })

    if log is None:
        raise HTTPException(
            status_code=404,
            detail="Audit log not found"
        )

    log["_id"] = str(log["_id"])

    return log