
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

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


def check_database_connection():
    client.admin.command("ping")
    return True
