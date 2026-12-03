from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import require_admin, require_employee

from app.schemas.notification import (
    NotificationCreate,
    NotificationResponse
)

from app.services import notification as notification_service


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notification Management"]
)


# 1. ADMIN: CREATE NOTIFICATION FOR AN EMPLOYEE
@router.post(
    "/",
    response_model=NotificationResponse,
    status_code=201
)
def create_notification(
    data: NotificationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    try:
        return notification_service.create_notification(
            db=db,
            data=data
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


# 2. EMPLOYEE: GET MY NOTIFICATIONS
@router.get(
    "/",
    response_model=list[NotificationResponse]
)
def get_my_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user=Depends(require_employee)
):
    return notification_service.get_employee_notifications(
        db,
        employee_id=current_user.employee_id,
        unread_only=unread_only
    )


# 3. EMPLOYEE: GET UNREAD NOTIFICATION COUNT
@router.get("/unread-count")
def get_unread_count(
    db: Session = Depends(get_db),
    current_user=Depends(require_employee)
):
    count = notification_service.get_unread_count(
        db,
        employee_id=current_user.employee_id
    )

    return {"unread_count": count}


# 4. EMPLOYEE: MARK ALL NOTIFICATIONS AS READ
@router.put("/read-all")
def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user=Depends(require_employee)
):
    notification_service.mark_all_notifications_as_read(
        db,
        employee_id=current_user.employee_id
    )

    return {
        "message": "All notifications marked as read"
    }


# 5. EMPLOYEE: MARK ONE NOTIFICATION AS READ
@router.put(
    "/{notification_id}/read",
    response_model=NotificationResponse
)
def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_employee)
):
    notification = notification_service.mark_notification_as_read(
        db,
        notification_id=notification_id,
        employee_id=current_user.employee_id
    )

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    return notification


# 6. EMPLOYEE: DELETE MY NOTIFICATION
@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_employee)
):
    result = notification_service.delete_notification(
        db,
        notification_id=notification_id,
        employee_id=current_user.employee_id
    )

    if not result:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    return {
        "message": "Notification deleted successfully"
    }
