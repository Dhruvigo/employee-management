from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.holiday import Holiday
from app.schemas.holiday import HolidayCreate, HolidayUpdate


# 1. CREATE HOLIDAY
def create_holiday(db: Session, data: HolidayCreate):

    existing = db.query(Holiday).filter(
        Holiday.holiday_date == data.holiday_date
    ).first()

    if existing:
        raise ValueError("Holiday already exists on this date")

    try:
        holiday = Holiday(**data.model_dump())

        db.add(holiday)
        db.commit()
        db.refresh(holiday)

        return holiday

    except IntegrityError:
        db.rollback()
        raise ValueError("Holiday already exists on this date")

    except Exception:
        db.rollback()
        raise


# 2. GET ALL HOLIDAYS
def get_holidays(
    db: Session,
    year=None,
    holiday_type=None,
    is_active=None
):

    query = db.query(Holiday)

    if year is not None:
        from datetime import date

        query = query.filter(
            Holiday.holiday_date >= date(year, 1, 1),
            Holiday.holiday_date < date(year + 1, 1, 1)
        )

    if holiday_type:
        query = query.filter(
            Holiday.holiday_type == holiday_type
        )

    if is_active is not None:
        query = query.filter(
            Holiday.is_active == is_active
        )

    return query.order_by(Holiday.holiday_date.asc()).all()


# 3. GET HOLIDAY BY ID
def get_holiday_by_id(db: Session, holiday_id: int):

    return db.query(Holiday).filter(
        Holiday.id == holiday_id
    ).first()


# 4. UPDATE HOLIDAY
def update_holiday(
    db: Session,
    holiday_id: int,
    data: HolidayUpdate
):

    holiday = get_holiday_by_id(db, holiday_id)

    if not holiday:
        return None

    update_data = data.model_dump(exclude_unset=True)

    if "holiday_date" in update_data and update_data["holiday_date"] is not None:

        existing = db.query(Holiday).filter(
            Holiday.holiday_date == update_data["holiday_date"],
            Holiday.id != holiday_id
        ).first()

        if existing:
            raise ValueError("Another holiday already exists on this date")

    try:
        for field, value in update_data.items():
            setattr(holiday, field, value)

        db.commit()
        db.refresh(holiday)

        return holiday

    except IntegrityError:
        db.rollback()
        raise ValueError("Holiday already exists on this date")

    except Exception:
        db.rollback()
        raise


# 5. DELETE HOLIDAY
def delete_holiday(db: Session, holiday_id: int):

    holiday = get_holiday_by_id(db, holiday_id)

    if not holiday:
        return None

    try:
        db.delete(holiday)
        db.commit()

        return True

    except Exception:
        db.rollback()
        raise
