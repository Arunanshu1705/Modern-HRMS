"""
Data access for the HR / Admin portal. Every function is one or two backend calls; the pages never
talk to the API directly.
"""
from __future__ import annotations

import calendar
from datetime import date, datetime, timezone

from services.api_client import fetch, fetch_bytes, send

STATUS_LABEL = {"active": "Active", "on_leave": "On Leave", "inactive": "Inactive"}
STATUS_VALUE = {v: k for k, v in STATUS_LABEL.items()}
PAY_LABEL = {"pending": "Processing", "processed": "Paid", "failed": "Failed"}


# ---- formatting ----
def to_date(text) -> date | None:
    return date.fromisoformat(text[:10]) if text else None


def local_day(text: str) -> date:
    """Local calendar day of a UTC timestamp from the API."""
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc).astimezone().date()


def hhmm(text) -> str | None:
    return text[:5] if text else None


def clock12(t) -> str:
    return datetime.strptime(t, "%H:%M").strftime("%I:%M %p") if t else "—"


def fmt_range(r: dict) -> str:
    a, b = r["start"], r["end"]
    if a == b:
        return f"{a:%b} {a.day}, {a.year}"
    if a.year != b.year:
        return f"{a:%b} {a.day}, {a.year} – {b:%b} {b.day}, {b.year}"
    return f"{a:%b} {a.day} – {b:%b} {b.day}, {b.year}"


def fmt_days(n: int) -> str:
    return f"{n} day{'s' if n != 1 else ''}"


def fmt_hours(hours: float) -> str:
    mins = round((hours or 0) * 60)
    return f"{mins // 60}h {mins % 60:02d}m"


def money(v) -> str:
    return f"${v or 0:,.2f}"


def month_label(year: int, month: int) -> str:
    return f"{calendar.month_name[month]} {year}"


def last_months(n: int) -> list[tuple[int, int]]:
    """[(year, month)], newest first, starting with the current month."""
    base = date.today().year * 12 + date.today().month - 1
    return [((base - k) // 12, (base - k) % 12 + 1) for k in range(n)]


# ---- employees ----
def departments() -> list:
    return fetch("/organization/departments", limit=500)


def add_department(name: str, code: str) -> None:
    send("POST", "/organization/departments", {"name": name.strip(), "code": code.strip().upper()})


def employees() -> list:
    profiles = {p["employee_id"]: p for p in fetch("/skills/profiles")}
    out = []
    for e in fetch("/employees/", limit=1000):
        p = profiles.get(e["id"], {})
        out.append({
            "id": e["id"], "code": e["employee_code"], "first": e["first_name"], "last": e["last_name"],
            "name": f"{e['first_name']} {e['last_name']}", "role": e["designation"] or "—",
            "designation": e["designation"] or "", "dept": e["department_name"] or "Unassigned",
            "dept_id": e["department_id"], "status": STATUS_LABEL[e["status"]], "email": e["email"],
            "phone": e["phone"] or "", "join_date": to_date(e["join_date"]),
            "prior": e["prior_experience_years"] or 0.0, "exp": p.get("total_experience", 0.0),
            "skills": p.get("skills", []), "tools": p.get("tools", []),
            "login_user_id": e["login_user_id"], "login_id": e["login_id"], "login_active": e["login_active"],
        })
    return out


def get_employee(eid: int):
    return next((e for e in employees() if e["id"] == eid), None)


def next_code() -> str:
    """Suggested code for a new employee: one after the highest EMP number in use."""
    numbers = [int(e["code"][3:]) for e in employees() if e["code"].startswith("EMP") and e["code"][3:].isdigit()]
    return f"EMP{max(numbers, default=0) + 1:03d}"


def save_employee(eid: int | None, fields: dict, skills: list, tools: list) -> int:
    """Create (eid None) or update an employee together with their skills and tools."""
    body = {**fields, "status": STATUS_VALUE[fields["status"]], "join_date": fields["join_date"].isoformat()}
    if eid is None:
        eid = send("POST", "/employees/", body)["id"]
    else:
        send("PUT", f"/employees/{eid}", body)
    send("PUT", f"/skills/employees/{eid}/profile", {"skills": skills, "tools": tools})
    return eid


def remove_employee(eid: int) -> None:
    send("DELETE", f"/employees/{eid}")


def create_login(eid: int, user_id: str, password: str, admin: bool) -> None:
    send("POST", "/auth/users", {
        "user_id": user_id.strip(), "password": password, "role": "admin" if admin else "employee", "employee_id": eid,
    })


def set_login_active(user_pk: int, active: bool) -> None:
    send("PUT", f"/auth/users/{user_pk}/active", {"is_active": active})


def reset_password(user_pk: int, password: str) -> None:
    send("PUT", f"/auth/users/{user_pk}/password", {"new_password": password})


# ---- overview numbers ----
def overview() -> dict:
    return fetch("/reports/overview")


def totals() -> dict:
    o = overview()
    t = o["today"]
    total = t["total_employees"]
    pct = lambda n: f"{(n / total * 100):.1f}%" if total else "0.0%"  # noqa: E731
    return {
        "total": total, "present": t["present_today"], "on_leave": t["on_leave_today"],
        "absent": t["absent_today"], "late": t["late_today"],
        "pct_present": pct(t["present_today"]), "pct_late": pct(t["late_today"]),
        "pct_leave": pct(t["on_leave_today"]), "pct_absent": pct(t["absent_today"]),
        "new_month": o["new_this_month"], "new_quarter": o["new_this_quarter"],
        "tenure": f"{o['average_tenure_years']:g} yrs",
    }


def headcount_series(n_months: int):
    """(labels, values) for the last n months ending this month."""
    rows = overview()["headcount"][-n_months:]
    return [calendar.month_abbr[r["month"]] for r in rows], [r["count"] for r in rows]


def monthly_attendance() -> list:
    """Six months, oldest first: label, rate and average people present / on leave / absent per day."""
    return [{**r, "label": calendar.month_abbr[r["month"]]} for r in overview()["monthly_attendance"]]


def dept_breakdown() -> list:
    return [(d["name"], d["count"]) for d in overview()["departments"]]


def attention() -> dict:
    a = overview()["attention"]
    return {"leave": a["pending_leave"], "timesheet": a["missing_check_outs"],
            "payroll": a["unpaid_payroll"], "accounts": a["pending_accounts"]}


def project_stats() -> tuple:
    p = overview()["projects"]
    return p["active"], p["assigned_employees"]


# ---- leave ----
def _leave(r: dict) -> dict:
    return {"id": r["id"], "emp": r["employee_name"], "type": r["leave_type_name"], "start": to_date(r["start_date"]),
            "end": to_date(r["end_date"]), "days": r["total_days"], "reason": r["reason"],
            "status": r["status"].capitalize(), "dept": r["department_name"] or "", "note": r["rejection_reason"] or ""}


def leave_list() -> list:
    return [_leave(r) for r in fetch("/leave/requests", limit=500)]


def pending_leave() -> int:
    return attention()["leave"]


def approve_leave(rid: int) -> None:
    send("PUT", f"/leave/{rid}/approve")


def reject_leave(rid: int, reason: str) -> None:
    send("PUT", f"/leave/{rid}/reject", **({"rejection_reason": reason} if reason else {}))


def reopen_leave(rid: int) -> None:
    send("PUT", f"/leave/{rid}/reopen")


def leave_types() -> list:
    return fetch("/leave/types")


def set_leave_days(type_id: int, days: int) -> None:
    send("PUT", f"/leave/types/{type_id}", {"days_allowed": days})


# ---- attendance ----
ATT_LABEL = {"present": "Present", "late": "Late", "half_day": "Half Day", "absent": "Absent",
             "on_leave": "On Leave", "holiday": "Holiday", None: "Not checked in"}


def _att(r: dict) -> dict:
    day = to_date(r["date"])
    label = ATT_LABEL[r["status"]]
    if r["status"] is None and (day.weekday() >= 5 or day > date.today()):
        label = "Day off"
    if not r["check_in"]:
        hours = "0h 00m"
    elif not r["check_out"]:
        hours = "In progress" if day == date.today() else "Missing check-out"
    else:
        hours = fmt_hours(r["working_hours"])
    return {"id": r["employee_id"], "emp": r["employee_name"], "code": r["employee_code"], "date": day,
            "in": hhmm(r["check_in"]), "out": hhmm(r["check_out"]), "hours": hours, "status": label}


def attendance(day: date) -> list:
    return [_att(r) for r in fetch("/attendance/day", date_filter=day.isoformat())]


def attendance_flags() -> list:
    return [_att(r) for r in fetch("/attendance/flags")]


def update_attendance(eid: int, day: date, t_in, t_out, absent: bool) -> None:
    send("PUT", f"/attendance/employee/{eid}", {
        "date": day.isoformat(), "absent": absent,
        "check_in": None if absent else t_in.strftime("%H:%M"),
        "check_out": None if absent or t_out is None else t_out.strftime("%H:%M"),
    })


# ---- payroll ----
def payroll_runs() -> list:
    return [{"id": f"{r['year']}_{r['month']}", "year": r["year"], "month_no": r["month"], "month": month_label(r["year"], r["month"]),
             "headcount": r["headcount"], "gross": r["gross"], "deductions": r["deductions"], "net": r["net"],
             "status": PAY_LABEL[r["status"]]} for r in fetch("/payroll/runs")]


def payroll_records(year: int, month: int) -> list:
    return fetch("/payroll/", year=year, month=month)


def payroll_estimate(year: int, month: int) -> dict:
    return fetch("/payroll/runs/preview", year=year, month=month)


def run_payroll(year: int, month: int) -> dict:
    return send("POST", "/payroll/runs", {"year": year, "month": month})


def mark_paid(year: int, month: int) -> None:
    send("PUT", "/payroll/runs/status", {"year": year, "month": month, "status": "processed"})


def payslip_pdf(payroll_id: int) -> bytes:
    return fetch_bytes(f"/payroll/{payroll_id}/payslip.pdf")


def salary_detail(eid: int) -> dict:
    """Current salary structure; raises ApiError 404 when there is none."""
    return fetch(f"/payroll/salary-details/{eid}")


def add_salary_detail(eid: int, values: dict) -> None:
    send("POST", "/payroll/salary-details", {"employee_id": eid, **values})


# ---- projects ----
TONES = {"Active": "green", "Pending": "amber", "Planning": "blue", "Completed": "green"}


def projects() -> list:
    return [{"id": p["id"], "name": p["name"], "status": p["status"], "progress": p["progress"],
             "deadline": to_date(p["end_date"]), "tone": TONES.get(p["status"], "blue"),
             "desc": p["description"] or "No description provided.",
             "team": [m["employee_name"] for m in p["team"]], "team_ids": [m["employee_id"] for m in p["team"]]}
            for p in fetch("/skills/projects")]


def catalogue() -> tuple[dict, dict]:
    """({skill name: id}, {tool name: id})"""
    return ({s["name"]: s["id"] for s in fetch("/skills/skills")}, {t["name"]: t["id"] for t in fetch("/skills/tools")})


def add_project(name: str, desc: str, status: str, deadline: date, skills: list, tools: list) -> int:
    pid = send("POST", "/skills/projects", {
        "name": name.strip(), "description": desc.strip() or None, "status": status, "end_date": deadline.isoformat(),
    })["id"]
    skill_ids, tool_ids = catalogue()
    for s in skills:
        send("POST", "/skills/project-requirements", {"project_id": pid, "required_skill_id": skill_ids[s], "proficiency_level": 3, "is_mandatory": True})
    for t in tools:
        send("POST", "/skills/project-requirements", {"project_id": pid, "required_tool_id": tool_ids[t], "proficiency_level": 2})
    return pid


def update_project(pid: int, status: str, progress: int, deadline: date, desc: str) -> None:
    send("PUT", f"/skills/projects/{pid}", {"status": status, "progress": progress, "end_date": deadline.isoformat(), "description": desc.strip() or None})


def delete_project(pid: int) -> None:
    send("DELETE", f"/skills/projects/{pid}")


def toggle_member(pid: int, eid: int) -> None:
    project = next(p for p in projects() if p["id"] == pid)
    send("DELETE" if eid in project["team_ids"] else "PUT", f"/skills/projects/{pid}/members/{eid}")


def search_by_description(query: str) -> list:
    """Employees whose CV is closest in meaning to the description (ChromaDB), best first.
    The first search after a server start loads the model, hence the long timeout."""
    return send("POST", "/skills/employees/search", {"query": query, "limit": 20}, timeout=(3.05, 120))


def match_scores(pid: int) -> dict:
    """{employee id: match %}; empty when the project has no requirements."""
    if not fetch(f"/skills/projects/{pid}/requirements"):
        return {}
    return {m["employee_id"]: m["match_score"] for m in send("POST", "/skills/employees/match", project_id=pid)}


# ---- announcements ----
CAT_LABEL = {"company": "Company", "hr": "HR", "events": "Events", "important": "Important"}


def announcements() -> list:
    return [{"id": a["id"], "cat": CAT_LABEL[a["category"]], "title": a["title"], "body": a["content"],
             "date": local_day(a["published_date"]), "author": a["author_name"] or "People & Culture"}
            for a in fetch("/company/announcements")]


def add_announcement(cat: str, title: str, body: str) -> None:
    send("POST", "/company/announcements", {
        "category": cat.lower(), "title": title.strip(), "content": body.strip(),
        "priority": "high" if cat.lower() == "important" else "medium",
    })


def delete_announcement(aid: int) -> None:
    send("DELETE", f"/company/announcements/{aid}")


# ---- holidays ----
def holidays() -> list:
    return [{"id": h["id"], "name": h["name"], "type": h["holiday_type"], "date": to_date(h["date"]), "yearly": h["is_recurring"]}
            for h in fetch("/company/holidays")]


def add_holiday(name: str, typ: str, when: date, yearly: bool) -> None:
    send("POST", "/company/holidays", {"name": name.strip(), "holiday_type": typ, "date": when.isoformat(), "is_recurring": yearly})


def update_holiday(hid: int, name: str, typ: str, when: date, yearly: bool) -> None:
    send("PUT", f"/company/holidays/{hid}", {"name": name.strip(), "holiday_type": typ, "date": when.isoformat(), "is_recurring": yearly})


def delete_holiday(hid: int) -> None:
    send("DELETE", f"/company/holidays/{hid}")


# ---- reports ----
def reports() -> list:
    return [{"id": r["id"], "name": r["name"], "kind": r["kind"], "period": month_label(r["year"], r["month"]),
             "generated": local_day(r["created_at"])} for r in fetch("/reports/saved")]


def add_report(name: str, kind: str, year: int, month: int) -> None:
    send("POST", "/reports/saved", {"name": name.strip(), "kind": kind, "year": year, "month": month})


def delete_report(rid: int) -> None:
    send("DELETE", f"/reports/saved/{rid}")


def report_table(rid: int) -> dict:
    return fetch(f"/reports/saved/{rid}/table")
