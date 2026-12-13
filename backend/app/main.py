from contextlib import asynccontextmanager
from pathlib import Path
from fastapi.responses import FileResponse

from fastapi import FastAPI
from fastapi import HTTPException
from pymongo.errors import PyMongoError

from app.database import check_database_connection, ensure_indexes
from app.routes.loans import router as loans_router
from app.routes.users import router as users_router
from app.routes.customer_profiles import router as customer_profiles_router
from app.routes.audit_logs import router as audit_logs_router
from app.routes import auth
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Check MongoDB connection
    check_database_connection()

    # Create required database indexes
    ensure_indexes()

    yield


FRONTEND_FILE = (
    Path(__file__).resolve().parents[2]
    / "VEYRA secretvault"
    / "frontend-preview"
    / "veyra (3).html"
)

app = FastAPI(
    title="SecureVault Micro-Finance API",
    description="Backend API for the SecureVault Micro-Finance system",
    version="1.0.0",
    lifespan=lifespan
)
app.include_router(loans_router)
app.include_router(users_router)
app.include_router(customer_profiles_router)
app.include_router(audit_logs_router)
app.include_router(auth.router)

@app.get("/app", include_in_schema=False)
def serve_frontend():
    return FileResponse(
        path=FRONTEND_FILE,
        media_type="text/html"
    )

@app.get("/")
def home():
    return {
        "message": "Welcome to SecureVault Micro-Finance",
        "status": "Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
@app.get("/database-health")
def database_health_check():
    try:
        check_database_connection()
        return {
            "status": "connected",
            "message": "MongoDB Atlas connection successful"
        }

    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Could not connect to MongoDB Atlas"
        )
