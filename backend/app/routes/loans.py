from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from bson import ObjectId

from app.database import db
from app.schemas import LoanCreate, LoanUpdate, LoanDecisionRequest
from app.security.signatures import sign_decision, verify_decision
from app.security.key_management import load_private_key, load_public_key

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


# Record and sign a loan decision
@router.post("/{loan_id}/decide")
def decide_loan(loan_id: str, payload: LoanDecisionRequest):

    if not ObjectId.is_valid(loan_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid loan ID"
        )

    loan = loans_collection.find_one({"_id": ObjectId(loan_id)})
    if loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    decision_timestamp = datetime.now(timezone.utc).isoformat()
    decision_record = {
        "loan_id": loan_id,
        "decision": payload.decision,
        "officer_id": payload.officer_id,
        "decision_timestamp": decision_timestamp,
        "decision_comment": payload.decision_comment,
    }
    signature = sign_decision(decision_record, load_private_key())

    loans_collection.update_one(
        {"_id": ObjectId(loan_id)},
        {
            "$set": {
                "status": payload.decision,
                "decision": payload.decision,
                "officer_id": payload.officer_id,
                "decision_comment": payload.decision_comment,
                "decision_timestamp": decision_timestamp,
                "decision_signature": signature,
            }
        },
    )

    return {
        "message": "Loan decision recorded and signed successfully",
        "loan_id": loan_id,
        "decision": payload.decision,
        "officer_id": payload.officer_id,
        "decision_timestamp": decision_timestamp,
        "decision_comment": payload.decision_comment,
        "decision_signature": signature,
    }


# Verify a signed loan decision
@router.get("/{loan_id}/verify-signature")
def verify_loan_signature(loan_id: str):

    if not ObjectId.is_valid(loan_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid loan ID"
        )

    loan = loans_collection.find_one({"_id": ObjectId(loan_id)})
    if loan is None:
        raise HTTPException(
            status_code=404,
            detail="Loan application not found"
        )

    if loan.get("decision_signature") is None:
        raise HTTPException(
            status_code=400,
            detail="Loan decision has not been signed yet"
        )

    decision_record = {
        "loan_id": loan_id,
        "decision": loan.get("decision"),
        "officer_id": loan.get("officer_id"),
        "decision_timestamp": loan.get("decision_timestamp"),
        "decision_comment": loan.get("decision_comment"),
    }
    is_valid = verify_decision(decision_record, loan["decision_signature"], load_public_key())

    return {
        "loan_id": loan_id,
        "signature_valid": is_valid,
        "decision": loan.get("decision"),
        "officer_id": loan.get("officer_id"),
    }