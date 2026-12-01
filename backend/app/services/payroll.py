"""Payroll calculation and payslip PDFs."""
import calendar
import io
import re
from datetime import date
from typing import Optional

from fastapi import HTTPException, status
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session
from xml.sax.saxutils import escape

from app.models import Employee, Payroll, SalaryDetail
from app.services.attendance import ATTENDED, calendars, count_statuses

EARNINGS = [
    ("basic_salary", "Basic Salary"), ("hra", "HRA"), ("da", "DA"),
    ("transport_allowance", "Transport Allowance"), ("medical_allowance", "Medical Allowance"),
    ("other_allowances", "Other Allowances"),
]
DEDUCTIONS = [
    ("pf_deduction", "PF Deduction"), ("tax_deduction", "Tax Deduction"),
    ("other_deductions", "Other Deductions"),
]


def totals(values: dict) -> dict:
    """Earnings, deductions and net from the individual components."""
    earnings = round(sum(values.get(k) or 0 for k, _ in EARNINGS), 2)
    deductions = round(sum(values.get(k) or 0 for k, _ in DEDUCTIONS), 2)
    if deductions > earnings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Deductions exceed total earnings"
        )
    return {
        "total_earnings": earnings,
        "total_deductions": deductions,
        "net_salary": round(earnings - deductions, 2),
    }


def salary_on(db: Session, employee_id: int, day: date) -> Optional[SalaryDetail]:
    """Salary structure in force on a day."""
    return (
        db.query(SalaryDetail)
        .filter(
            SalaryDetail.employee_id == employee_id,
            SalaryDetail.is_active.is_(True),
            SalaryDetail.effective_date <= day,
        )
        .order_by(SalaryDetail.effective_date.desc(), SalaryDetail.id.desc())
        .first()
    )


def build_payroll(db: Session, employee: Employee, month: int, year: int) -> Optional[Payroll]:
    """Unsaved payroll for one employee and month, or None without a salary structure."""
    first = date(year, month, 1)
    last = date(year, month, calendar.monthrange(year, month)[1])
    salary = salary_on(db, employee.id, last)
    if salary is None:
        return None
    parts = {k: getattr(salary, k) or 0.0 for k, _ in EARNINGS + DEDUCTIONS}
    counts = count_statuses(calendars(db, [employee], first, last)[employee.id])
    return Payroll(
        employee_id=employee.id, month=month, year=year, **parts, **totals(parts),
        days_present=sum(counts[s] for s in ATTENDED), days_absent=counts["absent"],
    )


def payslip_filename(employee: Employee, payroll: Payroll) -> str:
    code = re.sub(r"[^A-Za-z0-9_-]", "_", employee.employee_code)
    return f"payslip_{code}_{payroll.year}_{payroll.month:02d}.pdf"


def _money(value: Optional[float]) -> str:
    return f"${value or 0:,.2f}"


def _table(rows, widths, header_color=colors.grey, bold_last=False) -> Table:
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), header_color),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
    ]
    if bold_last:
        style.append(("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"))
    table = Table(rows, colWidths=widths)
    table.setStyle(TableStyle(style))
    return table


def payslip_pdf(employee: Employee, payroll: Payroll) -> bytes:
    """Render a payslip as PDF bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title="Payslip")
    styles = getSampleStyleSheet()
    name = f"{employee.first_name} {employee.last_name}"
    story = [
        Paragraph(escape(f"Payslip - {name}"), styles["Title"]),
        Spacer(1, 12),
        _table([
            ["Employee Code", employee.employee_code],
            ["Employee Name", name],
            ["Department", employee.department.name if employee.department else "N/A"],
            ["Designation", employee.designation or "N/A"],
            ["Period", f"{calendar.month_name[payroll.month]} {payroll.year}"],
            ["Days Present / Absent", f"{payroll.days_present or 0} / {payroll.days_absent or 0}"],
        ], [150, 300]),
        Spacer(1, 18),
        Paragraph("Earnings", styles["Heading2"]),
        _table(
            [["Description", "Amount"]]
            + [[label, _money(getattr(payroll, key))] for key, label in EARNINGS]
            + [["Total Earnings", _money(payroll.total_earnings)]],
            [200, 150], bold_last=True,
        ),
        Spacer(1, 18),
        Paragraph("Deductions", styles["Heading2"]),
        _table(
            [["Description", "Amount"]]
            + [[label, _money(getattr(payroll, key))] for key, label in DEDUCTIONS]
            + [["Total Deductions", _money(payroll.total_deductions)]],
            [200, 150], bold_last=True,
        ),
        Spacer(1, 18),
        _table([["Net Salary", _money(payroll.net_salary)]], [200, 150], colors.green),
    ]
    doc.build(story)
    return buffer.getvalue()
