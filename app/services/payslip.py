from io import BytesIO
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from sqlalchemy.orm import Session

from app.models.payroll import Payroll
from app.models.employee import Employee


def generate_payslip(
    db: Session,
    payroll_id: int
):
    # Find payroll record
    payroll = db.query(Payroll).filter(
        Payroll.id == payroll_id
    ).first()

    if not payroll:
        raise ValueError("Payroll not found")

    # Only paid payroll can generate payslip
    if payroll.status != "paid":
        raise ValueError(
            "Payslip is available only for paid payroll"
        )

    # Find employee
    employee = db.query(Employee).filter(
        Employee.id == payroll.employee_id
    ).first()

    if not employee:
        raise ValueError("Employee not found")

    # Create PDF in memory
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PayslipTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        textColor=colors.HexColor("#1F4E79"),
        spaceAfter=8
    )

    subtitle_style = ParagraphStyle(
        "PayslipSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=10,
        textColor=colors.grey
    )

    story = []

    # Header
    story.append(
        Paragraph("EMPLOYEE PAYSLIP", title_style)
    )

    story.append(
        Paragraph(
            f"Salary Statement - {payroll.month:02d}/{payroll.year}",
            subtitle_style
        )
    )

    story.append(Spacer(1, 20))

    # Employee information
    employee_name = (
        f"{employee.first_name} {employee.last_name}"
    )

    employee_data = [
        ["Employee Information", "Details"],
        ["Employee ID", str(employee.id)],
        ["Employee Code", str(employee.employee_code or "-")],
        ["Employee Name", employee_name],
        ["Email", str(employee.email or "-")],
        ["Designation", str(employee.designation or "-")],
        ["Department", str(employee.department or "-")]
    ]

    employee_table = Table(
        employee_data,
        colWidths=[65 * mm, 100 * mm]
    )

    employee_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke)
    ]))

    story.append(employee_table)
    story.append(Spacer(1, 20))

    # Salary information
    salary_data = [
        ["Salary Description", "Amount"],
        ["Basic Salary", f"Rs. {payroll.basic_salary:,.2f}"],
        ["Allowances", f"Rs. {payroll.allowances:,.2f}"],
        ["Deductions", f"Rs. {payroll.deductions:,.2f}"],
        ["Net Salary", f"Rs. {payroll.net_salary:,.2f}"]
    ]

    salary_table = Table(
        salary_data,
        colWidths=[100 * mm, 65 * mm]
    )

    salary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
        ("BACKGROUND", (0, 4), (-1, 4), colors.HexColor("#D9EAD3")),
        ("FONTNAME", (0, 4), (-1, 4), "Helvetica-Bold")
    ]))

    story.append(salary_table)
    story.append(Spacer(1, 20))

    # Payment information
    payment_data = [
        ["Payment Status", payroll.status.upper()],
        [
            "Payment Date",
            payroll.paid_at.strftime("%d-%m-%Y %H:%M")
            if payroll.paid_at else "-"
        ]
    ]

    payment_table = Table(
        payment_data,
        colWidths=[65 * mm, 100 * mm]
    )

    payment_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke)
    ]))

    story.append(payment_table)
    story.append(Spacer(1, 30))

    story.append(
        Paragraph(
            "This is a system-generated payslip.",
            subtitle_style
        )
    )

    # Generate PDF
    document.build(story)

    buffer.seek(0)

    return buffer
