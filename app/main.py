import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.database import engine
from app.routers.employee import router as employee_router
from app.routers.department import router as department_router
from app.routers.auth import router as auth_router
from app.routers.attendance import router as attendance_router
from app.routers.dashboard import router as dashboard_router
from app.routers.leave import router as leave_router
from app.routers import employee_dashboard
from app.routers import payroll
from app.routers import payslip
from app.routers import leave_balance
from app.routers import holiday
from app.routers import notification
from app.routers import employee_document
from app.routers import performance_review
from app.routers import resignation
from app.routers import salary_structure
from app.routers import employee_salary
from app.routers import audit_log
from app.routers import report
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI(
    title=os.getenv(
        "APP_NAME",
        "Employee Management System"
    ),
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(employee_router)
app.include_router(department_router)
app.include_router(auth_router)
app.include_router(attendance_router)
app.include_router(dashboard_router)
app.include_router(leave_router)
app.include_router(employee_dashboard.router)
app.include_router(payroll.router)
app.include_router(payslip.router)
app.include_router(leave_balance.router)
app.include_router(holiday.router)
app.include_router(notification.router)
app.include_router(employee_document.router)
app.include_router(performance_review.router)
app.include_router(resignation.router)
app.include_router(salary_structure.router)
app.include_router(employee_salary.router)  
app.include_router(audit_log.router)
app.include_router(report.router)

@app.get("/")
def home():

    return {
        "success": True,
        "message": "Employee Management System API is running"
    }


@app.get("/health")
def health():

    return {
        "status": "OK",
        "message": "Python FastAPI application is working"
    }


@app.get("/health/database")
def database_health():

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "success": True,
            "database": "PostgreSQL",
            "message": "Database connected successfully"
        }

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        )