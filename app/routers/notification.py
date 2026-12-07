from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import inspect as sqlalchemy_inspect
from datetime import date, datetime
from decimal import Decimal

from app.database import get_db
from app.core.dependencies import require_admin, require_employee

from app.schemas.notification import (
    NotificationCreate,
    NotificationResponse
)

from app.services import notification as notification_service
from app.services.audit_log import create_audit_log


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notification Management"]
)


# Helper: Convert notification model to audit-log-safe dictionary
def get_notification_values(notification):
    if not notification:
        return None

    values = {}

    for column in sqlalchemy_inspect(notification).mapper.column_attrs:
        value = getattr(notification, column.key)

        if isinstance(value, (datetime, date)):
            value = value.isoformat()

        elif isinstance(value, Decimal):
            value = str(value)

        values[column.key] = value

    return values


# Helper: Mark notification read status in audit values
def get_read_values(values):
    if not values:
        return values

    updated_values = values.copy()

    for field in ["is_read", "read"]:
        if field in updated_values:
            updated_values[field] = True
            break

    return updated_values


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
        notification = notification_service.create_notification(
            db=db,
            data=data
        )

        create_audit_log(
            db=db,
            entity="Notification",
            action="CREATE",
            user_id=current_user.id,
            entity_id=notification.id,
            description=f"Notification created for employee",
            old_values=None,
            new_values=get_notification_values(notification)
        )

        return notification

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
    notifications = notification_service.get_employee_notifications(
        db,
        employee_id=current_user.employee_id,
        unread_only=True
    )

    old_values_list = []

    for notification in notifications:
        old_values_list.append({
            "notification_id": notification.id,
            "old_values": get_notification_values(notification)
        })

    notification_service.mark_all_notifications_as_read(
        db,
        employee_id=current_user.employee_id
    )

    for item in old_values_list:
        old_values = item["old_values"]

        create_audit_log(
            db=db,
            entity="Notification",
            action="UPDATE",
            user_id=current_user.id,
            entity_id=item["notification_id"],
            description="Employee marked notification as read",
            old_values=old_values,
            new_values=get_read_values(old_values)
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
    existing_notifications = notification_service.get_employee_notifications(
        db,
        employee_id=current_user.employee_id,
        unread_only=False
    )

    existing_notification = next(
        (
            notification
            for notification in existing_notifications
            if notification.id == notification_id
        ),
        None
    )

    if not existing_notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    old_values = get_notification_values(existing_notification)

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

    create_audit_log(
        db=db,
        entity="Notification",
        action="UPDATE",
        user_id=current_user.id,
        entity_id=notification.id,
        description="Employee marked notification as read",
        old_values=old_values,
        new_values=get_notification_values(notification)
    )

    return notification


# 6. EMPLOYEE: DELETE MY NOTIFICATION
@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_employee)
):
    existing_notifications = notification_service.get_employee_notifications(
        db,
        employee_id=current_user.employee_id,
        unread_only=False
    )

    notification = next(
        (
            item
            for item in existing_notifications
            if item.id == notification_id
        ),
        None
    )

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    old_values = get_notification_values(notification)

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

    create_audit_log(
        db=db,
        entity="Notification",
        action="DELETE",
        user_id=current_user.id,
        entity_id=notification_id,
        description="Employee deleted their notification",
        old_values=old_values,
        new_values=None
    )

    return {
        "message": "Notification deleted successfully"
    }
