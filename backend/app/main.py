import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.database.database import engine, init_db
from app.routers import (
    attendance, auth, chatbot, company, employees, leave, organization, payroll, reports, skills,
)

logger = logging.getLogger("peoplehub")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # A schema problem must stop the server; continuing would turn it into errors on every request.
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="PeopleHub HRMS - A comprehensive Human Resource Management System",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list({settings.FRONTEND_URL, "http://localhost:8501"}),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(IntegrityError)
def integrity_error(_request: Request, exc: IntegrityError):
    """Constraint violations, e.g. two people saving the same unique value at once."""
    logger.warning("Integrity error: %s", exc.orig)
    return JSONResponse(
        status_code=409, content={"detail": "This change conflicts with existing data."}
    )


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "message": "Welcome to PeopleHub HRMS API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
    }


@app.get("/health")
def health_check():
    """Healthy only when the database answers."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check failed")
        return JSONResponse(status_code=503, content={"status": "unhealthy"})
    return {"status": "healthy", "service": "PeopleHub HRMS API"}


app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(organization.router, prefix="/api/organization", tags=["Organization"])
app.include_router(employees.router, prefix="/api/employees", tags=["Employees"])
app.include_router(attendance.router, prefix="/api/attendance", tags=["Attendance"])
app.include_router(leave.router, prefix="/api/leave", tags=["Leave"])
app.include_router(payroll.router, prefix="/api/payroll", tags=["Payroll"])
app.include_router(skills.router, prefix="/api/skills", tags=["Skills & CV"])
app.include_router(company.router, prefix="/api/company", tags=["Company"])
app.include_router(chatbot.router, prefix="/api/chatbot", tags=["AI Chatbot"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])
