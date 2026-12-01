import threading
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_admin, get_current_user, get_or_404
from app.core.security import (
    DUMMY_HASH, create_access_token, get_password_hash, verify_password,
)
from app.database.database import get_db
from app.models import Employee, User, UserRole
from app.schemas.auth import (
    LoginRequest, LoginResponse, PasswordChange, PasswordReset, RegisterRequest,
    UserActiveUpdate, UserCreate, UserResponse,
)

router = APIRouter()

# Brute-force guard. In memory, so it is per server process.
MAX_FAILURES = 10
FAILURE_WINDOW_SECONDS = 300
_failures: dict[str, deque] = defaultdict(deque)
_failures_lock = threading.Lock()


def _check_throttle(key: str) -> None:
    with _failures_lock:
        attempts = _failures.get(key)
        if not attempts:
            return
        while attempts and attempts[0] < time.monotonic() - FAILURE_WINDOW_SECONDS:
            attempts.popleft()
        if not attempts:
            del _failures[key]
        elif len(attempts) >= MAX_FAILURES:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed attempts. Try again in a few minutes.",
            )


def _record_failure(key: str) -> None:
    with _failures_lock:
        if len(_failures) > 10_000:  # bounded memory if someone sprays random IDs
            _failures.clear()
        _failures[key].append(time.monotonic())


@router.post("/login", response_model=LoginResponse)
def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user and return JWT token."""
    key = f"login:{login_data.user_id.lower()}"
    _check_throttle(key)
    user = db.query(User).filter(User.user_id == login_data.user_id).first()
    valid = verify_password(login_data.password, user.password_hash if user else DUMMY_HASH)
    if not user or not valid:
        _record_failure(key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is not active. New registrations must be approved by HR.",
        )
    with _failures_lock:
        _failures.pop(key, None)

    employee = db.query(Employee).filter(Employee.user_id == user.id).first()
    return LoginResponse(
        access_token=create_access_token({"sub": user.user_id}),
        user_id=user.user_id,
        role=user.role,
        employee_id=employee.id if employee else None,
        full_name=f"{employee.first_name} {employee.last_name}" if employee else user.user_id,
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    """Self-registration for employees HR has already added.

    Always creates an inactive employee-role login: HR must approve it before it can be used.
    """
    key = f"register:{data.employee_code.lower()}"
    _check_throttle(key)
    employee = (
        db.query(Employee)
        .filter(
            Employee.employee_code == data.employee_code.strip(),
            func.lower(Employee.email) == data.email.lower(),
            Employee.is_active.is_(True),
            Employee.user_id.is_(None),
        )
        .first()
    )
    if employee is None:
        _record_failure(key)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="These details do not match an employee record that is available for registration. "
                   "Contact HR.",
        )
    _ensure_user_id_free(db, data.user_id)
    user = User(
        user_id=data.user_id, password_hash=get_password_hash(data.password),
        role=UserRole.EMPLOYEE, is_active=False,
    )
    db.add(user)
    db.flush()
    employee.user_id = user.id
    db.commit()
    return {"message": "Registration received. You can sign in once HR approves your account."}


def _ensure_user_id_free(db: Session, user_id: str) -> None:
    if db.query(User).filter(func.lower(User.user_id) == user_id.lower()).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="User ID already exists"
        )


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create a login, optionally for an existing employee (admin only)."""
    _ensure_user_id_free(db, user_data.user_id)
    employee = None
    if user_data.employee_id is not None:
        employee = get_or_404(db, Employee, user_data.employee_id, "Employee")
        if employee.user_id is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Employee already has a login"
            )
    user = User(
        user_id=user_data.user_id,
        password_hash=get_password_hash(user_data.password),
        role=user_data.role,
    )
    db.add(user)
    db.flush()
    if employee is not None:
        employee.user_id = user.id
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_pk}/active", response_model=UserResponse)
def set_user_active(
    user_pk: int,
    data: UserActiveUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Approve or block a login (admin only)."""
    user = get_or_404(db, User, user_pk, "User")
    if user.id == current_user["id"] and not data.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot block your own account"
        )
    user.is_active = data.is_active
    db.commit()
    db.refresh(user)
    return user


@router.put("/users/{user_pk}/password")
def reset_password(
    user_pk: int,
    data: PasswordReset,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Set a new password for someone (admin only)."""
    user = get_or_404(db, User, user_pk, "User")
    user.password_hash = get_password_hash(data.new_password)
    db.commit()
    return {"message": "Password reset"}


@router.put("/password")
def change_password(
    data: PasswordChange,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Change your own password."""
    key = f"password:{current_user['id']}"
    _check_throttle(key)
    user = db.get(User, current_user["id"])
    if not verify_password(data.current_password, user.password_hash):
        _record_failure(key)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect"
        )
    user.password_hash = get_password_hash(data.new_password)
    db.commit()
    return {"message": "Password changed"}


@router.get("/me", response_model=UserResponse)
def get_current_user_info(
    current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)
):
    """Get current user information."""
    return db.get(User, current_user["id"])


@router.post("/verify")
def verify_token(current_user: dict = Depends(get_current_user)):
    """Verify if token is valid."""
    return {"valid": True, "user_id": current_user["user_id"], "role": current_user["role"]}
