"""
Shared in-memory data store used by BOTH portals.

HR / Admin writes (publish an announcement, approve leave, add a holiday ...) and the Employee
portal reads it, and the other way round (an employee applies for leave -> HR sees it).

It lives in st.cache_resource, so every browser session of the running server sees the same
data. It resets when the server restarts. This is the only file you need to replace with real
backend / database calls (each function below is one call to your API).
"""
from __future__ import annotations

import calendar
import threading
from datetime import date, datetime, timedelta

import streamlit as st

LOCK = threading.RLock()
DEPARTMENTS = ["Design", "Engineering", "People & Culture", "Sales", "Finance", "Operations", "Product & Design", "Sales & Marketing", "People & Finance"]
LEAVE_TYPES = ["Annual Leave", "Sick Leave", "Casual Leave", "Comp-Off", "Work from Home"]


def _day(offset: int) -> date:
    return date.today() + timedelta(days=offset)


def _leave(i, emp, kind, a, b, reason, status):
    start, end = _day(a), _day(b)
    return {"id": i, "emp": emp, "type": kind, "start": start, "end": end, "days": (end - start).days + 1,
            "reason": reason, "status": status, "applied": datetime.now() - timedelta(days=max(1, 8 - i)), "source": "seed"}


def _seed() -> dict:
    today = date.today()
    prev_end = today.replace(day=1) - timedelta(days=1)
    return {
        "seq": 1000,
        "employees": [
            {"id": 1, "name": "Sarah Chen", "role": "Product Designer", "dept": "Design", "status": "Active", "email": "sarah.chen@peoplehub.com",
             "exp": 7, "title": "Product Designer", "skills": ["Design Systems", "User Research"], "tools": ["Figma", "Prototyping"]},
            {"id": 2, "name": "Marcus Williams", "role": "Frontend Engineer", "dept": "Engineering", "status": "Active", "email": "marcus.williams@peoplehub.com",
             "exp": 6, "title": "Frontend Engineer", "skills": ["React", "Design Systems"], "tools": ["TypeScript", "Figma"]},
            {"id": 3, "name": "Priya Nair", "role": "People Partner", "dept": "People & Culture", "status": "On Leave", "email": "priya.nair@peoplehub.com",
             "exp": 5, "title": "People Partner", "skills": ["Recruiting", "Employee Relations"], "tools": ["Workday", "Excel"]},
            {"id": 4, "name": "Daniel Kim", "role": "Account Executive", "dept": "Sales", "status": "Active", "email": "daniel.kim@peoplehub.com",
             "exp": 4, "title": "Data Analyst", "skills": ["Data Analysis", "Reporting"], "tools": ["Python", "Power BI"]},
            {"id": 5, "name": "Elena Rossi", "role": "Finance Analyst", "dept": "Finance", "status": "Active", "email": "elena.rossi@peoplehub.com",
             "exp": 5, "title": "Finance Analyst", "skills": ["Data Analysis", "Planning"], "tools": ["Excel", "Power BI"]},
        ],
        # org-wide numbers that are not part of the sample directory above
        "org": {"base_total": 243, "base_on_leave": 13, "absent": 8, "late": 8, "new_quarter": 12,
                "other_projects": 5, "other_assigned": 24, "timesheet_flags": 3, "payroll_changes": 2, "new_starters": 5,
                "avg_tenure": "3.2 yrs", "tenure_note": "+4 months YoY"},
        "leave": [
            _leave(1, "Priya Nair", "Annual Leave", 4, 6, "Family trip", "Pending"),
            _leave(2, "Daniel Kim", "Work from Home", 3, 3, "Home maintenance", "Pending"),
            _leave(3, "Sarah Chen", "Sick Leave", 2, 2, "Medical rest", "Approved"),
            _leave(4, "Marcus Williams", "Casual Leave", 8, 8, "Personal errand", "Pending"),
            _leave(5, "Elena Rossi", "Annual Leave", 14, 16, "Vacation", "Pending"),
            _leave(6, "Rahul Verma", "Sick Leave", 1, 1, "Fever", "Pending"),
            _leave(7, "Ananya Iyer", "Comp-Off", 9, 9, "Weekend release support", "Pending"),
            _leave(8, "Meera Shah", "Annual Leave", -12, -11, "Wedding", "Approved"),
        ],
        "policy": {"Annual Leave": 24, "Sick Leave": 10, "Casual Leave": 6, "Comp-Off": 4, "Work from Home": 24},
        "attendance": [
            {"emp": "Sarah Chen", "in": "08:57", "out": "18:04", "status": "Active"},
            {"emp": "Marcus Williams", "in": "09:12", "out": "18:10", "status": "Active"},
            {"emp": "Priya Nair", "in": None, "out": None, "status": "On Leave"},
            {"emp": "Daniel Kim", "in": "09:38", "out": None, "status": "Active"},
        ],
        "payroll": [
            {"id": 1, "emp": "All Employees", "month": f"{calendar.month_name[prev_end.month]} {prev_end.year}", "gross": 1901450,
             "deductions": 289220, "net": 1612230, "status": "Paid", "headcount": 248},
        ],
        "projects": [
            {"id": 1, "name": "PeopleHub Mobile", "status": "Active", "progress": 68, "deadline": _day(64), "tone": "blue",
             "desc": "Create the employee self-service mobile experience for attendance, leave, and payslips.",
             "team": ["Sarah Chen", "Marcus Williams", "Priya Nair"]},
            {"id": 2, "name": "Payroll Automation", "status": "Pending", "progress": 44, "deadline": _day(36), "tone": "amber",
             "desc": "Automate monthly salary calculations, approvals, statutory deductions, and payslip delivery.",
             "team": ["Elena Rossi", "Daniel Kim"]},
            {"id": 3, "name": "Workforce Insights", "status": "Active", "progress": 82, "deadline": _day(82), "tone": "green",
             "desc": "Build an HR analytics workspace for headcount, retention, skills, and capacity planning.",
             "team": ["Daniel Kim", "Sarah Chen", "Elena Rossi"]},
        ],
        "announcements": [],
        "holidays": [
            {"id": 1, "name": "New Year's Day", "type": "Public Holiday", "month": 1, "day": 1, "year": None},
            {"id": 2, "name": "Labor Day", "type": "Public Holiday", "month": 5, "day": 1, "year": None},
            {"id": 3, "name": "Memorial Day", "type": "National Holiday", "month": 5, "day": 26, "year": None},
            {"id": 4, "name": "Independence Day", "type": "National Holiday", "month": 7, "day": 4, "year": None},
            {"id": 5, "name": "Labor Day", "type": "Public Holiday", "month": 9, "day": 1, "year": None},
            {"id": 6, "name": "Christmas Day", "type": "Public Holiday", "month": 12, "day": 25, "year": None},
        ],
        "reports": [
            {"id": 1, "name": "Monthly Headcount", "kind": "Workforce", "period": f"{calendar.month_name[today.month]} {today.year}", "generated": today, "status": "Active"},
            {"id": 2, "name": "Attendance Summary", "kind": "Attendance", "period": f"{calendar.month_name[today.month]} {today.year}", "generated": today - timedelta(days=2), "status": "Active"},
            {"id": 3, "name": "Payroll Audit", "kind": "Payroll", "period": f"{calendar.month_name[prev_end.month]} {prev_end.year}", "generated": prev_end, "status": "Active"},
        ],
    }


@st.cache_resource
def get_store() -> dict:
    return _seed()


def next_id() -> int:
    s = get_store()
    with LOCK:
        s["seq"] += 1
        return s["seq"]


# ======================================================================================
# Employees
# ======================================================================================
def employees() -> list:
    return get_store()["employees"]


def get_employee(eid: int):
    return next((e for e in employees() if e["id"] == eid), None)


def add_employee(name, role, dept, status="Active", email="", exp=1, skills=None, tools=None) -> dict:
    with LOCK:
        rec = {"id": next_id(), "name": name.strip(), "role": role.strip(), "dept": dept, "status": status,
               "email": email.strip() or f"{name.strip().lower().replace(' ', '.')}@peoplehub.com", "exp": int(exp),
               "title": role.strip(), "skills": skills or [], "tools": tools or []}
        employees().append(rec)
        get_store()["org"]["new_starters"] += 1
        return rec


def update_employee(eid: int, **fields) -> None:
    with LOCK:
        e = get_employee(eid)
        if e:
            e.update(fields)
            if "role" in fields:
                e["title"] = fields["role"]


def remove_employee(eid: int) -> None:
    with LOCK:
        e = get_employee(eid)
        if not e:
            return
        employees().remove(e)
        for p in get_store()["projects"]:
            if e["name"] in p["team"]:
                p["team"].remove(e["name"])
        get_store()["attendance"][:] = [a for a in get_store()["attendance"] if a["emp"] != e["name"]]


def totals() -> dict:
    s = get_store()
    emps, o = s["employees"], s["org"]
    total = o["base_total"] + len(emps)
    on_leave = o["base_on_leave"] + sum(1 for e in emps if e["status"] == "On Leave")
    inactive = sum(1 for e in emps if e["status"] == "Inactive")
    absent, late = o["absent"], o["late"]
    present = max(total - on_leave - absent - inactive, 0)
    pct = lambda n: f"{(n / total * 100):.1f}%" if total else "0.0%"  # noqa: E731
    return {"total": total, "present": present, "on_leave": on_leave, "absent": absent, "late": late,
            "pct_present": pct(present), "pct_late": pct(late), "pct_leave": pct(on_leave), "pct_absent": pct(absent),
            "new_quarter": o["new_quarter"] + max(len(emps) - 5, 0)}


def headcount_series(n_months: int):
    """(labels, values) for the last n months ending this month; the last value is today's headcount."""
    cur = totals()["total"]
    offs = [-52, -47, -43, -39, -34, -30, -26, -19, -16, -11, -5, 0]
    offs = ([offs[0] - 5 * k for k in range(max(n_months - 12, 0), 0, -1)] + offs)[-n_months:]
    # last six points keep the shape of the design: -19 -16 -11 -10 -5 0
    if n_months >= 6:
        offs[-6:] = [-19, -16, -11, -10, -5, 0]
    vals = [cur + o for o in offs]
    today = date.today()
    labels = []
    for k in range(n_months - 1, -1, -1):
        idx = today.year * 12 + today.month - 1 - k
        _, m = divmod(idx, 12)
        labels.append(calendar.month_abbr[m + 1])
    return labels, vals


BUCKET = {"Design": "Product & Design", "Product & Design": "Product & Design", "Engineering": "Engineering",
          "Sales": "Sales & Marketing", "Sales & Marketing": "Sales & Marketing", "Operations": "Operations",
          "People & Culture": "People & Finance", "Finance": "People & Finance", "People & Finance": "People & Finance"}
BUCKETS = ["Engineering", "Product & Design", "Sales & Marketing", "Operations", "People & Finance"]


def bucket(dept: str) -> str:
    return BUCKET.get(dept, "Operations")


def dept_breakdown() -> list:
    """[(label, count)] for the five department buckets used by the overview chart."""
    buckets = {"Engineering": 77, "Product & Design": 53, "Sales & Marketing": 45, "Operations": 38, "People & Finance": 30}
    for e in employees():
        buckets[bucket(e["dept"])] += 1
    return list(buckets.items())


# ======================================================================================
# Leave
# ======================================================================================
def leave_list() -> list:
    return get_store()["leave"]


def pending_leave() -> int:
    return sum(1 for r in leave_list() if r["status"] == "Pending")


def add_leave(emp: str, kind: str, start: date, end: date, reason: str, source: str = "employee") -> int:
    with LOCK:
        rid = next_id()
        leave_list().insert(0, {"id": rid, "emp": emp, "type": kind, "start": start, "end": end,
                                "days": (end - start).days + 1, "reason": reason or "Not provided", "status": "Pending",
                                "applied": datetime.now(), "source": source})
        return rid


def set_leave_status(rid: int, status: str) -> None:
    with LOCK:
        for r in leave_list():
            if r["id"] == rid:
                r["status"] = status


def leave_status(rid: int):
    r = next((x for x in leave_list() if x["id"] == rid), None)
    return r["status"] if r else None


def policy() -> dict:
    return get_store()["policy"]


# ======================================================================================
# Attendance
# ======================================================================================
def attendance() -> list:
    return get_store()["attendance"]


def update_attendance(emp: str, t_in, t_out) -> None:
    with LOCK:
        for a in attendance():
            if a["emp"] == emp:
                a["in"], a["out"] = t_in, t_out
                if t_in and a["status"] == "On Leave":
                    a["status"] = "Active"
        o = get_store()["org"]
        if o["timesheet_flags"] > 0:
            o["timesheet_flags"] -= 1


def hours_text(a: dict) -> str:
    if a["status"] == "On Leave" or not a["in"]:
        return "0h 00m"
    if not a["out"]:
        return "In progress"
    h1, m1 = map(int, a["in"].split(":"))
    h2, m2 = map(int, a["out"].split(":"))
    mins = max((h2 * 60 + m2) - (h1 * 60 + m1), 0)
    return f"{mins // 60}h {mins % 60:02d}m"


def clock12(t) -> str:
    if not t:
        return "—"
    return datetime.strptime(t, "%H:%M").strftime("%I:%M %p")


# ======================================================================================
# Payroll
# ======================================================================================
def payroll() -> list:
    return get_store()["payroll"]


def payroll_estimate() -> dict:
    n = totals()["total"]
    gross = int(round(1901450 * n / 248, -1))
    ded = int(round(gross * 0.1521))
    return {"headcount": n, "gross": gross, "deductions": ded, "net": gross - ded}


def add_payroll(month: str) -> dict:
    with LOCK:
        est = payroll_estimate()
        rec = {"id": next_id(), "emp": "All Employees", "month": month, **est, "status": "Processing"}
        payroll().insert(0, rec)
        get_store()["org"]["payroll_changes"] = 0
        return rec


def set_payroll_status(pid: int, status: str) -> None:
    with LOCK:
        for p in payroll():
            if p["id"] == pid:
                p["status"] = status


# ======================================================================================
# Projects
# ======================================================================================
def projects() -> list:
    return get_store()["projects"]


def add_project(name: str, desc: str, status: str, deadline: date) -> dict:
    with LOCK:
        tone = {"Active": "green", "Pending": "amber", "Planning": "blue"}.get(status, "blue")
        rec = {"id": next_id(), "name": name.strip(), "status": status, "progress": 0, "deadline": deadline, "tone": tone,
               "desc": desc.strip() or "No description provided.", "team": []}
        projects().append(rec)
        return rec


def toggle_member(pid: int, name: str) -> bool:
    """Add the person to the project team, or remove them if already in. Returns True if now in the team."""
    with LOCK:
        for p in projects():
            if p["id"] == pid:
                if name in p["team"]:
                    p["team"].remove(name)
                    return False
                p["team"].append(name)
                return True
    return False


def project_stats() -> tuple:
    s = get_store()
    o = s["org"]
    active = o["other_projects"] + len(s["projects"])
    assigned = o["other_assigned"] + sum(len(p["team"]) for p in s["projects"])
    return active, assigned


# ======================================================================================
# Announcements (published by HR, shown in both portals)
# ======================================================================================
def announcements() -> list:
    return get_store()["announcements"]


def add_announcement(cat: str, title: str, body: str) -> dict:
    with LOCK:
        rec = {"id": next_id(), "cat": cat.title() if cat != "HR" else "HR", "title": title.strip(), "body": body.strip(),
               "date": datetime.now()}
        announcements().insert(0, rec)
        return rec


def delete_announcement(aid: int) -> None:
    with LOCK:
        announcements()[:] = [a for a in announcements() if a["id"] != aid]


# ======================================================================================
# Holidays (shared with the employee holiday calendar)
# ======================================================================================
def holidays() -> list:
    return get_store()["holidays"]


def add_holiday(name: str, typ: str, when: date, yearly: bool = False) -> dict:
    with LOCK:
        rec = {"id": next_id(), "name": name.strip(), "type": typ, "month": when.month, "day": when.day,
               "year": None if yearly else when.year}
        holidays().append(rec)
        return rec


def update_holiday(hid: int, name: str, typ: str, when: date) -> None:
    with LOCK:
        for h in holidays():
            if h["id"] == hid:
                keep_yearly = h["year"] is None
                h.update(name=name.strip(), type=typ, month=when.month, day=when.day, year=None if keep_yearly else when.year)


def delete_holiday(hid: int) -> None:
    with LOCK:
        holidays()[:] = [h for h in holidays() if h["id"] != hid]


def holidays_for(year: int) -> dict:
    """{(month, day): (name, type)} for one calendar year (yearly holidays + holidays dated in that year)."""
    out = {}
    for h in holidays():
        if h["year"] is None or h["year"] == year:
            out[(h["month"], h["day"])] = (h["name"], h["type"])
    return out


# ======================================================================================
# Reports
# ======================================================================================
def reports() -> list:
    return get_store()["reports"]


def add_report(name: str, kind: str, period: str) -> dict:
    with LOCK:
        rec = {"id": next_id(), "name": name.strip(), "kind": kind, "period": period, "generated": date.today(), "status": "Active"}
        reports().insert(0, rec)
        return rec


# ======================================================================================
# "Needs attention" counters
# ======================================================================================
def attention() -> dict:
    o = get_store()["org"]
    return {"leave": pending_leave(), "timesheet": o["timesheet_flags"], "payroll": o["payroll_changes"], "starters": o["new_starters"]}


# ======================================================================================
# Formatting helpers
# ======================================================================================
def fmt_range(r: dict) -> str:
    a, b = r["start"], r["end"]
    if a == b:
        return f"{a:%b} {a.day}"
    return f"{a:%b} {a.day} – {b:%b} {b.day}"


def fmt_days(n: int) -> str:
    return f"{n} day{'s' if n != 1 else ''}"


def money(v) -> str:
    return f"${v:,.0f}"
