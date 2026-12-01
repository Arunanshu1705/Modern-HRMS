"""
Seed PeopleHub HRMS with demo data. Safe to run again: does nothing once users exist.

The accounts below have public passwords. Never seed a database that holds real data.
"""
import random
from datetime import date, datetime, time, timedelta

from app.core.security import get_password_hash
from app.database.database import SessionLocal, init_db
from app.models import (
    Announcement, AnnouncementCategory, AnnouncementPriority, Attendance, Certification,
    Department, Employee, EmployeeProject, EmployeeSkill, EmployeeTool, Holiday, LeaveRequest,
    LeaveStatus, LeaveType, PaymentStatus, Project, ProjectRequirement, Role, SalaryDetail,
    Skill, Tool, User, UserRole, WorkExperience,
)
from app.services import leave as leave_svc
from app.services.attendance import hours_between, status_for
from app.services.payroll import build_payroll

DEPARTMENTS = [
    ("Engineering", "ENG"), ("Human Resources", "HR"), ("Finance", "FIN"),
    ("Marketing", "MKT"), ("Operations", "OPS"), ("Design", "DSN"),
]
ROLES = [
    "Software Engineer", "Senior Software Engineer", "Product Designer", "HR Manager",
    "Finance Manager", "Marketing Manager", "Operations Manager",
]
LEAVE_TYPES = [
    ("Annual Leave", "AL", 20, "Annual vacation leave"), ("Sick Leave", "SL", 10, "Sick leave"),
    ("Casual Leave", "CL", 6, "Casual leave"), ("Comp-Off", "CO", 4, "Compensatory off"),
    ("Work from Home", "WFH", 24, "Remote working days"),
]
# login, password, admin?, first, last, code, designation, department, role, joined, basic salary,
# prior years, skills, tools
PEOPLE = [
    ("admin", "admin123", True, "Admin", "User", "EMP001", "System Administrator", "Human Resources",
     "HR Manager", date(2020, 1, 1), 6000, 6, ["Employee Relations"], ["Excel"]),
    ("Pabitra", "Pabi", True, "Pabitra", "Pradhan", "PH-1001", "HR Manager", "Human Resources",
     "HR Manager", date(2023, 5, 10), 6200, 3, ["Employee Relations", "Project Management"], ["Excel"]),
    ("Arunanshu", "Arun", True, "Arunanshu", "Das", "PH-1003", "HR Administrator", "Human Resources",
     "HR Manager", date(2024, 1, 15), 5800, 2, ["Project Management", "Python"], ["Jira"]),
    ("PH-2048", "PeopleHub", False, "John", "Carter", "PH-2048", "Senior Product Designer", "Design",
     "Product Designer", date(2021, 8, 2), 5600, 4,
     ["Product Design", "User Research", "Design Systems"], ["Figma", "Jira"]),
    ("john.doe", "password123", False, "John", "Doe", "EMP002", "Software Engineer", "Engineering",
     "Software Engineer", date(2021, 3, 15), 5000, 1, ["Python", "SQL", "JavaScript"], ["Git", "Docker"]),
    ("jane.smith", "password123", False, "Jane", "Smith", "EMP003", "Senior Software Engineer",
     "Engineering", "Senior Software Engineer", date(2020, 6, 1), 6500, 4,
     ["Python", "Machine Learning", "SQL"], ["Git", "Docker", "AWS"]),
    ("bob.johnson", "password123", False, "Bob", "Johnson", "EMP004", "Operations Manager",
     "Operations", "Operations Manager", date(2019, 8, 20), 5900, 5,
     ["Project Management", "Data Analysis"], ["Jira", "Excel"]),
    ("alice.williams", "password123", False, "Alice", "Williams", "EMP005", "Finance Manager",
     "Finance", "Finance Manager", date(2019, 2, 10), 6100, 6, ["Data Analysis", "SQL"], ["Excel"]),
    ("charlie.brown", "password123", False, "Charlie", "Brown", "EMP006", "Marketing Manager",
     "Marketing", "Marketing Manager", date(2020, 11, 5), 5700, 3, ["Data Analysis"], ["Excel"]),
]


def seed_database() -> bool:
    """Fill an empty database. Returns False when there is already data."""
    db = SessionLocal()
    rng = random.Random(42)
    today = date.today()
    try:
        if db.query(User).first():
            print("Database already has users - nothing to seed.")
            return False
        print("Seeding demo data...")

        departments = {n: Department(name=n, code=c, description=f"{n} Department") for n, c in DEPARTMENTS}
        roles = {n: Role(name=n) for n in ROLES}
        leave_types = [
            LeaveType(name=n, code=c, days_allowed=d, description=t, is_paid=True)
            for n, c, d, t in LEAVE_TYPES
        ]
        db.add_all([*departments.values(), *roles.values(), *leave_types])
        db.flush()

        skills, tools, employees = {}, {}, []
        for (login, password, admin, first, last, code, title, dept, role, joined, basic, prior,
             skill_names, tool_names) in PEOPLE:
            user = User(
                user_id=login, password_hash=get_password_hash(password),
                role=UserRole.ADMIN if admin else UserRole.EMPLOYEE,
            )
            db.add(user)
            db.flush()
            employee = Employee(
                user_id=user.id, first_name=first, last_name=last,
                email=f"{first}.{last}@peoplehub.com".lower(), phone=f"555-01{len(employees):02d}",
                employee_code=code, designation=title, department_id=departments[dept].id,
                role_id=roles[role].id, join_date=joined, prior_experience_years=prior,
                city="Sample City", state="Sample State", postal_code="12345",
                summary=f"{title} in the {dept} team at PeopleHub.",
            )
            db.add(employee)
            db.flush()
            employees.append(employee)
            leave_svc.ensure_balances(db, employee, today.year)
            for name in skill_names:
                if name not in skills:
                    skills[name] = Skill(name=name)
                    db.add(skills[name])
                    db.flush()
                db.add(EmployeeSkill(
                    employee_id=employee.id, skill_id=skills[name].id,
                    proficiency_level=rng.randint(3, 5), years_of_experience=float(rng.randint(1, 6)),
                ))
            for name in tool_names:
                if name not in tools:
                    tools[name] = Tool(name=name)
                    db.add(tools[name])
                    db.flush()
                db.add(EmployeeTool(
                    employee_id=employee.id, tool_id=tools[name].id,
                    proficiency_level=rng.randint(2, 5), years_of_experience=float(rng.randint(1, 5)),
                ))
            db.add(SalaryDetail(
                employee_id=employee.id, basic_salary=basic, hra=basic * 0.2, da=basic * 0.1,
                transport_allowance=200, medical_allowance=150, other_allowances=100,
                pf_deduction=basic * 0.12, tax_deduction=basic * 0.1, other_deductions=50,
                effective_date=joined,
            ))
        db.flush()

        year = today.year
        # recurring: they repeat every year
        for name, month, day, kind in [
            ("New Year's Day", 1, 1, "Public Holiday"), ("Labor Day", 5, 1, "Public Holiday"),
            ("Company Anniversary", 6, 15, "Company Holiday"),
            ("Independence Day", 7, 4, "National Holiday"), ("Christmas Day", 12, 25, "Public Holiday"),
        ]:
            db.add(Holiday(
                name=name, date=date(year, month, day), holiday_type=kind,
                description=f"{name} celebration", is_recurring=True,
            ))

        # About six months of attendance, so the trend charts have something to show.
        for employee in employees:
            for back in range(1, 181):
                day = today - timedelta(days=back)
                if day.weekday() >= 5 or (day.month, day.day) in {(1, 1), (5, 1), (6, 15), (7, 4), (12, 25)}:
                    continue
                if rng.random() < 0.04:
                    continue  # absent
                late = rng.random() < 0.12
                check_in = time(9, rng.randint(1, 45)) if late else time(8, rng.randint(20, 59))
                check_out = time(17, rng.randint(0, 59))
                db.add(Attendance(
                    employee_id=employee.id, date=datetime.combine(day, check_in), check_in=check_in,
                    check_out=check_out, working_hours=hours_between(check_in, check_out),
                    status=status_for(check_in),
                ))
        db.flush()

        # Two pending requests, inside the current year so they always have a balance.
        by_code = {e.employee_code: e for e in employees}
        last_day = date(year, 12, 31)
        for code, type_index, offset, days, reason in [
            ("EMP002", 0, 7, 3, "Family vacation"), ("PH-2048", 4, 3, 1, "Home maintenance"),
        ]:
            start = min(today + timedelta(days=offset), last_day)
            end = min(start + timedelta(days=days - 1), last_day)
            db.add(LeaveRequest(
                employee_id=by_code[code].id, leave_type_id=leave_types[type_index].id,
                start_date=start, end_date=end, total_days=(end - start).days + 1,
                reason=reason, status=LeaveStatus.PENDING,
            ))

        # Three finished months of paid payroll
        month_index = today.year * 12 + today.month - 1
        for back in (3, 2, 1):
            pay_year, pay_month = divmod(month_index - back, 12)
            for employee in employees:
                payroll = build_payroll(db, employee, pay_month + 1, pay_year)
                if payroll:
                    payroll.status = PaymentStatus.PROCESSED
                    payroll.processed_date = datetime.utcnow()
                    db.add(payroll)

        projects = [
            Project(name="PeopleHub Mobile", status="Active", progress=68,
                    description="Employee self-service mobile experience for attendance, leave and payslips.",
                    start_date=(today - timedelta(days=120)).isoformat(),
                    end_date=(today + timedelta(days=64)).isoformat()),
            Project(name="Payroll Automation", status="Pending", progress=44,
                    description="Automate monthly salary calculations, approvals and payslip delivery.",
                    end_date=(today + timedelta(days=36)).isoformat()),
            Project(name="Workforce Insights", status="Active", progress=82,
                    description="HR analytics workspace for headcount, retention and skills.",
                    end_date=(today + timedelta(days=82)).isoformat()),
        ]
        db.add_all(projects)
        db.flush()
        for project, codes in zip(projects, (["PH-2048", "EMP002"], ["EMP005"], ["EMP003", "EMP004"])):
            for code in codes:
                db.add(EmployeeProject(project_id=project.id, employee_id=by_code[code].id))
        db.add_all([
            ProjectRequirement(project_id=projects[0].id, required_skill_id=skills["Product Design"].id,
                               proficiency_level=3, is_mandatory=True),
            ProjectRequirement(project_id=projects[1].id, required_skill_id=skills["Data Analysis"].id,
                               proficiency_level=3, is_mandatory=True),
            ProjectRequirement(project_id=projects[2].id, required_skill_id=skills["Python"].id,
                               proficiency_level=3, min_experience_years=2, is_mandatory=True),
        ])
        db.add(WorkExperience(
            employee_id=by_code["EMP002"].id, company_name="Acme Software", designation="Junior Developer",
            start_date="2019-06-01", end_date="2021-02-28", description="Web application development",
        ))
        db.add(Certification(
            employee_id=by_code["EMP003"].id, name="AWS Certified Solutions Architect",
            issuing_organization="Amazon Web Services", issue_date=f"{year - 1}-05-10",
        ))

        for title, content, priority, kind, days in [
            ("Annual Company Meeting", "Join us for the annual company meeting next week in the main conference room.",
             AnnouncementPriority.HIGH, AnnouncementCategory.EVENTS, 30),
            ("New Holiday Schedule", "The holiday schedule has been updated. Please check the holiday calendar for details.",
             AnnouncementPriority.MEDIUM, AnnouncementCategory.HR, 60),
            ("System Maintenance", "Scheduled maintenance this weekend from Saturday 10 PM to Sunday 6 AM.",
             AnnouncementPriority.URGENT, AnnouncementCategory.IMPORTANT, 14),
        ]:
            db.add(Announcement(
                title=title, content=content, priority=priority, category=kind,
                published_date=datetime.utcnow(), author_id=employees[0].id,
                expiry_date=datetime.utcnow() + timedelta(days=days),
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    print("Database seeding completed successfully!\n\nSample credentials:")
    for login, password, admin, *_ in PEOPLE:
        print(f"  {'Admin   ' if admin else 'Employee'}  User ID: {login:<16} Password: {password}")
    return True


if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    seed_database()
