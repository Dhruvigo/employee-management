import os
import uuid

from pathlib import Path

from sqlalchemy.orm import Session

from app.models.employee_document import EmployeeDocument
from app.models.employee import Employee


UPLOAD_DIR = Path("uploads/employee_documents")

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".doc",
    ".docx"
}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def upload_employee_document(
    db: Session,
    employee_id: int,
    document_name: str,
    document_type: str,
    file
):
    # Check employee
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    # Validate file extension
    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    # Read file content
    file_content = file.file.read()

    if not file_content:
        raise ValueError("File cannot be empty")

    # Validate file size
    file_size = len(file_content)

    if file_size > MAX_FILE_SIZE:
        raise ValueError("File size cannot exceed 5 MB")

    # Create upload directory
    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Generate unique file name
    unique_filename = (
        f"{uuid.uuid4().hex}{file_extension}"
    )

    file_path = UPLOAD_DIR / unique_filename

    try:
        # Save file
        with open(file_path, "wb") as uploaded_file:
            uploaded_file.write(file_content)

        # Save document details
        document = EmployeeDocument(
            employee_id=employee_id,
            document_name=document_name,
            document_type=document_type,
            file_path=str(file_path),
            file_size=file_size
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return document

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise


def get_employee_documents(
    db: Session,
    employee_id: int
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    return db.query(EmployeeDocument).filter(
        EmployeeDocument.employee_id == employee_id
    ).order_by(
        EmployeeDocument.uploaded_at.desc()
    ).all()


def get_employee_document_by_id(
    db: Session,
    document_id: int
):
    return db.query(EmployeeDocument).filter(
        EmployeeDocument.id == document_id
    ).first()


def delete_employee_document(
    db: Session,
    document_id: int
):
    document = get_employee_document_by_id(
        db,
        document_id
    )

    if not document:
        raise ValueError("Document not found")

    file_path = Path(document.file_path)

    try:
        db.delete(document)
        db.commit()

        if file_path.exists():
            file_path.unlink()

        return document

    except Exception:
        db.rollback()
        raise
