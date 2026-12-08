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

from api.schemas.academic_plan import (
    PlanGenerationResponse,
    PlanOptimizationResponse,
    PlanScoreResponse
)

from models.plan_generation_result import PlanGenerationResult
from models.optimization_result import OptimizationResult
from models.optimization_preferences import OptimizationPreferences
from models.plan_score import PlanScore

from models.plan_comparison_result import PlanComparisonResult
from api.schemas.academic_plan import PlanComparisonResponse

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

def serialize_generation_result(
    result: PlanGenerationResult
) -> PlanGenerationResponse:
    """Convert a generation result into an API response.

    Args:
        result: Result produced by the greedy planning algorithm.

    Returns:
        Serialized generation result.
    """
    return PlanGenerationResponse(
        plan=serialize_plan(result.plan),
        validation_result=serialize_validation_result(
            result.validation_result
        ),
        unscheduled_courses=sorted(result.unscheduled_courses),
        is_complete=result.is_complete,
        is_successful=result.is_successful
    )


def serialize_plan_score(
    score: PlanScore,
    preferences: OptimizationPreferences
) -> PlanScoreResponse:
    """Convert an optimization score into an API response.

    Args:
        score: Individual optimization penalties.
        preferences: Weights used to evaluate the plan.

    Returns:
        Serialized score containing all penalties and the weighted score.
    """
    return PlanScoreResponse(
        early_graduation_penalty=score.early_graduation_penalty,
        workload_balance_penalty=score.workload_balance_penalty,
        unnecessary_courses_penalty=score.unnecessary_courses_penalty,
        unnecessary_credits_penalty=score.unnecessary_credits_penalty,
        heavy_workload_penalty=score.heavy_workload_penalty,
        graduation_date_penalty=score.graduation_date_penalty,
        weighted_score=score.calculate_weighted_score(preferences)
    )


def serialize_optimization_result(
    result: OptimizationResult,
    preferences: OptimizationPreferences
) -> PlanOptimizationResponse:
    """Convert an optimization result into an API response.

    Args:
        result: Result produced by the plan optimizer.
        preferences: Optimization weights used during the search.

    Returns:
        Serialized optimization result and search statistics.
    """
    return PlanOptimizationResponse(
        plan=(
            serialize_plan(result.plan)
            if result.plan is not None
            else None
        ),
        score=(
            serialize_plan_score(result.score, preferences)
            if result.score is not None
            else None
        ),
        validation_result=(
            serialize_validation_result(result.validation_result)
            if result.validation_result is not None
            else None
        ),
        states_explored=result.states_explored,
        valid_plans_found=result.valid_plans_found,
        search_completed=result.search_completed,
        is_successful=result.is_successful,
        is_optimal=result.is_optimal,
        cache_hits=result.cache_hits,
        cache_misses=result.cache_misses,
        cache_hit_rate=result.cache_hit_rate
    )

def serialize_comparison_result(
    result: PlanComparisonResult
) -> PlanComparisonResponse:
    """Convert a comparison result into an API response.

    Args:
        result: Academic plan comparison result.

    Returns:
        Serialized comparison containing both planning results,
        their scores, and percentage improvement.
    """
    greedy_score = None

    if result.greedy_score is not None:
        greedy_score = serialize_plan_score(
            result.greedy_score,
            result.preferences
        )

    return PlanComparisonResponse(
        greedy_result=serialize_generation_result(
            result.greedy_result
        ),
        greedy_score=greedy_score,
        optimized_result=serialize_optimization_result(
            result.optimized_result,
            result.preferences
        ),
        score_improvement=result.score_improvement
    )