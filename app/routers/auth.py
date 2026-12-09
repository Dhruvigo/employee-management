from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import inspect as sqlalchemy_inspect
from datetime import date, datetime, timezone
from decimal import Decimal

from app.database import get_db

from app.schemas.user import (
    UserCreate,
    UserLogin,
    UserResponse,
    TokenResponse,
    RefreshTokenRequest
)

from app.services import user as user_service
from app.services import refresh_token as refresh_token_service

from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_access_token,
    verify_refresh_token
)

from app.core.dependencies import (
    get_current_user,
    bearer_scheme
)

from app.models.user import User
from app.models.access_token_blacklist import AccessTokenBlacklist

from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# HELPER: AUDIT-SAFE USER DICTIONARY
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


# HELPER: TOKEN EXPIRATION
def get_token_expiration(payload):
    expiration = payload.get("exp")

    if not expiration:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token expiration"
        )

    return datetime.fromtimestamp(
        expiration,
        tz=timezone.utc
    )


# 1. REGISTER USER
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    user: UserCreate,
    db: Session = Depends(get_db)
):
    try:
        registered_user = user_service.register_user(
            user,
            db
        )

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
            status_code=status.HTTP_409_CONFLICT,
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
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error)
        )

    access_token = create_access_token({
        "sub": str(user.id)
    })

    refresh_token = create_refresh_token({
        "sub": str(user.id)
    })

    refresh_payload = verify_refresh_token(
        refresh_token
    )

    expires_at = get_token_expiration(
        refresh_payload
    )

    try:
        refresh_token_service.store_refresh_token(
            db=db,
            user_id=user.id,
            token=refresh_token,
            expires_at=expires_at
        )

        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not store refresh token"
        )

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

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


# 3. REFRESH ACCESS TOKEN
@router.post(
    "/refresh",
    response_model=TokenResponse
)
def refresh_access_token(
    data: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    # Verify refresh JWT
    payload = verify_refresh_token(
        data.refresh_token
    )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    try:
        user_id = int(user_id)

    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    try:
        stored_token = (
            refresh_token_service.get_valid_refresh_token(
                db=db,
                user_id=user.id,
                token=data.refresh_token
            )
        )

        if not stored_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is invalid, expired, or revoked"
            )

        # Revoke old token
        refresh_token_service.revoke_refresh_token(
            db=db,
            refresh_token=stored_token
        )

        # Generate new tokens
        access_token = create_access_token({
            "sub": str(user.id)
        })

        new_refresh_token = create_refresh_token({
            "sub": str(user.id)
        })

        new_payload = verify_refresh_token(
            new_refresh_token
        )

        new_expires_at = get_token_expiration(
            new_payload
        )

        # Store replacement token
        refresh_token_service.store_refresh_token(
            db=db,
            user_id=user.id,
            token=new_refresh_token,
            expires_at=new_expires_at
        )

        # Commit revocation + replacement together
        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not refresh token"
        )

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


# 4. LOGOUT USER
# LOGOUT USER
@router.post(
    "/logout",
    status_code=status.HTTP_200_OK
)
def logout(
    data: RefreshTokenRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    # Verify access token
    access_payload = verify_access_token(
        credentials.credentials
    )

    access_user_id = access_payload.get("sub")
    access_jti = access_payload.get("jti")
    access_exp = access_payload.get("exp")

    if not access_user_id or not access_jti or not access_exp:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )

    try:
        access_user_id = int(access_user_id)

    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token"
        )

    # Verify refresh token
    refresh_payload = verify_refresh_token(
        data.refresh_token
    )

    refresh_user_id = refresh_payload.get("sub")

    try:
        refresh_user_id = int(refresh_user_id)

    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    # Ensure both tokens belong to same user
    if access_user_id != refresh_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tokens do not belong to the same user"
        )

    # Find valid refresh token in database
    stored_token = (
        refresh_token_service.get_valid_refresh_token(
            db=db,
            user_id=refresh_user_id,
            token=data.refresh_token
        )
    )

    if not stored_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid, expired, or revoked"
        )

    # Add access token to blacklist and revoke refresh token
    try:
        blacklisted_token = AccessTokenBlacklist(
            jti=access_jti,
            user_id=access_user_id,
            expires_at=datetime.fromtimestamp(
                access_exp,
                tz=timezone.utc
            )
        )

        db.add(blacklisted_token)

        refresh_token_service.revoke_refresh_token(
            db=db,
            refresh_token=stored_token
        )

        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not logout user"
        )

    return {
        "message": "User logged out successfully"
    }


# 5. GET LOGGED-IN USER
@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user
