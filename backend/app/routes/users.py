from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import UserCreate, UserUpdate
from app.security.password import hash_password

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)

users_collection = db["users"]

# Create a new customer account
@router.post("/")
def create_user(user: UserCreate):

    user_data = user.model_dump(exclude={"password"})

    # Hash the password using Argon2id
    user_data["password_hash"] = hash_password(user.password)

    # Assign customer role automatically
    user_data["role"] = "customer"

    # Initialize account security fields
    user_data["totp_secret_encrypted"] = None
    user_data["failed_login_count"] = 0
    user_data["locked_until"] = None
    user_data["is_active"] = True
    user_data["session_version"] = 0
    user_data["created_at"] = datetime.now(timezone.utc)

    try:
        result = users_collection.insert_one(user_data)

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="A user with this email already exists"
        )

    return {
        "message": "User created successfully",
        "user_id": str(result.inserted_id)
    }

# Retrieve all users
@router.get("/")
def get_all_users():

    users = list(users_collection.find())

    for user in users:
        user["_id"] = str(user["_id"])
        user.pop("password_hash", None)
        user.pop("password", None)
        user.pop("totp_secret_encrypted", None)

    return users


# Retrieve a user by ID
@router.get("/{user_id}")
def get_user_by_id(user_id: str):

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )

    user = users_collection.find_one({
        "_id": ObjectId(user_id)
    })

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    user["_id"] = str(user["_id"])
    user.pop("password_hash", None)
    user.pop("password", None)
    user.pop("totp_secret_encrypted", None)

    return user


# Update an existing user
@router.patch("/{user_id}")
def update_user(user_id: str, user: UserUpdate):

    if not ObjectId.is_valid(user_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID"
        )

    update_data = user.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=400,
            detail="Update fields cannot be null"
        )

    try:
        result = users_collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="A user with this email already exists"
        )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return {
        "message": "User updated successfully",
        "user_id": user_id,
        "updated_fields": update_data
    }
