from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import LoanCreate, LoanUpdate

router = APIRouter(
    prefix="/loans",
    tags=["Loans"]
)

# Select the loans collection
loans_collection = db["loans"]


# Create a new loan application
@router.post("/")
def create_loan(loan: LoanCreate):

    loan_data = loan.model_dump()

    loan_data["status"] = "pending"
    loan_data["decision"] = None
    loan_data["officer_id"] = None
    loan_data["decision_timestamp"] = None
    loan_data["decision_signature"] = None
    loan_data["created_at"] = datetime.now(timezone.utc)

    result = loans_collection.insert_one(loan_data)

    return {
        "message": "Loan application created successfully",
        "loan_id": str(result.inserted_id)
    }


# Retrieve all loan applications
@router.get("/")
def get_all_loans():

    loans = list(loans_collection.find())

    for loan in loans:
        loan["_id"] = str(loan["_id"])

    return loans

# Retrieve a single loan application by ID
@router.get("/{loan_id}")
def get_loan_by_id(loan_id: str):

    if not ObjectId.is_valid(loan_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid loan ID"
        )

    loan = loans_collection.find_one({
        "_id": ObjectId(loan_id)
    })

    if loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    loan["_id"] = str(loan["_id"])

    return loan

# Update an existing loan application
@router.patch("/{loan_id}")
def update_loan(loan_id: str, loan: LoanUpdate):

    if not ObjectId.is_valid(loan_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid loan ID"
        )

    update_data = loan.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    result = loans_collection.update_one(
        {"_id": ObjectId(loan_id)},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    return {
        "message": "Loan application updated successfully",
        "loan_id": loan_id,
        "updated_fields": update_data
    }

# Delete a loan application
@router.delete("/{loan_id}")
def delete_loan(loan_id: str):

    if not ObjectId.is_valid(loan_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid loan ID"
        )

    result = loans_collection.delete_one({
        "_id": ObjectId(loan_id)
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    return {
        "message": "Loan application deleted successfully",
        "loan_id": loan_id
    }