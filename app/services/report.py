from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.report import Report
from app.schemas.report import ReportCreate


# 1. CREATE REPORT
def create_report(
    db: Session,
    report_data: ReportCreate,
    generated_by: int,
):
    new_report = Report(
        **report_data.model_dump(),
        generated_by=generated_by,
        status="pending",
    )

    try:
        db.add(new_report)
        db.commit()
        db.refresh(new_report)

        return new_report

    except IntegrityError:
        db.rollback()
        raise ValueError("Unable to create report")


# 2. GET ALL REPORTS
def get_all_reports(
    db: Session,
    generated_by: int = None,
    report_type: str = None,
    status: str = None,
):
    query = db.query(Report)

    if generated_by is not None:
        query = query.filter(
            Report.generated_by == generated_by
        )

    if report_type is not None:
        query = query.filter(
            Report.report_type == report_type
        )

    if status is not None:
        query = query.filter(
            Report.status == status
        )

    return query.order_by(
        Report.generated_at.desc()
    ).all()


# 3. GET REPORT BY ID
def get_report_by_id(
    db: Session,
    report_id: int,
):
    return db.query(Report).filter(
        Report.id == report_id
    ).first()


# 4. UPDATE REPORT
def update_report(
    db: Session,
    report_id: int,
    file_path: str = None,
    status: str = None,
):
    report = get_report_by_id(
        db,
        report_id,
    )

    if not report:
        return None

    if file_path is not None:
        report.file_path = file_path

    if status is not None:
        allowed_statuses = [
            "pending",
            "processing",
            "completed",
            "failed",
        ]

        if status not in allowed_statuses:
            raise ValueError(
                "Invalid report status"
            )

        report.status = status

    try:
        db.commit()
        db.refresh(report)

        return report

    except IntegrityError:
        db.rollback()
        raise ValueError("Unable to update report")


# 5. DELETE REPORT
def delete_report(
    db: Session,
    report_id: int,
):
    report = get_report_by_id(
        db,
        report_id,
    )

    if not report:
        return False

    try:
        db.delete(report)
        db.commit()

        return True

    except IntegrityError:
        db.rollback()
        raise ValueError("Unable to delete report")
