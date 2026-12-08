"""Define API schemas for academic plans and validation results."""

from typing import Literal

from pydantic import BaseModel, Field, ConfigDict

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

class PlanGenerationRequest(BaseModel):
    """Represent a request to generate an academic plan."""

    model_config = ConfigDict(str_strip_whitespace=True)

    plan_id: str = Field(min_length=1)
    student_id: str = Field(min_length=1)
    program_ids: list[str] = Field(min_length=1)

    start_year: int = Field(gt=0)
    start_semester: Literal["Fall", "Spring"]

    save: bool = False


class OptimizationPreferencesRequest(BaseModel):
    """Represent configurable academic plan optimization priorities."""

    early_graduation_weight: int = Field(default=4, ge=0, le=5)
    workload_balance_weight: int = Field(default=4, ge=0, le=5)
    unnecessary_courses_weight: int = Field(default=5, ge=0, le=5)
    unnecessary_credits_weight: int = Field(default=5, ge=0, le=5)
    heavy_workload_weight: int = Field(default=3, ge=0, le=5)
    graduation_date_weight: int = Field(default=2, ge=0, le=5)


class PlanOptimizationRequest(PlanGenerationRequest):
    """Represent a request to optimize an academic plan."""

    preferences: OptimizationPreferencesRequest = Field(
        default_factory=OptimizationPreferencesRequest
    )

    max_states: int = Field(
        default=100_000,
        gt=0,
        le=100_000
    )

class PlanGenerationResponse(BaseModel):
    """Represent the outcome of automatic plan generation."""

    plan: AcademicPlanResponse
    validation_result: ValidationResultResponse

    unscheduled_courses: list[str]

    is_complete: bool
    is_successful: bool


class PlanScoreResponse(BaseModel):
    """Represent individual and weighted optimization penalties."""

    early_graduation_penalty: float
    workload_balance_penalty: float
    unnecessary_courses_penalty: float
    unnecessary_credits_penalty: float
    heavy_workload_penalty: float
    graduation_date_penalty: float

    weighted_score: float


class PlanOptimizationResponse(BaseModel):
    """Represent the outcome of academic plan optimization."""

    plan: AcademicPlanResponse | None
    score: PlanScoreResponse | None
    validation_result: ValidationResultResponse | None

    states_explored: int
    valid_plans_found: int

    search_completed: bool
    is_successful: bool
    is_optimal: bool

    cache_hits: int
    cache_misses: int
    cache_hit_rate: float

class PlanComparisonRequest(PlanOptimizationRequest):
    """Request configuration for comparing planning algorithms.

    Both algorithms use the same student, degree programs,
    starting semester, and optimization preferences.
    """

class PlanComparisonResponse(BaseModel):
    """Results of comparing greedy and optimized academic plans.

    Attributes:
        greedy_result: Result of greedy plan generation.
        greedy_score: Score of the greedy plan, if valid.
        optimized_result: Result of academic plan optimization.
        score_improvement: Percentage reduction in weighted score,
            if both plans are valid and the greedy score is positive.
    """

    greedy_result: PlanGenerationResponse
    greedy_score: PlanScoreResponse | None
    optimized_result: PlanOptimizationResponse
    score_improvement: float | None