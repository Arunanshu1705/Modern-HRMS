from datetime import date, datetime, time, timedelta

import pytest

from app.models import Attendance, ChatSession, LeaveBalance, Payroll
from app.services import attendance as att

YEAR = date.today().year


def _workday(days_back=1):
    """The n-th most recent working day before today."""
    day = date.today()
    while days_back:
        day -= timedelta(days=1)
        if day.weekday() < 5:
            days_back -= 1
    return day


# ---- employees ----
def test_new_employee_gets_leave_balances(admin, data):
    emp = admin("POST", "/employees/", json={
        "first_name": "N", "last_name": "H", "email": "n@example.com", "employee_code": "E9",
        "join_date": "2024-01-01", "department_id": data["dept"],
    })
    balances = admin("GET", f"/leave/balance/{emp['id']}")
    assert {b["leave_type_name"]: b["remaining_days"] for b in balances} == {"Annual Leave": 10, "Sick Leave": 5}


def test_employee_validation(admin, data):
    base = {"first_name": "N", "last_name": "H", "email": "n@example.com", "employee_code": "E9", "join_date": "2024-01-01"}
    admin("POST", "/employees/", 400, json={**base, "email": "EMMA@example.com"})
    admin("POST", "/employees/", 400, json={**base, "employee_code": "E2"})
    admin("POST", "/employees/", 404, json={**base, "department_id": 9999})
    admin("PUT", f"/employees/{data['emp']}", 404, json={"department_id": 9999})
    admin("PUT", f"/employees/{data['emp']}", 422, json={"first_name": None})


def test_employee_edits_only_own_allowed_fields(emma):
    body = emma("PUT", "/employees/me", json={"phone": "123", "summary": "Hi", "designation": "CEO", "status": "inactive"})
    assert body["phone"] == "123" and body["summary"] == "Hi"
    assert body["designation"] == "Tester" and body["status"] == "active"


def test_search_by_full_name(admin):
    assert [e["first_name"] for e in admin("GET", "/employees/search/by-name?name=emma test")] == ["Emma"]


# ---- attendance ----
def test_check_in_out_flow(emma):
    emma("POST", "/attendance/check-out", 400)
    emma("POST", "/attendance/check-in")
    emma("POST", "/attendance/check-in", 400)  # used to be a 500
    emma("POST", "/attendance/check-out")
    emma("POST", "/attendance/check-out", 400)


def test_absence_leave_and_holiday_statuses(admin, emma, data):
    absent, leave, holiday = _workday(1), _workday(2), _workday(3)
    admin("POST", "/company/holidays", json={
        "name": "H", "date": holiday.replace(year=2020).isoformat(), "holiday_type": "Public Holiday", "is_recurring": True,
    })
    if leave.year == YEAR:
        req = emma("POST", "/leave/request", json={
            "leave_type_id": data["annual"], "start_date": leave.isoformat(), "end_date": leave.isoformat(), "reason": "x"})
        admin("PUT", f"/leave/{req['id']}/approve")
    days = {d["date"]: d["status"] for d in emma(
        "GET", f"/attendance/me/calendar?start_date={holiday}&end_date={date.today()}")}
    assert days[absent.isoformat()] == "absent"
    assert days[holiday.isoformat()] == "holiday"
    if leave.year == YEAR:
        assert days[leave.isoformat()] == "on_leave"


def test_late_counts_as_attended(admin, db, data):
    day = _workday(1)
    db.add(Attendance(employee_id=data["emp"], date=datetime.combine(day, time(10)), check_in=time(10),
                      check_out=time(18), working_hours=8, status="LATE"))
    db.commit()
    rows = admin("GET", f"/attendance/analytics?start_date={day}&end_date={day}")
    row = next(r for r in rows if r["employee_id"] == data["emp"])
    assert row["attendance_percentage"] == 100 and row["late_days"] == 1
    other = next(r for r in rows if r["employee_id"] == data["emp2"])
    assert other["absent_days"] == 1 and other["attendance_percentage"] == 0


def test_hr_corrects_attendance(admin, db, data):
    day = _workday(1)
    db.add(Attendance(employee_id=data["emp"], date=datetime.combine(day, time(8)), check_in=time(8), status="PRESENT"))
    db.commit()
    assert len(admin("GET", "/attendance/flags")) == 1
    url = f"/attendance/employee/{data['emp']}"
    admin("PUT", url, 422, json={"date": day.isoformat(), "check_in": "10:00", "check_out": "09:00"})
    body = admin("PUT", url, json={"date": day.isoformat(), "check_in": "08:30", "check_out": "17:00"})
    assert body["working_hours"] == 8.5 and body["status"] == "present"
    assert admin("GET", "/attendance/flags") == []
    body = admin("PUT", url, json={"date": day.isoformat(), "absent": True})
    assert body["status"] == "absent" and body["check_in"] is None
    admin("PUT", url, 400, json={"date": (date.today() + timedelta(days=1)).isoformat(), "absent": True})


def test_overview_adds_up(admin, emma):
    emma("POST", "/attendance/check-in")
    o = admin("GET", "/attendance/overview")
    assert o["total_employees"] == 3 and o["present_today"] == 1
    assert o["absent_today"] == (2 if date.today().weekday() < 5 else 0)


def test_calendar_range_is_limited(emma):
    emma("GET", "/attendance/me/calendar?start_date=2000-01-01&end_date=2026-01-01", 400)
    emma("GET", "/attendance/me/calendar?start_date=2026-02-01&end_date=2026-01-01", 400)


def test_recurring_29_february(db, admin):
    admin("POST", "/company/holidays", json={
        "name": "Leap", "date": "2024-02-29", "holiday_type": "Company Holiday", "is_recurring": True})
    assert att.holiday_dates(db, date(2025, 1, 1), date(2025, 12, 31)) == {}
    assert date(2028, 2, 29) in att.holiday_dates(db, date(2028, 1, 1), date(2028, 12, 31))


# ---- leave ----
def _ask(api, data, start, end, kind="annual", expect=200):
    return api("POST", "/leave/request", expect, json={
        "leave_type_id": data[kind], "start_date": f"{YEAR}-{start}", "end_date": f"{YEAR}-{end}", "reason": "Trip"})


def _remaining(api):
    return {b["leave_type_name"]: b["remaining_days"] for b in api("GET", "/leave/balance")}["Annual Leave"]


def test_employee_can_list_leave_types(emma):
    assert len(emma("GET", "/leave/types")) == 2


def test_leave_lifecycle_keeps_balance_right(admin, emma, data):
    req = _ask(emma, data, "03-02", "03-04")
    assert req["total_days"] == 3 and _remaining(emma) == 10
    admin("PUT", f"/leave/{req['id']}/approve")
    assert _remaining(emma) == 7
    admin("PUT", f"/leave/{req['id']}/approve", 400)
    admin("PUT", f"/leave/{req['id']}/reopen")
    assert _remaining(emma) == 10
    admin("PUT", f"/leave/{req['id']}/reject?rejection_reason=busy")
    assert _remaining(emma) == 10
    row = emma("GET", "/leave/history")[0]
    assert row["status"] == "rejected" and row["rejection_reason"] == "busy"


def test_pending_days_are_reserved(emma, data):
    _ask(emma, data, "03-02", "03-09")  # 8 of 10
    _ask(emma, data, "04-01", "04-03", expect=400)  # 3 > 2 left
    _ask(emma, data, "04-01", "04-02")


def test_leave_validation(emma, data):
    _ask(emma, data, "03-04", "03-02", expect=400)
    _ask(emma, data, "03-02", "03-03")
    _ask(emma, data, "03-03", "03-05", expect=400)  # overlap
    emma("POST", "/leave/request", 400, json={
        "leave_type_id": data["annual"], "start_date": f"{YEAR}-12-31", "end_date": f"{YEAR + 1}-01-01", "reason": "x"})
    emma("POST", "/leave/request", 404, json={
        "leave_type_id": 9999, "start_date": f"{YEAR}-05-01", "end_date": f"{YEAR}-05-01", "reason": "x"})


def test_approval_cannot_overdraw(admin, emma, data, db):
    req = _ask(emma, data, "03-02", "03-06")
    admin("PUT", f"/leave/types/{data['annual']}", json={"days_allowed": 2})
    admin("PUT", f"/leave/{req['id']}/approve", 400)
    balance = db.query(LeaveBalance).filter_by(employee_id=data["emp"], leave_type_id=data["annual"]).one()
    assert balance.total_days == 2 and balance.remaining_days == 2


def test_cancel_own_only(admin, emma, omar, data):
    req = _ask(emma, data, "03-02", "03-03")
    omar("PUT", f"/leave/{req['id']}/cancel", 404)
    emma("PUT", f"/leave/{req['id']}/cancel")
    emma("PUT", f"/leave/{req['id']}/cancel", 400)
    admin("PUT", f"/leave/{req['id']}/approve", 400)


# ---- payroll ----
def _last_month():
    first = date.today().replace(day=1)
    return first - timedelta(days=1)


def test_payroll_run_is_idempotent_and_computed(admin, emma, data):
    period = {"month": _last_month().month, "year": _last_month().year}
    preview = admin("GET", "/payroll/runs/preview", params=period)
    assert preview["headcount"] == 3 and preview["net"] == 3150
    assert admin("GET", "/payroll/runs") == []
    assert admin("POST", "/payroll/runs", json=period)["created"] == 3
    again = admin("POST", "/payroll/runs", json=period)
    assert again["created"] == 0 and again["already_processed"] == 3
    row = emma("GET", "/payroll/me")[0]
    assert (row["total_earnings"], row["total_deductions"], row["net_salary"]) == (1200, 150, 1050)
    future = date.today() + timedelta(days=62)
    admin("POST", "/payroll/runs", 400, json={"month": future.month, "year": future.year})


def test_payslip_access(admin, emma, omar, data, db):
    period = {"month": _last_month().month, "year": _last_month().year}
    admin("POST", "/payroll/runs", json=period)
    mine = emma("GET", "/payroll/me")[0]["id"]
    emma("GET", f"/payroll/{mine}/payslip.pdf", 400)  # not paid yet
    admin("PUT", "/payroll/runs/status", json={**period, "status": "processed"})
    pdf = emma("GET", f"/payroll/{mine}/payslip.pdf")
    assert pdf.content.startswith(b"%PDF")
    omar("GET", f"/payroll/{mine}/payslip.pdf", 403)
    assert db.query(Payroll).filter(Payroll.processed_date.is_(None)).count() == 0
    first = admin("POST", f"/payroll/payslips/{mine}")
    assert admin("POST", f"/payroll/payslips/{mine}")["id"] == first["id"]
    assert emma("GET", f"/payroll/payslips/{first['id']}/download").content.startswith(b"%PDF")
    omar("GET", f"/payroll/payslips/{first['id']}/download", 403)


def test_payroll_totals_are_not_taken_from_the_client(admin, data):
    body = admin("POST", "/payroll/", json={
        "employee_id": data["emp"], "month": 1, "year": 2025, "basic_salary": 100, "tax_deduction": 10,
        "net_salary": 999999, "total_earnings": 999999})
    assert body["net_salary"] == 90
    admin("POST", "/payroll/", 400, json={
        "employee_id": data["emp"], "month": 2, "year": 2025, "basic_salary": 100, "tax_deduction": 500})


def test_salary_history_uses_effective_date(admin, emma, data):
    admin("POST", "/payroll/salary-details", json={
        "employee_id": data["emp"], "basic_salary": 5000, "effective_date": date.today().replace(day=1).isoformat()})
    period = {"month": _last_month().month, "year": _last_month().year}
    admin("POST", "/payroll/runs", json=period)
    assert emma("GET", "/payroll/me")[0]["basic_salary"] == 1000
    assert emma("GET", "/payroll/salary-details/me")["basic_salary"] == 5000


# ---- company ----
def test_holiday_date_can_be_edited(admin):
    h = admin("POST", "/company/holidays", json={"name": "A", "date": "2026-01-02", "holiday_type": "Public Holiday"})
    body = admin("PUT", f"/company/holidays/{h['id']}", json={"date": "2026-01-05"})
    assert body["date"] == "2026-01-05"
    admin("DELETE", f"/company/holidays/{h['id']}")
    admin("POST", "/company/holidays", json={"name": "B", "date": "2026-01-05", "holiday_type": "Public Holiday"})


def test_upcoming_includes_recurring(emma, admin):
    tomorrow = date.today() + timedelta(days=1)
    admin("POST", "/company/holidays", json={
        "name": "R", "date": tomorrow.replace(year=2020).isoformat(), "holiday_type": "Public Holiday", "is_recurring": True})
    assert emma("GET", "/company/holidays/upcoming")[0]["date"] == tomorrow.isoformat()


def test_announcement_visibility(admin, emma):
    a = admin("POST", "/company/announcements", json={"title": "T", "content": "C", "category": "hr"})
    assert emma("GET", "/company/announcements")[0]["category"] == "hr"
    emma("POST", "/company/announcements", 403, json={"title": "T", "content": "C"})
    admin("DELETE", f"/company/announcements/{a['id']}")
    assert emma("GET", "/company/announcements?active_only=false") == []
    emma("GET", f"/company/announcements/{a['id']}", 404)
    admin("POST", "/company/announcements", json={"title": "Old", "content": "C", "expiry_date": "2020-01-01T00:00:00+05:30"})
    assert emma("GET", "/company/announcements") == []


# ---- skills ----
def test_skill_crud_by_name(emma, admin):
    s = emma("POST", "/skills/employee-skills/by-name", json={"name": " Python "})
    emma("POST", "/skills/employee-skills/by-name", 400, json={"name": "python"})
    assert len(admin("GET", "/skills/skills")) == 1
    emma("PUT", f"/skills/employee-skills/{s['skill_id']}", json={"proficiency_level": 5})
    assert emma("GET", "/skills/employee-skills/me")[0]["proficiency_level"] == 5
    emma("DELETE", f"/skills/employee-skills/{s['skill_id']}")
    t = emma("POST", "/skills/employee-tools/by-name", json={"name": "Git"})
    emma("DELETE", f"/skills/employee-tools/{t['tool_id']}")


def test_experience_and_certificates_are_private(emma, omar):
    e = emma("POST", "/skills/work-experience", json={
        "company_name": "A", "designation": "B", "start_date": "2015-01-01", "end_date": "2018-01-01"})
    c = emma("POST", "/skills/certifications", json={"name": "X", "issuing_organization": "Y"})
    omar("DELETE", f"/skills/work-experience/{e['id']}", 404)
    omar("DELETE", f"/skills/certifications/{c['id']}", 404)
    emma("POST", "/skills/work-experience", 422, json={
        "company_name": "A", "designation": "B", "start_date": "2018-01-01", "end_date": "2015-01-01"})
    emma("DELETE", f"/skills/work-experience/{e['id']}")
    emma("DELETE", f"/skills/certifications/{c['id']}")


def test_matching_counts_experience_and_ranks(admin, emma, omar, data):
    emma("POST", "/skills/work-experience", json={
        "company_name": "A", "designation": "B", "start_date": "2015-01-01", "end_date": "2018-01-01"})
    skill = emma("POST", "/skills/employee-skills/by-name", json={"name": "Python", "proficiency_level": 4})
    omar("POST", "/skills/employee-skills/by-name", json={"name": "Python", "proficiency_level": 1})
    project = admin("POST", "/skills/projects", json={"name": "P"})
    admin("POST", f"/skills/employees/match?project_id={project['id']}", 404)
    admin("POST", "/skills/project-requirements", json={
        "project_id": project["id"], "required_skill_id": skill["skill_id"], "proficiency_level": 3, "is_mandatory": True})
    result = admin("POST", f"/skills/employees/match?project_id={project['id']}")
    assert [(m["employee_name"], m["match_score"]) for m in result] == [
        ("Emma Test", 100), ("Omar Test", 50), ("Boss Test", 0)]
    tenure = (date.today() - date(2020, 1, 1)).days / 365.25
    assert result[0]["total_experience"] == pytest.approx(3 + tenure, abs=0.05)
    assert result[2]["meets_mandatory"] is False


def test_projects_and_team(admin, emma, data):
    p = admin("POST", "/skills/projects", json={"name": "P", "end_date": "2030-01-01"})
    admin("POST", "/skills/projects", 400, json={"name": "p"})
    body = admin("PUT", f"/skills/projects/{p['id']}/members/{data['emp']}")
    admin("PUT", f"/skills/projects/{p['id']}/members/{data['emp']}")
    assert [m["employee_name"] for m in body["team"]] == ["Emma Test"]
    assert emma("GET", "/skills/employee-projects/me")[0]["project_name"] == "P"
    assert admin("PUT", f"/skills/projects/{p['id']}", json={"progress": 50, "status": "Active"})["progress"] == 50
    assert admin("DELETE", f"/skills/projects/{p['id']}/members/{data['emp']}")["team"] == []
    admin("PUT", f"/skills/projects/{p['id']}/members/9999", 404)


def test_hr_edits_skill_lists(admin, emma, data):
    emma("POST", "/skills/employee-skills/by-name", json={"name": "Python", "proficiency_level": 5})
    admin("PUT", f"/skills/employees/{data['emp']}/profile", json={"skills": ["python", "SQL"], "tools": ["Git"]})
    rows = {s["skill_name"]: s["proficiency_level"] for s in emma("GET", "/skills/employee-skills/me")}
    assert rows == {"Python": 5, "SQL": 3}


# ---- reports ----
def test_reports_filter_by_department(admin, data):
    day = _workday(1)
    base = f"/reports/attendance?start_date={day}&end_date={day}"
    assert len(admin("GET", base)["employee_breakdown"]) == 3
    assert len(admin("GET", f"{base}&department_id={data['other_dept']}")["employee_breakdown"]) == 1


def test_leave_report_includes_overlapping_requests(admin, emma, data):
    _ask(emma, data, "03-30", "04-02")
    report = admin("GET", f"/reports/leave?start_date={YEAR}-04-01&end_date={YEAR}-04-30")
    assert report["summary"]["total_requests"] == 1


def test_overview_and_saved_reports(admin, emma, data):
    o = admin("GET", "/reports/overview")
    assert o["today"]["total_employees"] == 3 and o["headcount"][-1]["count"] == 3
    assert len(o["monthly_attendance"]) == 6
    for kind in ("Workforce", "Attendance", "Payroll", "Leave", "Projects"):
        r = admin("POST", "/reports/saved", 201, json={
            "name": kind, "kind": kind, "month": date.today().month, "year": YEAR})
        table = admin("GET", f"/reports/saved/{r['id']}/table")
        assert all(len(row) == len(table["headers"]) for row in table["rows"])
    admin("DELETE", f"/reports/saved/{r['id']}")
    assert len(admin("GET", "/reports/saved")) == 4
    admin("POST", "/reports/saved", 422, json={"name": "x", "kind": "Payouts", "month": 1, "year": YEAR})


def test_removed_employee_leaves_the_numbers(admin, data):
    admin("DELETE", f"/employees/{data['emp2']}")
    assert admin("GET", "/reports/overview")["today"]["total_employees"] == 2
    assert len(admin("GET", "/employees/")) == 2


# ---- chatbot ----
def _chat(api, message, **extra):
    return api("POST", "/chatbot/chat", json={"message": message, **extra})


@pytest.mark.parametrize("message,intent,contains", [
    ("What is my leave balance?", "view_leave_balance", "Annual Leave: 10 of 10"),
    ("my salary", "view_salary", "1,050.00"),
    ("Where is my payslip?", "view_payslip", "No payroll records"),
    ("my attendance", "view_attendance", "No attendance records"),
    ("upcoming holidays", "view_holidays", "No upcoming holidays"),
    ("open attendance", "navigate_attendance", "Attendance"),
    ("my leave history", "view_leave_history", "no leave requests"),
    ("write me a poem", "unknown", "only assist"),
    ("help", "help", "I can help"),
])
def test_chat_replies(emma, message, intent, contains):
    body = _chat(emma, message)
    assert body["intent"] == intent and contains in body["response"]


def test_chat_applies_leave_only_after_confirmation(emma, data):
    body = _chat(emma, f"apply for sick leave from {YEAR}-03-02 to {YEAR}-03-03 because of fever")
    assert body["action_required"] and body["action_type"] == "apply_leave"
    assert body["action_data"]["reason"] == "fever"
    assert emma("GET", "/leave/history") == []
    proposal = {k: v for k, v in body["action_data"].items() if k != "leave_type_name"}
    emma("POST", "/leave/request", json=proposal)
    assert len(emma("GET", "/leave/history")) == 1
    assert _chat(emma, "I want to apply for leave")["action_type"] == "navigate"


def test_chat_admin_search_and_permissions(admin, emma):
    assert "Emma Test" in _chat(admin, "find employee emma")["response"]
    assert "Emma Test" in _chat(admin, "search for Emma Test")["response"]
    assert "permission" in _chat(emma, "open employee directory")["response"]
    assert "Omar" not in _chat(emma, "find employee omar")["response"]
    assert "0 of 3" in _chat(admin, "attendance overview")["response"]


def test_chat_sessions_are_private(emma, omar, admin):
    session = _chat(emma, "help")["session_id"]
    _chat(emma, "help", session_id=session)
    assert len(emma("GET", f"/chatbot/history/{session}")["messages"]) == 4
    omar("POST", "/chatbot/chat", 404, json={"message": "hi", "session_id": session})
    omar("GET", f"/chatbot/history/{session}", 404)
    admin("GET", f"/chatbot/history/{session}", 404)


def test_chat_works_for_user_without_employee_profile(admin, client, db, login):
    admin("POST", "/auth/users", 201, json={"user_id": "auditor", "password": "Passw0rd1", "role": "admin"})
    auditor = login("auditor")
    assert "not linked" in _chat(auditor, "my leave balance")["response"]
    assert db.query(ChatSession).count() == 1
