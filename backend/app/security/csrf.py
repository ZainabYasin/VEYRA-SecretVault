
import secrets

from fastapi import HTTPException, status


def validate_csrf_token(
    session: dict,
    submitted_token: str
) -> bool:

    if not session or not submitted_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token is missing"
        )

    stored_token = session.get("csrf_token")

    if not stored_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token is unavailable"
        )

    if not secrets.compare_digest(
        stored_token,
        submitted_token
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid CSRF token"
        )

    return True
