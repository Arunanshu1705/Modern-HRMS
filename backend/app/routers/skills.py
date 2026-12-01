from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.dependencies import (
    apply_changes, get_current_admin, get_current_employee, get_current_user, get_or_404,
)
from app.database.database import get_db
from app.models import (
    Certification, Employee, EmployeeProject, EmployeeSkill, EmployeeTool, Project,
    ProjectRequirement, Skill, Tool, WorkExperience,
)
from app.schemas.skills import (
    CertificationCreate, CertificationResponse, CvSearchRequest, CvSearchResult, EmployeeMatch, EmployeeProjectCreate,
    EmployeeProjectResponse, EmployeeSkillCreate, EmployeeSkillResponse, EmployeeSkillUpdate,
    EmployeeToolCreate, EmployeeToolResponse, EmployeeToolUpdate, NamedSkillCreate, ProfileUpdate,
    ProjectCreate, ProjectMember, ProjectRequirementCreate, ProjectRequirementResponse, ProjectResponse,
    ProjectUpdate, SkillCreate, SkillResponse, StaffingProfile, ToolCreate, ToolResponse,
    WorkExperienceCreate, WorkExperienceResponse,
)
from app.services import cv_search
from app.services import skills as svc
from app.services.attendance import active_employees

router = APIRouter()


def _bad_request(detail: str):
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def _not_found(label: str):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{label} not found")


def _create_catalogue_item(db: Session, model, data, label: str):
    if db.query(model).filter(func.lower(model.name) == data.name.strip().lower()).first():
        _bad_request(f"{label} already exists")
    item = model(**{**data.model_dump(), "name": data.name.strip()})
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def _list_catalogue(db: Session, model, category: Optional[str]):
    query = db.query(model).filter(model.is_active.is_(True))
    if category:
        query = query.filter(model.category == category)
    return query.order_by(model.name).all()


# ---- Skill and tool catalogue ----
@router.post("/skills", response_model=SkillResponse)
def create_skill(
    skill: SkillCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create a new skill (admin only)."""
    return _create_catalogue_item(db, Skill, skill, "Skill")


@router.get("/skills", response_model=List[SkillResponse])
def get_skills(
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get all skills."""
    return _list_catalogue(db, Skill, category)


@router.post("/tools", response_model=ToolResponse)
def create_tool(
    tool: ToolCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create a new tool (admin only)."""
    return _create_catalogue_item(db, Tool, tool, "Tool")


@router.get("/tools", response_model=List[ToolResponse])
def get_tools(
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get all tools."""
    return _list_catalogue(db, Tool, category)


# ---- My skills ----
def _skill_out(link: EmployeeSkill) -> EmployeeSkillResponse:
    item = EmployeeSkillResponse.model_validate(link)
    item.skill_name = link.skill.name if link.skill else None
    return item


def _tool_out(link: EmployeeTool) -> EmployeeToolResponse:
    item = EmployeeToolResponse.model_validate(link)
    item.tool_name = link.tool.name if link.tool else None
    return item


def _add_link(db: Session, link_model, employee: Employee, column: str, ident: int, label: str, **levels):
    """Attach a skill or tool to an employee, once."""
    if db.query(link_model).filter_by(employee_id=employee.id, **{column: ident}).first():
        _bad_request(f"Employee already has this {label}")
    link = link_model(employee_id=employee.id, **{column: ident}, **levels)
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


def _find_link(db: Session, link_model, employee: Employee, column: str, ident: int, label: str):
    link = db.query(link_model).filter_by(employee_id=employee.id, **{column: ident}).first()
    if link is None:
        _not_found(f"Employee {label}")
    return link


def _levels(data) -> dict:
    return {
        "proficiency_level": data.proficiency_level,
        "years_of_experience": data.years_of_experience,
    }


def _update_link(db: Session, link, data):
    apply_changes(link, {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None})
    db.commit()
    db.refresh(link)
    return link


@router.post("/employee-skills", response_model=EmployeeSkillResponse)
def create_employee_skill(
    data: EmployeeSkillCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add a skill to employee's profile."""
    get_or_404(db, Skill, data.skill_id, "Skill")
    return _skill_out(_add_link(db, EmployeeSkill, employee, "skill_id", data.skill_id, "skill", **_levels(data)))


@router.post("/employee-skills/by-name", response_model=EmployeeSkillResponse)
def create_employee_skill_by_name(
    data: NamedSkillCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add a skill by name, adding it to the catalogue when it is new."""
    if not data.name.strip():
        _bad_request("Skill name is required")
    skill = svc.get_or_create_named(db, Skill, data.name)
    return _skill_out(_add_link(db, EmployeeSkill, employee, "skill_id", skill.id, "skill", **_levels(data)))


@router.get("/employee-skills/me", response_model=List[EmployeeSkillResponse])
def get_my_skills(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Get current employee's skills."""
    links = db.query(EmployeeSkill).filter(EmployeeSkill.employee_id == employee.id)
    return [_skill_out(link) for link in links.order_by(EmployeeSkill.id)]


@router.put("/employee-skills/{skill_id}", response_model=EmployeeSkillResponse)
def update_employee_skill(
    skill_id: int,
    data: EmployeeSkillUpdate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Update employee's skill."""
    link = _find_link(db, EmployeeSkill, employee, "skill_id", skill_id, "skill")
    return _skill_out(_update_link(db, link, data))


@router.delete("/employee-skills/{skill_id}")
def delete_employee_skill(
    skill_id: int,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Delete employee's skill."""
    db.delete(_find_link(db, EmployeeSkill, employee, "skill_id", skill_id, "skill"))
    db.commit()
    return {"message": "Skill deleted successfully"}


# ---- My tools ----
@router.post("/employee-tools", response_model=EmployeeToolResponse)
def create_employee_tool(
    data: EmployeeToolCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add a tool to employee's profile."""
    get_or_404(db, Tool, data.tool_id, "Tool")
    return _tool_out(_add_link(db, EmployeeTool, employee, "tool_id", data.tool_id, "tool", **_levels(data)))


@router.post("/employee-tools/by-name", response_model=EmployeeToolResponse)
def create_employee_tool_by_name(
    data: NamedSkillCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add a tool by name, adding it to the catalogue when it is new."""
    if not data.name.strip():
        _bad_request("Tool name is required")
    tool = svc.get_or_create_named(db, Tool, data.name)
    return _tool_out(_add_link(db, EmployeeTool, employee, "tool_id", tool.id, "tool", **_levels(data)))


@router.get("/employee-tools/me", response_model=List[EmployeeToolResponse])
def get_my_tools(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Get current employee's tools."""
    links = db.query(EmployeeTool).filter(EmployeeTool.employee_id == employee.id)
    return [_tool_out(link) for link in links.order_by(EmployeeTool.id)]


@router.put("/employee-tools/{tool_id}", response_model=EmployeeToolResponse)
def update_employee_tool(
    tool_id: int,
    data: EmployeeToolUpdate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Update employee's tool."""
    link = _find_link(db, EmployeeTool, employee, "tool_id", tool_id, "tool")
    return _tool_out(_update_link(db, link, data))


@router.delete("/employee-tools/{tool_id}")
def delete_employee_tool(
    tool_id: int,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Delete employee's tool."""
    db.delete(_find_link(db, EmployeeTool, employee, "tool_id", tool_id, "tool"))
    db.commit()
    return {"message": "Tool deleted successfully"}


# ---- Projects ----
def _project_out(project: Project) -> ProjectResponse:
    item = ProjectResponse.model_validate(project)
    item.team = [
        ProjectMember(
            employee_id=m.employee_id,
            employee_name=f"{m.employee.first_name} {m.employee.last_name}",
        )
        for m in project.employee_projects
        if m.employee.is_active
    ]
    return item


def _iso_dates(values: dict, *names: str) -> dict:
    """Date columns on these tables are text; store them as ISO strings."""
    return {k: (v.isoformat() if k in names and v is not None else v) for k, v in values.items()}


def _check_project_name(db: Session, name: str, ignore_id: Optional[int] = None) -> None:
    query = db.query(Project).filter(
        func.lower(Project.name) == name.strip().lower(), Project.is_active.is_(True)
    )
    if ignore_id is not None:
        query = query.filter(Project.id != ignore_id)
    if query.first():
        _bad_request("A project with this name already exists")


@router.post("/projects", response_model=ProjectResponse)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create a new project (admin only)."""
    _check_project_name(db, project.name)
    new_project = Project(**_iso_dates(project.model_dump(), "start_date", "end_date"))
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return _project_out(new_project)


@router.get("/projects", response_model=List[ProjectResponse])
def get_projects(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)
):
    """Get all projects with their teams."""
    projects = (
        db.query(Project)
        .options(selectinload(Project.employee_projects).joinedload(EmployeeProject.employee))
        .filter(Project.is_active.is_(True))
        .order_by(Project.id)
    )
    return [_project_out(p) for p in projects]


@router.put("/projects/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Update a project (admin only)."""
    project = get_or_404(db, Project, project_id, "Project")
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes:
        _check_project_name(db, changes["name"], project_id)
    apply_changes(project, _iso_dates(changes, "end_date"))
    db.commit()
    db.refresh(project)
    return _project_out(project)


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Archive a project (admin only)."""
    get_or_404(db, Project, project_id, "Project").is_active = False
    db.commit()
    return {"message": "Project deleted successfully"}


@router.put("/projects/{project_id}/members/{employee_id}", response_model=ProjectResponse)
def add_project_member(
    project_id: int,
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Put an employee on a project team (admin only)."""
    project = get_or_404(db, Project, project_id, "Project")
    if not get_or_404(db, Employee, employee_id, "Employee").is_active:
        _bad_request("This employee is no longer active")
    if not db.query(EmployeeProject).filter_by(project_id=project_id, employee_id=employee_id).first():
        db.add(EmployeeProject(project_id=project_id, employee_id=employee_id))
        db.commit()
    db.refresh(project)
    return _project_out(project)


@router.delete("/projects/{project_id}/members/{employee_id}", response_model=ProjectResponse)
def remove_project_member(
    project_id: int,
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Take an employee off a project team (admin only)."""
    project = get_or_404(db, Project, project_id, "Project")
    db.query(EmployeeProject).filter_by(project_id=project_id, employee_id=employee_id).delete()
    db.commit()
    db.refresh(project)
    return _project_out(project)


def _employee_project_out(link: EmployeeProject) -> EmployeeProjectResponse:
    item = EmployeeProjectResponse.model_validate(link)
    item.project_name = link.project.name if link.project else None
    return item


@router.post("/employee-projects", response_model=EmployeeProjectResponse)
def create_employee_project(
    data: EmployeeProjectCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add or describe your role on a project you are assigned to."""
    get_or_404(db, Project, data.project_id, "Project")
    link = db.query(EmployeeProject).filter_by(
        employee_id=employee.id, project_id=data.project_id
    ).first()
    if link is None:
        link = EmployeeProject(employee_id=employee.id, project_id=data.project_id)
        db.add(link)
    link.role, link.responsibilities = data.role, data.responsibilities
    db.commit()
    db.refresh(link)
    return _employee_project_out(link)


@router.get("/employee-projects/me", response_model=List[EmployeeProjectResponse])
def get_my_projects(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Get current employee's projects."""
    links = (
        db.query(EmployeeProject)
        .join(Project)
        .filter(EmployeeProject.employee_id == employee.id, Project.is_active.is_(True))
        .order_by(EmployeeProject.id)
    )
    return [_employee_project_out(link) for link in links]


# ---- Work experience and certifications ----
def _delete_own(db: Session, model, ident: int, employee: Employee, label: str) -> None:
    item = db.get(model, ident)
    if item is None or item.employee_id != employee.id:
        _not_found(label)
    db.delete(item)
    db.commit()


@router.post("/work-experience", response_model=WorkExperienceResponse)
def create_work_experience(
    data: WorkExperienceCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add work experience to employee's profile."""
    item = WorkExperience(
        employee_id=employee.id, **_iso_dates(data.model_dump(), "start_date", "end_date")
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/work-experience/me", response_model=List[WorkExperienceResponse])
def get_my_work_experience(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Get current employee's work experience."""
    items = db.query(WorkExperience).filter(WorkExperience.employee_id == employee.id)
    return items.order_by(WorkExperience.start_date.desc()).all()


@router.delete("/work-experience/{item_id}")
def delete_work_experience(
    item_id: int,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Delete one of your work experience entries."""
    _delete_own(db, WorkExperience, item_id, employee, "Work experience")
    return {"message": "Work experience deleted successfully"}


@router.post("/certifications", response_model=CertificationResponse)
def create_certification(
    data: CertificationCreate,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Add certification to employee's profile."""
    item = Certification(
        employee_id=employee.id, **_iso_dates(data.model_dump(), "issue_date", "expiry_date")
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/certifications/me", response_model=List[CertificationResponse])
def get_my_certifications(
    db: Session = Depends(get_db), employee: Employee = Depends(get_current_employee)
):
    """Get current employee's certifications."""
    items = db.query(Certification).filter(Certification.employee_id == employee.id)
    return items.order_by(Certification.issue_date.desc()).all()


@router.delete("/certifications/{item_id}")
def delete_certification(
    item_id: int,
    db: Session = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
):
    """Delete one of your certifications."""
    _delete_own(db, Certification, item_id, employee, "Certification")
    return {"message": "Certification deleted successfully"}


# ---- Staffing (admin) ----
def _links(db: Session, link_model, relation) -> dict[int, list]:
    out: dict[int, list] = {}
    for link in db.query(link_model).options(joinedload(relation)).order_by(link_model.id):
        out.setdefault(link.employee_id, []).append(link)
    return out


@router.get("/profiles", response_model=List[StaffingProfile])
def get_staffing_profiles(
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_admin)
):
    """Skills, tools and experience of every active employee (admin only)."""
    employees = active_employees(db)
    skills = _links(db, EmployeeSkill, EmployeeSkill.skill)
    tools = _links(db, EmployeeTool, EmployeeTool.tool)
    experience = svc.experience_map(db, employees)
    return [
        StaffingProfile(
            employee_id=e.id,
            employee_name=f"{e.first_name} {e.last_name}",
            skills=[link.skill.name for link in skills.get(e.id, [])],
            tools=[link.tool.name for link in tools.get(e.id, [])],
            total_experience=experience[e.id],
        )
        for e in employees
    ]


@router.put("/employees/{employee_id}/profile")
def update_staffing_profile(
    employee_id: int,
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Replace an employee's skill and tool lists (admin only)."""
    employee = get_or_404(db, Employee, employee_id, "Employee")
    for names, model, link_model in (
        (data.skills, Skill, EmployeeSkill), (data.tools, Tool, EmployeeTool)
    ):
        if names is not None:
            if any(len(n) > 100 for n in names):
                _bad_request("Skill and tool names are limited to 100 characters")
            svc.set_named(db, employee, model, link_model, names)
    db.commit()
    return {"message": "Profile updated"}


@router.get("/projects/{project_id}/requirements", response_model=List[ProjectRequirementResponse])
def get_project_requirements(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Requirements of a project (admin only)."""
    get_or_404(db, Project, project_id, "Project")
    return db.query(ProjectRequirement).filter_by(project_id=project_id).all()


@router.post("/project-requirements", response_model=ProjectRequirementResponse)
def create_project_requirement(
    requirement: ProjectRequirementCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Create project requirement (admin only)."""
    get_or_404(db, Project, requirement.project_id, "Project")
    if requirement.required_skill_id:
        get_or_404(db, Skill, requirement.required_skill_id, "Skill")
    if requirement.required_tool_id:
        get_or_404(db, Tool, requirement.required_tool_id, "Tool")
    new_requirement = ProjectRequirement(**requirement.model_dump())
    db.add(new_requirement)
    db.commit()
    db.refresh(new_requirement)
    return new_requirement


@router.delete("/project-requirements/{requirement_id}")
def delete_project_requirement(
    requirement_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Delete project requirement (admin only)."""
    db.delete(get_or_404(db, ProjectRequirement, requirement_id, "Project requirement"))
    db.commit()
    return {"message": "Project requirement deleted successfully"}


@router.post("/employees/search", response_model=List[CvSearchResult])
def search_employees_by_description(
    data: CvSearchRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Find employees by meaning, e.g. "someone who can build mobile apps" (admin only)."""
    employees = {e.id: e for e in active_employees(db)}
    try:
        hits = cv_search.search(db, list(employees.values()), data.query, data.limit)
    except cv_search.SearchUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return [
        CvSearchResult(
            **hit,
            employee_name=f"{employees[hit['employee_id']].first_name} {employees[hit['employee_id']].last_name}",
            employee_code=employees[hit["employee_id"]].employee_code,
            designation=employees[hit["employee_id"]].designation,
            department_name=(
                employees[hit["employee_id"]].department.name
                if employees[hit["employee_id"]].department else None
            ),
        )
        for hit in hits
    ]


@router.post("/employees/match", response_model=List[EmployeeMatch])
def match_employees(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_admin),
):
    """Match employees to project requirements, best first (admin only)."""
    requirements = (
        db.query(ProjectRequirement)
        .options(
            joinedload(ProjectRequirement.required_skill),
            joinedload(ProjectRequirement.required_tool),
        )
        .filter(ProjectRequirement.project_id == project_id)
        .all()
    )
    if not requirements:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No requirements found for this project",
        )
    employees = active_employees(db)
    skills = _links(db, EmployeeSkill, EmployeeSkill.skill)
    tools = _links(db, EmployeeTool, EmployeeTool.tool)
    experience = svc.experience_map(db, employees)
    matches = [
        EmployeeMatch(
            employee_id=e.id,
            employee_name=f"{e.first_name} {e.last_name}",
            employee_code=e.employee_code,
            designation=e.designation,
            department_name=e.department.name if e.department else None,
            total_experience=experience[e.id],
            **svc.score(
                requirements,
                {link.skill_id: link for link in skills.get(e.id, [])},
                {link.tool_id: link for link in tools.get(e.id, [])},
                experience[e.id],
            ),
        )
        for e in employees
    ]
    matches.sort(key=lambda m: (m.meets_mandatory, m.match_score, m.total_experience), reverse=True)
    return matches
