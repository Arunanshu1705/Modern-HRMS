from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field
from typing import Annotated, Optional
from datetime import datetime
from app.models.user import UserRole


USER_ID_PATTERN = r"^[A-Za-z0-9._-]+$"


def _check_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Password is too long (72 bytes maximum)")
    if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Password must contain at least one letter and one number")
    return value


Password = Annotated[str, Field(min_length=8), AfterValidator(_check_password)]


class LoginRequest(BaseModel):
    """Schema for login request."""
    user_id: str = Field(..., max_length=50, description="User ID for login")
    password: str = Field(..., max_length=128, description="User password")


class LoginResponse(BaseModel):
    """Schema for login response."""
    access_token: str
    token_type: str = "bearer"
    user_id: str
    role: UserRole
    employee_id: Optional[int] = None
    full_name: Optional[str] = None


class TokenData(BaseModel):
    """Schema for token data."""
    user_id: Optional[str] = None
    role: Optional[str] = None


class UserBase(BaseModel):
    """Base user schema."""
    user_id: str
    role: UserRole


class UserCreate(UserBase):
    """Schema for an admin creating a login."""
    user_id: str = Field(..., min_length=3, max_length=50, pattern=USER_ID_PATTERN)
    password: Password
    employee_id: Optional[int] = None


class RegisterRequest(BaseModel):
    """Self-registration: must match an employee record HR has already created."""
    employee_code: str = Field(..., min_length=1, max_length=50)
    email: EmailStr
    user_id: str = Field(..., min_length=3, max_length=50, pattern=USER_ID_PATTERN)
    password: Password


class UserActiveUpdate(BaseModel):
    """Approve or block a login."""
    is_active: bool


class PasswordChange(BaseModel):
    current_password: str = Field(..., max_length=128)
    new_password: Password


class PasswordReset(BaseModel):
    new_password: Password


class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
