from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from typing import Optional
from datetime import datetime, date
from app.models.employee import EmployeeStatus


class EmployeeBase(BaseModel):
    """Base employee schema."""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    date_of_birth: Optional[date] = None
    designation: Optional[str] = Field(None, max_length=100)
    department_id: Optional[int] = None
    role_id: Optional[int] = None
    status: EmployeeStatus = EmployeeStatus.ACTIVE
    join_date: date
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = "USA"


class EmployeeCreate(EmployeeBase):
    """Schema for creating a new employee."""
    employee_code: str = Field(..., min_length=1, max_length=50)
    user_id: Optional[int] = None
    prior_experience_years: float = Field(default=0.0, ge=0, le=60)


class EmployeeSelfUpdate(BaseModel):
    """Fields employees may change on their own profile."""
    phone: Optional[str] = Field(None, max_length=20)
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: Optional[str] = Field(None, max_length=100)
    summary: Optional[str] = Field(None, max_length=4000)


class EmployeeUpdate(BaseModel):
    """Schema for updating an employee."""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    prior_experience_years: Optional[float] = Field(None, ge=0, le=60)
    join_date: Optional[date] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    date_of_birth: Optional[date] = None
    designation: Optional[str] = Field(None, max_length=100)
    department_id: Optional[int] = None
    role_id: Optional[int] = None
    status: Optional[EmployeeStatus] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None

    @model_validator(mode="after")
    def _no_null_required(self):
        for name in ("first_name", "last_name", "email", "status", "join_date"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self


class EmployeeResponse(EmployeeBase):
    """Schema for employee response."""
    id: int
    employee_code: str
    user_id: Optional[int] = None
    is_active: bool
    summary: Optional[str] = None
    prior_experience_years: Optional[float] = 0.0
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EmployeeProfile(EmployeeResponse):
    """Schema for employee profile with additional details."""
    department_name: Optional[str] = None
    role_name: Optional[str] = None
    login_user_id: Optional[int] = None
    login_id: Optional[str] = None
    login_active: Optional[bool] = None
    
    model_config = ConfigDict(from_attributes=True)
