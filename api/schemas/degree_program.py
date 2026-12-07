"""Define API schemas for degree programs and requirements."""

from typing import Literal

from pydantic import BaseModel


class DegreeRequirementResponse(BaseModel):
    """Represent a degree requirement returned by the API."""

    requirement_id: str
    name: str
    description: str

    requirement_type: Literal[
        "REQUIRED",
        "ELECTIVE",
        "CREDIT"
    ]

    course_ids: list[str]
    min_courses: int | None = None
    min_credits: float | None = None


class DegreeProgramResponse(BaseModel):
    """Represent a degree program and its requirements."""

    program_id: str
    name: str
    program_type: str
    description: str
    requirements: list[DegreeRequirementResponse]