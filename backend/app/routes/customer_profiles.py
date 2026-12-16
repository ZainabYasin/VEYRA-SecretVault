from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import CustomerProfileCreate, CustomerProfileUpdate
from app.security.encryption import encrypt_field, decrypt_field
from app.security.key_management import get_aes_key

router = APIRouter(
    prefix="/customer-profiles",
    tags=["Customer Profiles"]
)

profiles_collection = db["customer_profiles"]


def _decrypt_profile_fields(profile: dict) -> dict:
    """Decrypt sensitive profile fields in-place, masking legacy unencrypted rows."""
    user_id = profile.get("user_id", "")
    aes_key = get_aes_key()
    for field, enc_field in (("national_id", "national_id_encrypted"), ("income", "income_encrypted")):
        encrypted_val = profile.pop(enc_field, None)
        if encrypted_val:
            try:
                profile[field] = decrypt_field(encrypted_val, aes_key, f"{user_id}:{field}")
            except Exception:
                profile[field] = "[LEGACY_UNENCRYPTED_RECORD]"
        else:
            profile[field] = "[LEGACY_UNENCRYPTED_RECORD]"
    return profile


# Create a new customer profile
@router.post("/")
def create_customer_profile(profile: CustomerProfileCreate):

    profile_data = profile.model_dump()
    national_id = profile_data.pop("national_id")
    income = profile_data.pop("income")

    aes_key = get_aes_key()
    profile_data["national_id_encrypted"] = encrypt_field(
        str(national_id), aes_key, f"{profile.user_id}:national_id"
    )
    profile_data["income_encrypted"] = encrypt_field(
        str(income), aes_key, f"{profile.user_id}:income"
    )
    profile_data["created_at"] = datetime.now(timezone.utc)

    try:
        result = profiles_collection.insert_one(profile_data)

    except DuplicateKeyError:
        raise HTTPException(
            status_code=409,
            detail="A customer profile already exists for this user"
        )

    return {
        "message": "Customer profile created successfully",
        "profile_id": str(result.inserted_id)
    }


# Retrieve all customer profiles
@router.get("/")
def get_all_customer_profiles():

    profiles = list(profiles_collection.find())

    for profile in profiles:
        profile["_id"] = str(profile["_id"])
        profile.pop("national_id_encrypted", None)
        profile.pop("income_encrypted", None)

    return profiles


# Retrieve a customer profile by ID
@router.get("/{profile_id}")
def get_customer_profile_by_id(profile_id: str):

    if not ObjectId.is_valid(profile_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid profile ID"
        )

    profile = profiles_collection.find_one({
        "_id": ObjectId(profile_id)
    })

    if profile is None:
        raise HTTPException(
            status_code=404,
            detail="Customer profile not found"
        )

    profile["_id"] = str(profile["_id"])

    return _decrypt_profile_fields(profile)


# Retrieve a customer profile by user ID
@router.get("/user/{user_id}")
def get_customer_profile_by_user_id(user_id: str):

    profile = profiles_collection.find_one({
        "user_id": user_id
    })

    if profile is None:
        raise HTTPException(
            status_code=404,
            detail="Customer profile not found"
        )

    profile["_id"] = str(profile["_id"])

    return _decrypt_profile_fields(profile)


# Update an existing customer profile
@router.patch("/{profile_id}")
def update_customer_profile(
    profile_id: str,
    profile: CustomerProfileUpdate
):

    if not ObjectId.is_valid(profile_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid profile ID"
        )

    update_data = profile.model_dump(exclude_unset=True)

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

    if "national_id" in update_data or "income" in update_data:
        existing = profiles_collection.find_one({"_id": ObjectId(profile_id)})
        if existing is None:
            raise HTTPException(
                status_code=404,
                detail="Customer profile not found"
            )
        user_id = existing["user_id"]
        aes_key = get_aes_key()
        if "national_id" in update_data:
            national_id = update_data.pop("national_id")
            update_data["national_id_encrypted"] = encrypt_field(
                str(national_id), aes_key, f"{user_id}:national_id"
            )
        if "income" in update_data:
            income = update_data.pop("income")
            update_data["income_encrypted"] = encrypt_field(
                str(income), aes_key, f"{user_id}:income"
            )

    result = profiles_collection.update_one(
        {"_id": ObjectId(profile_id)},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Customer profile not found"
        )

    return {
        "message": "Customer profile updated successfully",
        "profile_id": profile_id,
        "updated_fields": update_data
    }

