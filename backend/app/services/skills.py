"""Skill, tool and experience helpers."""
from datetime import date
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    Employee, EmployeeSkill, EmployeeTool, ProjectRequirement, WorkExperience,
)

MANDATORY_WEIGHT = 2.0
OPTIONAL_WEIGHT = 1.0


def get_or_create_named(db: Session, model, name: str):
    """Catalogue entry (Skill or Tool) by name, ignoring case. The caller commits."""
    name = " ".join(name.split())
    item = db.query(model).filter(func.lower(model.name) == name.lower()).first()
    if item is None:
        item = model(name=name)
        db.add(item)
        db.flush()
    item.is_active = True
    return item


def set_named(db: Session, employee: Employee, model, link_model, names: list[str]) -> None:
    """Make the employee's links match the given names, keeping the levels of the ones that stay."""
    column = "skill_id" if link_model is EmployeeSkill else "tool_id"
    wanted = {
        get_or_create_named(db, model, name).id for name in names if name and name.strip()
    }
    current = db.query(link_model).filter(link_model.employee_id == employee.id).all()
    for link in current:
        if getattr(link, column) not in wanted:
            db.delete(link)
    for ident in wanted - {getattr(link, column) for link in current}:
        db.add(link_model(employee_id=employee.id, proficiency_level=3, **{column: ident}))


def parse_date(value) -> Optional[date]:
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def total_experience(employee: Employee, jobs: list[WorkExperience]) -> float:
    """Years of experience: time here, plus the larger of listed past jobs or the years HR recorded.

    Overlapping jobs are merged so the same months are not counted twice.
    """
    today = date.today()
    spans = []
    for job in jobs:
        start = parse_date(job.start_date)
        end = parse_date(job.end_date) or today
        end = min(end, employee.join_date)  # time after joining is already counted as tenure
        if start and start < end:
            spans.append((start, end))
    prior_days, reached = 0, None
    for start, end in sorted(spans):
        if reached is not None and start < reached:
            start = reached
        if end > start:
            prior_days += (end - start).days
            reached = end
    prior = max(prior_days / 365.25, employee.prior_experience_years or 0.0)
    tenure = max((today - employee.join_date).days, 0) / 365.25
    return round(prior + tenure, 2)


def experience_map(db: Session, employees: list[Employee]) -> dict[int, float]:
    jobs: dict[int, list[WorkExperience]] = {}
    for job in db.query(WorkExperience).filter(WorkExperience.employee_id.in_([e.id for e in employees])):
        jobs.setdefault(job.employee_id, []).append(job)
    return {e.id: total_experience(e, jobs.get(e.id, [])) for e in employees}


def score(
    requirements: list[ProjectRequirement],
    skills: dict[int, EmployeeSkill],
    tools: dict[int, EmployeeTool],
    experience: float,
) -> dict:
    """Match one employee against a project's requirements (0-100).

    Each requirement counts fully when the level and years are met and half when the skill is
    there but below them. Mandatory requirements weigh double.
    """
    earned = possible = 0.0
    matched_skills, matched_tools = [], []
    meets_mandatory = True
    for req in requirements:
        weight = MANDATORY_WEIGHT if req.is_mandatory else OPTIONAL_WEIGHT
        possible += weight
        if req.required_skill_id:
            link, label, found = skills.get(req.required_skill_id), req.required_skill, matched_skills
        else:
            link, label, found = tools.get(req.required_tool_id), req.required_tool, matched_tools
        full = False
        if link is not None:
            found.append(label.name)
            years = max(link.years_of_experience or 0.0, experience)
            full = (
                (link.proficiency_level or 1) >= (req.proficiency_level or 1)
                and years >= (req.min_experience_years or 0.0)
            )
            earned += weight if full else weight / 2
        if req.is_mandatory and link is None:
            meets_mandatory = False
    return {
        "match_score": round(earned / possible * 100, 1) if possible else 0.0,
        "meets_mandatory": meets_mandatory,
        "matched_skills": matched_skills,
        "matched_tools": matched_tools,
    }
