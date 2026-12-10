from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers.auth import get_current_user
from app.schemas.audit_log import AuditLogResponse
from app.services.audit_log import (
    get_audit_logs,
    get_audit_log_by_id,
)

router = APIRouter(
    prefix="/api/audit-logs",
    tags=["Audit Logs"]
)


# --------------------------------------------------
# ADMIN CHECK
# --------------------------------------------------
def check_admin(current_user):
    if not current_user.role or current_user.role.lower() != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )


# --------------------------------------------------
# 1. ADMIN: GET ALL AUDIT LOGS
# --------------------------------------------------
@router.get("/", response_model=list[AuditLogResponse])
def list_audit_logs(
    user_id: int | None = Query(None),
    action: str | None = Query(None),
    entity: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    return get_audit_logs(
        db=db,
        user_id=user_id,
        action=action,
        entity=entity,
        skip=skip,
        limit=limit,
    )


# --------------------------------------------------
# 2. EMPLOYEE: GET MY ACTIVITY
# --------------------------------------------------
@router.get("/my-activity", response_model=list[AuditLogResponse])
def get_my_activity(
    action: str | None = Query(None),
    entity: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return get_audit_logs(
        db=db,
        user_id=current_user.id,
        action=action,
        entity=entity,
        skip=skip,
        limit=limit,
    )


# --------------------------------------------------
# 3. ADMIN: GET AUDIT LOG BY ID
# --------------------------------------------------
@router.get("/{log_id}", response_model=AuditLogResponse)
def get_audit_log(
    log_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_admin(current_user)

    audit_log = get_audit_log_by_id(db, log_id)

    if not audit_log:
        raise HTTPException(
            status_code=404,
            detail="Audit log not found"
        )

    return audit_log
