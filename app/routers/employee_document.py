from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
    status
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pathlib import Path

from app.database import get_db
from app.schemas.employee_document import EmployeeDocumentResponse
from app.services.employee_document import (
    upload_employee_document,
    get_employee_documents,
    get_employee_document_by_id,
    delete_employee_document
)

# Use your existing authentication dependencies
from app.core.dependencies import get_current_user, require_admin


router = APIRouter(
    prefix="/api/employee-documents",
    tags=["Employee Documents"]
)


@router.post(
    "/upload",
    response_model=EmployeeDocumentResponse,
    status_code=status.HTTP_201_CREATED
)
def upload_document(
    employee_id: int = Form(...),
    document_name: str = Form(...),
    document_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    try:
        return upload_employee_document(
            db=db,
            employee_id=employee_id,
            document_name=document_name,
            document_type=document_type,
            file=file
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get(
    "/employee/{employee_id}",
    response_model=list[EmployeeDocumentResponse]
)
def list_employee_documents(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    # Admin can view all employees' documents.
    # Employee can only view their own documents.
    if (
        current_user.role != "admin"
        and current_user.employee_id != employee_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own documents"
        )

    try:
        return get_employee_documents(
            db=db,
            employee_id=employee_id
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/download/{document_id}")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    document = get_employee_document_by_id(
        db=db,
        document_id=document_id
    )

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    if (
        current_user.role != "admin"
        and current_user.employee_id != document.employee_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only download your own documents"
        )

    file_path = Path(document.file_path)

    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file not found"
        )

    return FileResponse(
        path=file_path,
        filename=document.document_name
    )


@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_admin)
):
    try:
        delete_employee_document(
            db=db,
            document_id=document_id
        )

        return {
            "message": "Employee document deleted successfully"
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
