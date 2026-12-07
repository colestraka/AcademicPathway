"""Define request and response schemas for student information."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StudentBase(BaseModel):
    """Define shared student information."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        allow_inf_nan=False
    )

    name: str = Field(min_length=1)

    majors: list[str] = Field(default_factory=list)
    minors: list[str] = Field(default_factory=list)
    completed_courses: set[str] = Field(default_factory=set)

    graduation_year: int = Field(gt=0)
    graduation_semester: Literal["Fall", "Spring"]

    min_credits_per_semester: float = Field(ge=0)
    max_credits_per_semester: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_credit_limits(self) -> Self:
        """Ensure minimum credits do not exceed maximum credits.

        Returns:
            Validated student schema.

        Raises:
            ValueError: If the credit limits are inconsistent.
        """
        if self.min_credits_per_semester > self.max_credits_per_semester:
            raise ValueError(
                "Minimum credits cannot exceed maximum credits."
            )

        return self


class StudentCreate(StudentBase):
    """Represent a request to create a student."""

    student_id: str = Field(min_length=1)


class StudentUpdate(StudentBase):
    """Represent a request to update an existing student."""


class StudentResponse(StudentBase):
    """Represent student information returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    student_id: str