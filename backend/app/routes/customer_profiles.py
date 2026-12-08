from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import CustomerProfileCreate, CustomerProfileUpdate

router = APIRouter(
    prefix="/customer-profiles",
    tags=["Customer Profiles"]
)

profiles_collection = db["customer_profiles"]


# Create a new customer profile
@router.post("/")
def create_customer_profile(profile: CustomerProfileCreate):

    profile_data = profile.model_dump()

    profile_data["national_id_encrypted"] = "PHASE1_PLACEHOLDER_NOT_ENCRYPTED"
    profile_data["income_encrypted"] = "PHASE1_PLACEHOLDER_NOT_ENCRYPTED"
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
    profile.pop("national_id_encrypted", None)
    profile.pop("income_encrypted", None)

    return profile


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
    profile.pop("national_id_encrypted", None)
    profile.pop("income_encrypted", None)

    return profile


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

