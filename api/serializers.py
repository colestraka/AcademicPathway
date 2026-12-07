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

from api.schemas.academic_plan import (
    AcademicPlanResponse,
    SemesterPlanResponse,
    ValidationIssueResponse,
    ValidationResultResponse
)

from api.schemas.course import CourseResponse

from models.academic_plan import AcademicPlan
from models.semester_plan import SemesterPlan
from models.validation_result import ValidationResult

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

def serialize_semester(
    semester: SemesterPlan
) -> SemesterPlanResponse:
    """Convert a semester plan into an API response.

    Args:
        semester: Semester plan to serialize.

    Returns:
        Serialized semester containing courses and credit information.
    """
    return SemesterPlanResponse(
        year=semester.year,
        semester=semester.semester,
        min_credits=semester.min_credits,
        max_credits=semester.max_credits,
        total_credits=semester.get_total_credits(),
        courses=[
            CourseResponse.model_validate(course)
            for course in semester.get_all_courses()
        ]
    )

def serialize_plan(
    plan: AcademicPlan
) -> AcademicPlanResponse:
    """Convert an academic plan into an API response.

    Args:
        plan: Academic plan to serialize.

    Returns:
        Serialized academic plan containing all semesters.
    """
    return AcademicPlanResponse(
        plan_id=plan.plan_id,
        student_id=plan.student_id,
        semester_count=plan.get_semester_count(),
        total_credits=plan.get_total_credits(),
        semesters=[
            serialize_semester(semester)
            for semester in plan.get_all_semesters()
        ]
    )

def serialize_validation_result(
    result: ValidationResult
) -> ValidationResultResponse:
    """Convert a validation result into an API response.

    Args:
        result: Academic plan validation result.

    Returns:
        Serialized validation status and associated issues.
    """
    return ValidationResultResponse(
        is_valid=result.is_valid,
        issue_count=result.get_issue_count(),
        issues=[
            ValidationIssueResponse(
                issue_type=issue.issue_type.name,
                message=issue.message,
                course_id=issue.course_id,
                year=issue.year,
                semester=issue.semester,
                requirement_id=issue.requirement_id,
                program_id=issue.program_id
            )
            for issue in result.get_all_issues()
        ]
    )