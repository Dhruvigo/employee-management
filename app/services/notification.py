from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.employee import Employee
from app.schemas.notification import NotificationCreate


# 1. CREATE NOTIFICATION
def create_notification(db: Session, data: NotificationCreate):

    employee = db.query(Employee).filter(
        Employee.id == data.employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    try:
        notification = Notification(**data.model_dump())

        db.add(notification)
        db.commit()
        db.refresh(notification)

        return notification

    except Exception:
        db.rollback()
        raise


# 2. GET EMPLOYEE NOTIFICATIONS
def get_employee_notifications(
    db: Session,
    employee_id: int,
    unread_only: bool = False
):

    query = db.query(Notification).filter(
        Notification.employee_id == employee_id
    )

    if unread_only:
        query = query.filter(Notification.is_read.is_(False))

    return query.order_by(
        Notification.created_at.desc()
    ).all()


# 3. GET UNREAD NOTIFICATION COUNT
def get_unread_count(db: Session, employee_id: int):

    return db.query(Notification).filter(
        Notification.employee_id == employee_id,
        Notification.is_read == False
    ).count()


# 4. MARK NOTIFICATION AS READ
def mark_notification_as_read(
    db: Session,
    notification_id: int,
    employee_id: int
):

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.employee_id == employee_id
    ).first()

    if not notification:
        return None

    try:
        notification.is_read = True

        db.commit()
        db.refresh(notification)

        return notification

    except Exception:
        db.rollback()
        raise


# 5. MARK ALL NOTIFICATIONS AS READ
def mark_all_notifications_as_read(
    db: Session,
    employee_id: int
):

    try:
        db.query(Notification).filter(
            Notification.employee_id == employee_id,
            Notification.is_read == False
        ).update(
            {Notification.is_read: True},
            synchronize_session=False
        )

        db.commit()

        return True

    except Exception:
        db.rollback()
        raise


# 6. DELETE NOTIFICATION
def delete_notification(
    db: Session,
    notification_id: int,
    employee_id: int
):

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.employee_id == employee_id
    ).first()

    if not notification:
        return None

    try:
        db.delete(notification)
        db.commit()

        return True

    except Exception:
        db.rollback()
        raise
