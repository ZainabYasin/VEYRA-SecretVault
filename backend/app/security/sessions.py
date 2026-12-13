
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from app.database import db


# Authenticated session duration: 30 minutes
SESSION_DURATION_MINUTES = 30


# Generate a SHA-256 hash of a session token
def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


# Create a new authenticated session
def create_session(user_id: str) -> dict:
    token = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=SESSION_DURATION_MINUTES)

    session_document = {
        "user_id": ObjectId(user_id),
        "session_token_hash": hash_session_token(token),
        "csrf_token": csrf_token,
        "created_at": now,
        "expires_at": expires_at,
        "revoked": False
    }

    db.sessions.insert_one(session_document)

    return {
        "session_token": token,
        "csrf_token": csrf_token,
        "expires_at": expires_at
    }


# Validate a session using its original token
def validate_session(token: str):
    if not token:
        return None

    token_hash = hash_session_token(token)

    session = db.sessions.find_one({
        "session_token_hash": token_hash,
        "revoked": False,
        "expires_at": {"$gt": datetime.now(timezone.utc)}
    })

    if not session:
        return None

    return session


# Revoke a session during logout
def revoke_session(token: str) -> bool:
    if not token:
        return False

    token_hash = hash_session_token(token)

    result = db.sessions.update_one(
        {
            "session_token_hash": token_hash,
            "revoked": False
        },
        {
            "$set": {
                "revoked": True,
                "revoked_at": datetime.now(timezone.utc)
            }
        }
    )

    return result.modified_count == 1
