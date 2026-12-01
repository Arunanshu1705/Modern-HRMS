"""
Data access for the Employee portal: everything belongs to the signed-in employee.
"""
from __future__ import annotations

import calendar
from collections import Counter
from datetime import date, datetime, timedelta

from services.api_client import ApiError, fetch, fetch_bytes, send
from utils.store import PAY_LABEL, announcements, hhmm, last_months, month_label, to_date

ATTENDED = ("present", "late", "half_day")
TARGET = 95  # attendance target shown in the charts, percent


# ---- profile ----
def profile() -> dict:
    p = fetch("/employees/me")
    return {
        "name": f"{p['first_name']} {p['last_name']}", "first": p["first_name"], "title": p["designation"] or "—",
        "dept": p["department_name"] or "Unassigned", "emp_id": p["employee_code"], "email": p["email"],
        "phone": p["phone"] or "", "address": p["address"] or "", "city": p["city"] or "", "state": p["state"] or "",
        "postal_code": p["postal_code"] or "", "country": p["country"] or "", "summary": p["summary"] or "",
        "join_date": to_date(p["join_date"]), "prior": p["prior_experience_years"] or 0.0,
    }


def update_profile(**fields) -> None:
    send("PUT", "/employees/me", fields)


def change_password(current: str, new: str) -> None:
    send("PUT", "/auth/password", {"current_password": current, "new_password": new})


# ---- attendance ----
def days(start: date, end: date) -> dict[date, dict]:
    rows = fetch("/attendance/me/calendar", start_date=start.isoformat(), end_date=end.isoformat())
    return {to_date(r["date"]): {"status": r["status"], "in": hhmm(r["check_in"]), "out": hhmm(r["check_out"]),
                                 "hours": r["working_hours"]} for r in rows}


def month_days(year: int, month: int) -> dict[date, dict]:
    return days(date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1]))


def today_punch() -> tuple[datetime | None, datetime | None]:
    """(check-in, check-out) of today."""
    today = date.today()
    d = month_days(today.year, today.month)[today]
    stamp = lambda t: datetime.combine(today, datetime.strptime(t, "%H:%M").time()) if t else None  # noqa: E731
    return stamp(d["in"]), stamp(d["out"])


def check_in() -> None:
    send("POST", "/attendance/check-in")


def check_out() -> None:
    send("POST", "/attendance/check-out")


def history(n_days: int = 45) -> list:
    """Recent days with a record or an absence, newest first."""
    today = date.today()
    out = []
    for day, d in sorted(days(today - timedelta(days=n_days), today).items(), reverse=True):
        if d["status"] in (*ATTENDED, "absent", "on_leave"):
            out.append({"date": day, **d})
    return out


def counts(rows: dict[date, dict]) -> Counter:
    return Counter(d["status"] for d in rows.values() if d["status"])


def rate(c: Counter) -> float | None:
    attended = sum(c[s] for s in ATTENDED)
    expected = attended + c["absent"]
    return round(attended / expected * 100, 1) if expected else None


def trend() -> dict:
    """Attendance rate of the last six months plus the figures under the chart."""
    today = date.today()
    months = last_months(6)[::-1]
    rows = days(date(months[0][0], months[0][1], 1), today)
    series = []
    for y, m in months:
        r = rate(counts({k: v for k, v in rows.items() if (k.year, k.month) == (y, m)}))
        if r is not None:
            series.append((calendar.month_abbr[m], calendar.month_name[m], r))
    streak = 0
    for _, d in sorted(rows.items(), reverse=True):
        if d["status"] == "present":
            streak += 1
        elif d["status"] in ("late", "absent", "half_day"):
            break
    if not series:
        return {"labels": [], "values": [], "target": TARGET, "streak": streak}
    values = [v for _, _, v in series]
    avg = sum(values) / len(values)
    best = max(series, key=lambda s: s[2])
    return {"labels": [s[0] for s in series], "values": values, "target": TARGET, "streak": streak, "avg": avg,
            "delta": values[-1] - values[-2] if len(values) > 1 else 0.0, "best_month": best[1], "best_value": best[2],
            "vs_target": avg - TARGET}


# ---- leave ----
def leave_balances() -> list:
    return [{"type": b["leave_type_name"], "type_id": b["leave_type_id"], "total": b["total_days"],
             "remaining": b["remaining_days"], "pending": b["pending_days"]} for b in fetch("/leave/balance")]


def leave_types() -> dict:
    return {t["name"]: t["id"] for t in fetch("/leave/types")}


def leave_requests() -> list:
    return [{"id": r["id"], "type": r["leave_type_name"], "start": to_date(r["start_date"]), "end": to_date(r["end_date"]),
             "days": r["total_days"], "reason": r["reason"], "status": r["status"].capitalize(),
             "note": r["rejection_reason"] or ""} for r in fetch("/leave/history")]


def apply_leave(type_id: int, start: date, end: date, reason: str) -> None:
    send("POST", "/leave/request", {"leave_type_id": type_id, "start_date": start.isoformat(),
                                    "end_date": end.isoformat(), "reason": reason})


def cancel_leave(rid: int) -> None:
    send("PUT", f"/leave/{rid}/cancel")


# ---- payroll ----
def payroll() -> list:
    return [{"id": p["id"], "year": p["year"], "month_no": p["month"], "month": month_label(p["year"], p["month"]),
             "gross": p["total_earnings"], "deductions": p["total_deductions"], "net": p["net_salary"],
             "tax": p["tax_deduction"], "status": PAY_LABEL[p["status"]]} for p in fetch("/payroll/me")]


def payslip_pdf(payroll_id: int) -> bytes:
    return fetch_bytes(f"/payroll/{payroll_id}/payslip.pdf")


def salary() -> dict | None:
    try:
        return fetch("/payroll/salary-details/me")
    except ApiError as exc:
        if exc.status == 404:
            return None
        raise


# ---- CV ----
def skills() -> list:
    return [{"id": s["skill_id"], "name": s["skill_name"], "level": s["proficiency_level"]} for s in fetch("/skills/employee-skills/me")]


def tools() -> list:
    return [{"id": t["tool_id"], "name": t["tool_name"], "level": t["proficiency_level"]} for t in fetch("/skills/employee-tools/me")]


def add_skill(kind: str, name: str, level: int, years: float) -> None:
    path = "employee-tools" if kind == "Tool" else "employee-skills"
    send("POST", f"/skills/{path}/by-name", {"name": name, "proficiency_level": level, "years_of_experience": years})


def remove_skill(kind: str, ident: int) -> None:
    send("DELETE", f"/skills/{'employee-tools' if kind == 'Tool' else 'employee-skills'}/{ident}")


def experience() -> list:
    return fetch("/skills/work-experience/me")


def add_experience(title: str, company: str, start: date, end: date | None, desc: str) -> None:
    send("POST", "/skills/work-experience", {"designation": title, "company_name": company, "start_date": start.isoformat(),
                                             "end_date": end.isoformat() if end else None, "description": desc or None})


def remove_experience(ident: int) -> None:
    send("DELETE", f"/skills/work-experience/{ident}")


def certifications() -> list:
    return fetch("/skills/certifications/me")


def add_certification(name: str, issuer: str, issued: date | None, expires: date | None, credential: str) -> None:
    send("POST", "/skills/certifications", {
        "name": name, "issuing_organization": issuer, "issue_date": issued.isoformat() if issued else None,
        "expiry_date": expires.isoformat() if expires else None, "credential_id": credential or None})


def remove_certification(ident: int) -> None:
    send("DELETE", f"/skills/certifications/{ident}")


def projects() -> list:
    return fetch("/skills/employee-projects/me")


# ---- company ----
def holidays(year: int) -> dict:
    """{(month, day): (name, type)} for one year."""
    out = {}
    for h in fetch("/company/holidays", year=year):
        d = to_date(h["date"])
        out[(d.month, d.day)] = (h["name"], h["holiday_type"])
    return out


def next_holiday() -> tuple[date, str] | None:
    rows = fetch("/company/holidays/upcoming", limit=1)
    return (to_date(rows[0]["date"]), rows[0]["name"]) if rows else None


# ---- notifications ----
def notifications() -> list:
    """(title, sub, when, icon, bg, fg, page slug, unread) built from what changed recently."""
    today = date.today()
    items = []
    for r in leave_requests()[:3]:
        if r["status"] in ("Approved", "Rejected") and r["end"] >= today - timedelta(days=7):
            ok = r["status"] == "Approved"
            items.append((f"Leave request {r['status'].lower()}", f"{r['type']} · {r['start']:%b} {r['start'].day}",
                          r["note"], "calendar", "#e6f8ef" if ok else "#fdecec", "#059669" if ok else "#dc2626", "leave", True))
    paid = [p for p in payroll() if p["status"] == "Paid"][:1]
    if paid:
        items.append((f"{paid[0]['month']} payslip is ready", f"Net salary ${paid[0]['net']:,.2f}", "", "wallet", "#e8f1ff", "#2563eb", "payroll", False))
    for a in announcements()[:2]:
        items.append((a["title"], f"{a['cat']} announcement", f"{a['date']:%b} {a['date'].day}", "megaphone", "#f1eaff", "#7c3aed",
                      "announcements", a["date"] >= today - timedelta(days=3)))
    nxt = next_holiday()
    if nxt and (nxt[0] - today).days <= 30:
        items.append((f"Upcoming holiday: {nxt[1]}", f"Office closed on {nxt[0]:%b} {nxt[0].day}", "", "calendar", "#fff4dd", "#d97706", "holidays", False))
    return items
