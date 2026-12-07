"""Define API schemas for course information."""

from pydantic import BaseModel, ConfigDict


class CourseResponse(BaseModel):
    """Represent course information returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    course_id: str
    name: str
    credits: float
    prerequisites: list[str]
    requirements: list[str]
    offered_semesters: list[str]