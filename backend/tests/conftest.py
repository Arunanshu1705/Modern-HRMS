"""Tests run against a throwaway SQLite file, or TEST_DATABASE_URL (its tables are dropped!)."""
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

_tmp = tempfile.mkdtemp()
os.environ.update(
    DATABASE_URL=os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{Path(_tmp, 'test.db').as_posix()}",
    SECRET_KEY="test-secret-key-that-is-long-enough-0123456789",
    DEBUG="False",
    OPENAI_API_KEY="",
    CHROMA_DIR=str(Path(_tmp, "chroma")),
    PAYSLIP_DIR=str(Path(_tmp, "payslips")),
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.security import get_password_hash  # noqa: E402
from app.database.database import SessionLocal, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    Base, Department, Employee, LeaveType, SalaryDetail, User, UserRole,
)
from app.routers import auth as auth_router  # noqa: E402

PASSWORD = "Passw0rd1"
PASSWORD_HASH = get_password_hash(PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def schema():
    if os.environ.get("TEST_DATABASE_URL"):
        with engine.begin() as conn:
            conn.exec_driver_sql("DROP SCHEMA public CASCADE")
            conn.exec_driver_sql("CREATE SCHEMA public")
    init_db()


@pytest.fixture()
def db():
    session = SessionLocal()
    yield session
    session.close()


def _person(db, login, role, first, code, dept, joined=date(2020, 1, 1)):
    user = User(user_id=login, password_hash=PASSWORD_HASH, role=role)
    db.add(user)
    db.flush()
    employee = Employee(
        user_id=user.id, first_name=first, last_name="Test", email=f"{login}@example.com",
        employee_code=code, designation="Tester", department_id=dept.id, join_date=joined,
    )
    db.add(employee)
    db.flush()
    db.add(SalaryDetail(
        employee_id=employee.id, basic_salary=1000, hra=200, pf_deduction=100, tax_deduction=50,
        effective_date=joined,
    ))
    return employee


@pytest.fixture(autouse=True)
def data(schema):
    """Fresh rows for every test."""
    auth_router._failures.clear()
    session = SessionLocal()
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    dept = Department(name="Engineering", code="ENG")
    other = Department(name="Finance", code="FIN")
    annual = LeaveType(name="Annual Leave", code="AL", days_allowed=10)
    sick = LeaveType(name="Sick Leave", code="SL", days_allowed=5)
    session.add_all([dept, other, annual, sick])
    session.flush()
    admin = _person(session, "boss", UserRole.ADMIN, "Boss", "E1", dept)
    emp = _person(session, "emma", UserRole.EMPLOYEE, "Emma", "E2", dept)
    emp2 = _person(session, "omar", UserRole.EMPLOYEE, "Omar", "E3", other)
    session.commit()
    ids = {
        "admin": admin.id, "emp": emp.id, "emp2": emp2.id, "dept": dept.id, "other_dept": other.id,
        "annual": annual.id, "sick": sick.id, "emp_user": emp.user_id, "admin_user": admin.user_id,
    }
    session.close()
    return ids


class Api:
    """Client bound to one login; `status` is asserted on every call."""

    def __init__(self, client, token=None):
        self.client, self.headers = client, {"Authorization": f"Bearer {token}"} if token else {}

    def __call__(self, method, path, expect=200, **kwargs):
        response = self.client.request(method, "/api" + path, headers=self.headers, **kwargs)
        assert response.status_code == expect, f"{method} {path}: {response.status_code} {response.text}"
        return response.json() if "json" in response.headers.get("content-type", "") else response


@pytest.fixture()
def client():
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture()
def anon(client):
    return Api(client)


def _login(client, login):
    response = client.post("/api/auth/login", json={"user_id": login, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return Api(client, response.json()["access_token"])


@pytest.fixture()
def login(client):
    return lambda name: _login(client, name)


@pytest.fixture()
def admin(client, data):
    return _login(client, "boss")


@pytest.fixture()
def emma(client, data):
    return _login(client, "emma")


@pytest.fixture()
def omar(client, data):
    return _login(client, "omar")
