import subprocess
import sys
from pathlib import Path

import pytest

from app.main import app
from app.models import Employee, User, UserRole

from tests.conftest import PASSWORD

NEW_HIRE = {
    "first_name": "Nina", "last_name": "New", "email": "nina@example.com",
    "employee_code": "E9", "join_date": "2024-01-01",
}
REGISTER = {
    "employee_code": "E9", "email": "NINA@example.com", "user_id": "nina", "password": "Welcome123",
}


def test_login_returns_role_from_database(anon):
    body = anon("POST", "/auth/login", json={"user_id": "emma", "password": PASSWORD})
    assert body["role"] == "employee" and body["full_name"] == "Emma Test"


@pytest.mark.parametrize("creds", [("emma", "nope"), ("ghost", PASSWORD), ("emma", "x" * 100)])
def test_bad_login(anon, creds):
    anon("POST", "/auth/login", 401, json={"user_id": creds[0], "password": creds[1]})


def test_login_is_throttled(anon):
    for _ in range(10):
        anon("POST", "/auth/login", 401, json={"user_id": "emma", "password": "bad"})
    anon("POST", "/auth/login", 429, json={"user_id": "emma", "password": PASSWORD})


def test_every_api_route_needs_a_token(client):
    """New endpoints are covered automatically."""
    public = {"/api/auth/login", "/api/auth/register"}
    checked = 0
    for path, operations in app.openapi()["paths"].items():
        if not path.startswith("/api/") or path in public:
            continue
        url = path
        for part in ("employee_id", "request_id", "project_id", "payroll_id"):
            url = url.replace("{%s}" % part, "1")
        while "{" in url:
            url = url[: url.index("{")] + "1" + url[url.index("}") + 1:]
        for method in operations:
            response = client.request(method.upper(), url)
            assert response.status_code == 401, (method, path, response.status_code)
            checked += 1
    assert checked > 80


def test_employee_cannot_use_admin_endpoints(emma, data):
    for method, path in [
        ("GET", "/employees/"), ("GET", f"/employees/{data['emp2']}"), ("GET", "/reports/overview"),
        ("GET", "/reports/employees"), ("GET", "/leave/requests"), ("GET", "/leave/pending"),
        ("GET", f"/payroll/{data['emp2']}"), ("GET", "/payroll/runs"), ("GET", "/skills/profiles"),
        ("GET", f"/payroll/salary-details/{data['emp2']}"), ("GET", "/attendance/day"),
        ("GET", "/reports/saved"), ("DELETE", f"/employees/{data['emp2']}"),
        ("PUT", "/leave/1/approve"), ("POST", "/organization/departments"), ("POST", "/auth/users"),
    ]:
        emma(method, path, 403)


def test_register_cannot_create_admin_or_active_account(admin, anon, client, db):
    admin("POST", "/employees/", json=NEW_HIRE)
    anon("POST", "/auth/register", 201, json={**REGISTER, "role": "admin"})
    user = db.query(User).filter_by(user_id="nina").one()
    assert user.role == UserRole.EMPLOYEE and user.is_active is False
    anon("POST", "/auth/login", 403, json={"user_id": "nina", "password": "Welcome123"})
    admin("PUT", f"/auth/users/{user.id}/active", json={"is_active": True})
    anon("POST", "/auth/login", json={"user_id": "nina", "password": "Welcome123"})


@pytest.mark.parametrize("change", [
    {"employee_code": "NOPE"}, {"email": "other@example.com"},
    {"employee_code": "E2", "email": "emma@example.com"},  # already has a login
    {"user_id": "EMMA"},  # taken, ignoring case
])
def test_register_refuses_mismatches(admin, anon, change):
    admin("POST", "/employees/", json=NEW_HIRE)
    anon("POST", "/auth/register", 400, json={**REGISTER, **change})


@pytest.mark.parametrize("password", ["short1", "allletters", "12345678", "a1" + "x" * 80])
def test_register_weak_password(anon, password):
    anon("POST", "/auth/register", 422, json={**REGISTER, "password": password})


def test_deactivated_user_is_locked_out_immediately(admin, emma, anon, data):
    emma("GET", "/employees/me")
    admin("DELETE", f"/employees/{data['emp']}")
    emma("GET", "/employees/me", 401)
    anon("POST", "/auth/login", 403, json={"user_id": "emma", "password": PASSWORD})


def test_role_change_applies_to_existing_tokens(admin, db):
    db.query(User).filter_by(user_id="boss").one().role = UserRole.EMPLOYEE
    db.commit()
    admin("GET", "/employees/", 403)


def test_status_inactive_blocks_login_and_back(admin, anon, data):
    admin("PUT", f"/employees/{data['emp']}", json={"status": "inactive"})
    anon("POST", "/auth/login", 403, json={"user_id": "emma", "password": PASSWORD})
    admin("PUT", f"/employees/{data['emp']}", json={"status": "active"})
    anon("POST", "/auth/login", json={"user_id": "emma", "password": PASSWORD})


def test_admin_cannot_lock_themselves_out(admin, data):
    admin("DELETE", f"/employees/{data['admin']}", 400)
    admin("PUT", f"/employees/{data['admin']}", 400, json={"status": "inactive"})
    admin("PUT", f"/auth/users/{data['admin_user']}/active", 400, json={"is_active": False})


def test_change_and_reset_password(emma, admin, anon, data):
    emma("PUT", "/auth/password", 400, json={"current_password": "x", "new_password": "Another123"})
    emma("PUT", "/auth/password", json={"current_password": PASSWORD, "new_password": "Another123"})
    anon("POST", "/auth/login", json={"user_id": "emma", "password": "Another123"})
    admin("PUT", f"/auth/users/{data['emp_user']}/password", json={"new_password": "Reset1234"})
    anon("POST", "/auth/login", json={"user_id": "emma", "password": "Reset1234"})


def test_create_login_for_employee(admin, db, data):
    emp = admin("POST", "/employees/", json=NEW_HIRE)
    body = {"user_id": "nina", "password": "Welcome123", "role": "employee", "employee_id": emp["id"]}
    admin("POST", "/auth/users", 201, json=body)
    assert db.get(Employee, emp["id"]).user.user_id == "nina"
    admin("POST", "/auth/users", 400, json={**body, "user_id": "nina2"})


def test_server_refuses_default_secret_key():
    code = "import os; os.environ.update(SECRET_KEY='', DEBUG='False'); import app.core.config"
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True,
    )
    assert result.returncode != 0 and "SECRET_KEY" in result.stderr
