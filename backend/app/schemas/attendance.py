from pydantic import BaseModel, ConfigDict, Field, model_validator
import datetime as dt
from typing import Optional
from datetime import datetime, time
from app.models.attendance import AttendanceStatus


class AttendanceBase(BaseModel):
    """Base attendance schema."""
    date: datetime
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    notes: Optional[str] = None


class AttendanceResponse(AttendanceBase):
    """Schema for attendance response."""
    id: int
    employee_id: int
    working_hours: float
    status: AttendanceStatus
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class CheckInResponse(BaseModel):
    """Schema for check-in response."""
    message: str
    attendance: AttendanceResponse


class CheckOutResponse(BaseModel):
    """Schema for check-out response."""
    message: str
    attendance: AttendanceResponse
    working_hours: float


class AttendanceOverview(BaseModel):
    """Schema for attendance overview statistics."""
    total_employees: int
    present_today: int
    absent_today: int
    late_today: int
    on_leave_today: int
    average_working_hours: float


class AttendanceAnalytics(BaseModel):
    """Schema for attendance analytics."""
    employee_id: int
    employee_name: str
    total_days: int
    present_days: int
    absent_days: int
    late_days: int
    on_leave_days: int
    average_working_hours: float
    attendance_percentage: float


class DayStatus(BaseModel):
    """One calendar day for one employee."""
    date: dt.date
    status: Optional[str] = None  # present, late, half_day, absent, on_leave, holiday or None
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    working_hours: float = 0.0


class EmployeeDay(DayStatus):
    """One day of one employee, for the HR attendance table."""
    employee_id: int
    employee_name: str
    employee_code: str
    department_name: Optional[str] = None


class AttendanceDayUpdate(BaseModel):
    """HR correction of one employee's day."""
    date: dt.date
    absent: bool = False
    check_in: Optional[time] = None
    check_out: Optional[time] = None
    notes: Optional[str] = Field(None, max_length=500)

    @model_validator(mode="after")
    def _check_times(self):
        if not self.absent and self.check_in is None:
            raise ValueError("Check-in time is required unless the employee was absent")
        if self.check_in and self.check_out and self.check_out <= self.check_in:
            raise ValueError("Check-out must be after check-in")
        return self
