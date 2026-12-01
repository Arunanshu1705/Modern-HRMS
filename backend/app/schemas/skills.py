from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
import datetime as dt
from typing import Literal, Optional
from datetime import datetime


ProjectStatus = Literal["Planning", "Active", "Pending", "Completed"]


class SkillBase(BaseModel):
    """Base skill schema."""
    name: str = Field(..., min_length=1, max_length=100)
    category: Optional[str] = None
    description: Optional[str] = None


class SkillCreate(SkillBase):
    """Schema for creating skill."""
    pass


class SkillResponse(SkillBase):
    """Schema for skill response."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EmployeeSkillBase(BaseModel):
    """Base employee skill schema."""
    skill_id: int
    proficiency_level: int = Field(default=1, ge=1, le=5)
    years_of_experience: float = Field(default=0.0, ge=0)


class EmployeeSkillCreate(EmployeeSkillBase):
    """Schema for creating employee skill."""
    pass


class EmployeeSkillUpdate(BaseModel):
    """Schema for updating employee skill."""
    proficiency_level: Optional[int] = Field(None, ge=1, le=5)
    years_of_experience: Optional[float] = Field(None, ge=0)


class EmployeeSkillResponse(EmployeeSkillBase):
    """Schema for employee skill response."""
    id: int
    employee_id: int
    skill_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class NamedSkillCreate(BaseModel):
    """Add a skill or tool by name; unknown names are added to the catalogue."""
    name: str = Field(..., min_length=1, max_length=100)
    proficiency_level: int = Field(default=3, ge=1, le=5)
    years_of_experience: float = Field(default=0.0, ge=0, le=60)


class ProfileUpdate(BaseModel):
    """HR edit of an employee's skill and tool names."""
    skills: Optional[list[str]] = None
    tools: Optional[list[str]] = None


class CvSearchRequest(BaseModel):
    """Describe the person you need in your own words."""
    query: str = Field(..., min_length=3, max_length=500)
    limit: int = Field(default=10, ge=1, le=50)

    @field_validator("query")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 3:
            raise ValueError("Describe what you are looking for")
        return value


class CvSearchResult(BaseModel):
    employee_id: int
    employee_name: str
    employee_code: str
    designation: Optional[str] = None
    department_name: Optional[str] = None
    similarity: float  # cosine similarity of the best CV entry, 0-100
    matched_on: list[str]


class StaffingProfile(BaseModel):
    employee_id: int
    employee_name: str
    skills: list[str]
    tools: list[str]
    total_experience: float


class ProjectMember(BaseModel):
    employee_id: int
    employee_name: str


class ToolBase(BaseModel):
    """Base tool schema."""
    name: str = Field(..., min_length=1, max_length=100)
    category: Optional[str] = None
    description: Optional[str] = None


class ToolCreate(ToolBase):
    """Schema for creating tool."""
    pass


class ToolResponse(ToolBase):
    """Schema for tool response."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EmployeeToolBase(BaseModel):
    """Base employee tool schema."""
    tool_id: int
    proficiency_level: int = Field(default=1, ge=1, le=5)
    years_of_experience: float = Field(default=0.0, ge=0)


class EmployeeToolCreate(EmployeeToolBase):
    """Schema for creating employee tool."""
    pass


class EmployeeToolUpdate(BaseModel):
    """Schema for updating employee tool."""
    proficiency_level: Optional[int] = Field(None, ge=1, le=5)
    years_of_experience: Optional[float] = Field(None, ge=0)


class EmployeeToolResponse(EmployeeToolBase):
    """Schema for employee tool response."""
    id: int
    employee_id: int
    tool_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ProjectBase(BaseModel):
    """Base project schema."""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    client: Optional[str] = None
    technology_stack: Optional[str] = None
    status: ProjectStatus = "Planning"
    progress: int = Field(default=0, ge=0, le=100)


class ProjectCreate(ProjectBase):
    """Schema for creating project."""
    start_date: Optional[dt.date] = None
    end_date: Optional[dt.date] = None


class ProjectUpdate(BaseModel):
    """Schema for updating project."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    end_date: Optional[dt.date] = None
    status: Optional[ProjectStatus] = None
    progress: Optional[int] = Field(None, ge=0, le=100)

    @model_validator(mode="after")
    def _no_null_required(self):
        for name in ("name", "status", "progress"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self


class ProjectResponse(ProjectBase):
    """Schema for project response."""
    id: int
    team: list[ProjectMember] = []
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EmployeeProjectBase(BaseModel):
    """Base employee project schema."""
    project_id: int
    role: Optional[str] = None
    responsibilities: Optional[str] = None


class EmployeeProjectCreate(EmployeeProjectBase):
    """Schema for creating employee project."""
    pass


class EmployeeProjectResponse(EmployeeProjectBase):
    """Schema for employee project response."""
    id: int
    employee_id: int
    project_name: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class WorkExperienceBase(BaseModel):
    """Base work experience schema."""
    company_name: str = Field(..., min_length=1, max_length=200)
    designation: str = Field(..., min_length=1, max_length=100)
    start_date: str = Field(..., min_length=1)
    end_date: Optional[str] = None
    description: Optional[str] = None


class WorkExperienceCreate(WorkExperienceBase):
    """Schema for creating work experience."""
    start_date: dt.date
    end_date: Optional[dt.date] = None

    @model_validator(mode="after")
    def _check_dates(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be before the start date")
        return self


class WorkExperienceResponse(WorkExperienceBase):
    """Schema for work experience response."""
    id: int
    employee_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class CertificationBase(BaseModel):
    """Base certification schema."""
    name: str = Field(..., min_length=1, max_length=200)
    issuing_organization: str = Field(..., min_length=1, max_length=200)
    issue_date: Optional[str] = None
    expiry_date: Optional[str] = None
    credential_id: Optional[str] = None
    verification_url: Optional[str] = None


class CertificationCreate(CertificationBase):
    """Schema for creating certification."""
    issue_date: Optional[dt.date] = None
    expiry_date: Optional[dt.date] = None

    @model_validator(mode="after")
    def _check_dates(self):
        if self.issue_date and self.expiry_date and self.expiry_date < self.issue_date:
            raise ValueError("Expiry date cannot be before the issue date")
        return self


class CertificationResponse(CertificationBase):
    """Schema for certification response."""
    id: int
    employee_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ProjectRequirementBase(BaseModel):
    """Base project requirement schema."""
    project_id: int
    required_skill_id: Optional[int] = None
    required_tool_id: Optional[int] = None
    min_experience_years: float = Field(default=0.0, ge=0)
    proficiency_level: int = Field(default=1, ge=1, le=5)
    is_mandatory: bool = False


class ProjectRequirementCreate(ProjectRequirementBase):
    """Schema for creating project requirement."""

    @model_validator(mode="after")
    def _needs_target(self):
        if (self.required_skill_id is None) == (self.required_tool_id is None):
            raise ValueError("Give exactly one of required_skill_id or required_tool_id")
        return self


class ProjectRequirementResponse(ProjectRequirementBase):
    """Schema for project requirement response."""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class EmployeeMatch(BaseModel):
    """Schema for employee matching result."""
    employee_id: int
    employee_name: str
    employee_code: str
    designation: Optional[str] = None
    department_name: Optional[str] = None
    match_score: float
    meets_mandatory: bool = True
    matched_skills: list[str]
    matched_tools: list[str]
    total_experience: float
