
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr
from datetime import datetime, timezone

from app.database import db
from app.security.password import verify_password

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@router.post("/login")
def login(user_data: LoginRequest):

    email = str(user_data.email).strip().lower()

    user = db.users.find_one({"email": email})

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )

    now = datetime.now(timezone.utc)

    locked_until = user.get("locked_until")

    if locked_until:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)

        if now < locked_until:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account is temporarily locked. Try again later."
            )

        # Previous lockout has expired
        db.users.update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "failed_login_count": 0,
                    "locked_until": None
                }
            }
        )

        user["failed_login_count"] = 0
        user["locked_until"] = None

    password_hash = user.get("password_hash")

    if not password_hash or not verify_password(
        user_data.password,
        password_hash
    ):

        # Atomically increment failed login attempts
        db.users.update_one(
            {"_id": user["_id"]},
            [
                {
                    "$set": {
                        "failed_login_count": {
                            "$add": [
                                {"$ifNull": ["$failed_login_count", 0]},
                                1
                            ]
                        }
                    }
                },
                {
                    "$set": {
                        "locked_until": {
                            "$cond": [
                                {"$gte": ["$failed_login_count", 5]},
                                {"$add": ["$$NOW", 900000]},
                                "$locked_until"
                            ]
                        }
                    }
                }
            ]
        )

        updated_user = db.users.find_one(
            {"_id": user["_id"]},
            {"failed_login_count": 1}
        )

        failed_attempts = updated_user.get(
            "failed_login_count", 0
        )

        if failed_attempts >= 5:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account locked for 15 minutes after five failed attempts."
            )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Successful password verification
    db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "failed_login_count": 0,
                "locked_until": None
            }
        }
    )

    return {
        "message": "Password verified successfully",
        "user_id": str(user["_id"]),
        "email": user["email"],
        "role": user["role"]
    }
