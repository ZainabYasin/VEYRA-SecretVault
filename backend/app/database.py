
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING
from pymongo.collation import Collation

# Find the project's root directory
ROOT_DIR = Path(__file__).resolve().parents[2]

# Load the .env file from the project root
load_dotenv(ROOT_DIR / ".env")

# Read database settings
MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")

# Check whether required settings exist
if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is missing from the .env file.")

if not DATABASE_NAME:
    raise RuntimeError("DATABASE_NAME is missing from the .env file.")

# Connect to MongoDB Atlas
client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=5000
)

# Select the SecureVault database
db = client[DATABASE_NAME]


def ensure_indexes():
    # Ensure every email is unique, ignoring uppercase/lowercase differences
    db.users.create_index(
        [("email", ASCENDING)],
        unique=True,
        collation=Collation(locale="en", strength=2),
        name="unique_email_case_insensitive"
    )

    # Ensure one customer profile per user
    db.customer_profiles.create_index(
        [("user_id", ASCENDING)],
        unique=True,
        name="unique_customer_profile_user"
    )

    # Improve loan lookups by customer
    db.loans.create_index(
        [("customer_user_id", ASCENDING)],
        name="loans_customer_user_id"
    )

    # Ensure every session token hash is unique
    db.sessions.create_index(
        [("session_token_hash", ASCENDING)],
        unique=True,
        name="unique_session_token_hash"
    )

    # Improve session lookups by user
    db.sessions.create_index(
        [("user_id", ASCENDING)],
        name="sessions_user_id"
    )

    # Automatically clean up expired sessions
    db.sessions.create_index(
        [("expires_at", ASCENDING)],
        expireAfterSeconds=0,
        name="sessions_expiry_ttl"
    )


def check_database_connection():
    client.admin.command("ping")
    return True
