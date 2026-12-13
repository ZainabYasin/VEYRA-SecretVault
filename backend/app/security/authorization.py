
from fastapi import HTTPException, Request, Depends, status
from app.database import db
from app.security.sessions import validate_session


# Retrieve the currently authenticated user
def get_authenticated_user(session_token: str):

    session = validate_session(session_token)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )

    user = db.users.find_one({
        "_id": session["user_id"]
    })

    if not user or not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or unavailable"
        )

    return user


# Check whether a user has an allowed role
def require_roles(user: dict, allowed_roles: list[str]):

    if user.get("role") not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action"
        )

    return user


# Check whether a customer owns a loan
def check_loan_ownership(user: dict, loan: dict):

    if user.get("role") == "customer":

        if str(user["_id"]) != str(loan.get("customer_user_id")):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot access another customer's loan"
            )

    return loan

# Retrieve the authenticated user from the session cookie
def get_current_user(request: Request):

    session_token = request.cookies.get("securevault_session")

    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    return get_authenticated_user(session_token)
# Create reusable role-based FastAPI dependencies
def require_roles_dependency(*allowed_roles: str):

    def role_checker(user: dict = Depends(get_current_user)):

        return require_roles(user, list(allowed_roles))

    return role_checker