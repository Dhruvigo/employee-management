from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from sqlalchemy.orm import Session

from app.database import get_db
from app.core.dependencies import get_current_user

from app.models.user import User
from app.models.payroll import Payroll

from app.services.payslip import generate_payslip


router = APIRouter(
    prefix="/api/payslips",
    tags=["Payslip Management"]
)


# -----------------------------------------
# DOWNLOAD PAID PAYSLIP PDF
# -----------------------------------------

@router.get("/{payroll_id}/download")
def download_payslip(
    payroll_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Find payroll
    payroll = db.query(Payroll).filter(
        Payroll.id == payroll_id
    ).first()

    if not payroll:
        raise HTTPException(
            status_code=404,
            detail="Payroll not found"
        )

    # Check user permission
    if current_user.role == "employee":

        if current_user.employee_id != payroll.employee_id:
            raise HTTPException(
                status_code=403,
                detail="You cannot download another employee's payslip"
            )

    elif current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    try:
        pdf_buffer = generate_payslip(
            db,
            payroll_id
        )

        filename = (
            f"payslip_{payroll.year}_{payroll.month:02d}.pdf"
        )

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{filename}"'
                )
            }
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
