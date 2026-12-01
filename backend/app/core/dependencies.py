from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.database import get_db
from app.models import Employee, User

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
) -> dict:
    """Authenticated user. Role and active flag are read from the database on every request,
    so deactivating or demoting someone takes effect before their token expires."""
    payload = decode_access_token(credentials.credentials) if credentials else None
    user = None
    if payload and payload.get("sub"):
        user = db.query(User).filter(User.user_id == payload["sub"]).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"id": user.id, "user_id": user.user_id, "role": user.role.value}


def get_current_admin(current_user: dict = Depends(get_current_user)) -> dict:
    """Authenticated user, required to be an admin."""
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to perform this action",
        )
    return current_user


def get_current_employee(
    current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)
) -> Employee:
    """Employee record that belongs to the authenticated user."""
    employee = db.query(Employee).filter(Employee.user_id == current_user["id"]).first()
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Employee profile not found"
        )
    return employee


def get_or_404(db: Session, model, ident: int, label: str):
    """Fetch by primary key or raise a 404."""
    obj = db.get(model, ident)
    if obj is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found")
    return obj


def apply_changes(obj, changes: dict) -> None:
    """Copy the given fields onto a model instance."""
    for field, value in changes.items():
        setattr(obj, field, value)
