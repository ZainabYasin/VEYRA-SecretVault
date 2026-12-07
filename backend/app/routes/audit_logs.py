from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import AuditLogCreate

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"]
)

audit_collection = db["audit_logs"]


# Create a new audit log
@router.post("/")
def create_audit_log(log: AuditLogCreate):

    log_data = log.model_dump()

    log_data["timestamp"] = datetime.now(timezone.utc)
    log_data["previous_hash"] = "PHASE1_PLACEHOLDER_NOT_A_REAL_HASH"
    log_data["entry_hash"] = "PHASE1_PLACEHOLDER_NOT_A_REAL_HMAC"
    log_data["key_version"] = 1

    result = audit_collection.insert_one(log_data)

    return {
        "message": "Audit log created successfully",
        "log_id": str(result.inserted_id)
    }


# Retrieve all audit logs
@router.get("/")
def get_all_audit_logs():

    logs = list(audit_collection.find().sort("timestamp", 1))

    for log in logs:
        log["_id"] = str(log["_id"])

    return logs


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