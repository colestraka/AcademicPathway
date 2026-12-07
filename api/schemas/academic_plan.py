"""Define API schemas for academic plans and validation results."""

from typing import Literal

from pydantic import BaseModel, Field

from api.schemas.course import CourseResponse


class SemesterPlanResponse(BaseModel):
    """Represent a single semester within an academic plan."""

    year: int
    semester: str
    min_credits: float
    max_credits: float
    total_credits: float
    courses: list[CourseResponse]


class AcademicPlanResponse(BaseModel):
    """Represent a complete academic plan."""

    plan_id: str
    student_id: str
    semester_count: int
    total_credits: float
    semesters: list[SemesterPlanResponse]


class ValidationIssueResponse(BaseModel):
    """Represent an individual academic plan validation issue."""

    issue_type: str
    message: str

    course_id: str | None = None
    year: int | None = None
    semester: str | None = None
    requirement_id: str | None = None
    program_id: str | None = None


class ValidationResultResponse(BaseModel):
    """Represent the outcome of academic plan validation."""

    is_valid: bool
    issue_count: int
    issues: list[ValidationIssueResponse]


class PlanValidationRequest(BaseModel):
    """Represent a request to validate an academic plan."""

    program_ids: list[str] = Field(min_length=1)