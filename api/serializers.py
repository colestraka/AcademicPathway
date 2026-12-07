"""Convert academic domain objects into API response schemas."""

from api.schemas.degree_program import (
    DegreeProgramResponse,
    DegreeRequirementResponse
)

from models.degree_program import DegreeProgram

from models.degree_requirement import (
    DegreeRequirement,
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)


def serialize_requirement(
    requirement: DegreeRequirement
) -> DegreeRequirementResponse:
    """Convert a degree requirement into an API response.

    Args:
        requirement: Domain requirement to serialize.

    Returns:
        Serialized degree requirement.

    Raises:
        TypeError: If the requirement type is unsupported.
    """
    common_fields = {
        "requirement_id": requirement.requirement_id,
        "name": requirement.name,
        "description": requirement.description
    }

    if isinstance(requirement, RequiredCourseRequirement):
        return DegreeRequirementResponse(
            **common_fields,
            requirement_type="REQUIRED",
            course_ids=sorted(requirement.required_courses)
        )

    if isinstance(requirement, ElectiveRequirement):
        return DegreeRequirementResponse(
            **common_fields,
            requirement_type="ELECTIVE",
            course_ids=sorted(requirement.eligible_courses),
            min_courses=requirement.min_courses
        )

    if isinstance(requirement, CreditRequirement):
        return DegreeRequirementResponse(
            **common_fields,
            requirement_type="CREDIT",
            course_ids=sorted(requirement.eligible_courses),
            min_credits=requirement.min_credits
        )

    raise TypeError(
        f"Unsupported requirement type: {type(requirement).__name__}"
    )


def serialize_program(
    program: DegreeProgram
) -> DegreeProgramResponse:
    """Convert a degree program into an API response.

    Args:
        program: Domain degree program to serialize.

    Returns:
        Serialized program containing all degree requirements.
    """
    return DegreeProgramResponse(
        program_id=program.program_id,
        name=program.name,
        program_type=program.program_type.value,
        description=program.description,
        requirements=[
            serialize_requirement(requirement)
            for requirement in program.get_all_requirements()
        ]
    )