from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import inspect as sqlalchemy_inspect
from datetime import date, datetime
from decimal import Decimal

from app.database import get_db
from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse
)
from app.services import user as user_service
from app.core.security import create_access_token
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# Helper: Convert user model to audit-safe dictionary
# Password fields are excluded.
def get_user_values(user):
    if not user:
        return None

    values = {}

    for column in sqlalchemy_inspect(user).mapper.column_attrs:
        field_name = column.key.lower()

        if "password" in field_name or "token" in field_name:
            continue

        value = getattr(user, column.key)

        if isinstance(value, (datetime, date)):
            value = value.isoformat()

        elif isinstance(value, Decimal):
            value = str(value)

        values[column.key] = value

    return values


# 1. REGISTER USER
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        registered_user = user_service.register_user(user, db)

        create_audit_log(
            db=db,
            entity="User",
            action="CREATE",
            user_id=registered_user.id,
            entity_id=registered_user.id,
            description="User registered successfully",
            old_values=None,
            new_values=get_user_values(registered_user)
        )

        return registered_user

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


# 2. LOGIN USER
@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    data: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        user = user_service.authenticate_user(
            data.email,
            data.password,
            db
        )

    except ValueError as error:
        raise HTTPException(
            status_code=401,
            detail=str(error)
        )

    # Audit successful login only.
    # Never store the password or access token in the audit log.
    create_audit_log(
        db=db,
        entity="User",
        action="LOGIN",
        user_id=user.id,
        entity_id=user.id,
        description="User logged in successfully",
        old_values=None,
        new_values={
            "email": user.email,
            "role": user.role
        }
    )

    token = create_access_token({
        "sub": str(user.id)
    })

    return {
        "access_token": token,
        "token_type": "bearer"
    }


# 3. GET LOGGED-IN USER
@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user
