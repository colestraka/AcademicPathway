"""Provide API endpoints for academic plan management."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from api.dependencies import get_planning_service

from api.schemas.academic_plan import (
    AcademicPlanResponse,
    PlanValidationRequest,
    ValidationResultResponse
)

from api.serializers import (
    serialize_plan,
    serialize_validation_result
)

from services.academic_planning_service import AcademicPlanningService

import sqlite3

from api.schemas.academic_plan import (
    PlanGenerationRequest,
    PlanGenerationResponse,
    PlanOptimizationRequest,
    PlanOptimizationResponse
)

from api.serializers import (
    serialize_generation_result,
    serialize_optimization_result
)

from models.optimization_preferences import OptimizationPreferences

from api.schemas.academic_plan import (
    PlanComparisonRequest,
    PlanComparisonResponse
)

from api.serializers import serialize_comparison_result

router = APIRouter(
    prefix="/plans",
    tags=["Academic Plans"]
)


PlanningService = Annotated[
    AcademicPlanningService,
    Depends(get_planning_service)
]

@router.get("/{plan_id}", response_model=AcademicPlanResponse)
def get_plan(
    plan_id: str,
    service: PlanningService
) -> AcademicPlanResponse:
    """Retrieve a saved academic plan.

    Args:
        plan_id: Unique academic plan identifier.
        service: Injected academic planning service.

    Returns:
        Requested academic plan.

    Raises:
        HTTPException: If the academic plan does not exist.
    """
    plan = service.plan_repository.get_plan(plan_id)

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail=f"Academic plan not found: {plan_id}"
        )

    return serialize_plan(plan)

@router.delete("/{plan_id}", status_code=204)
def delete_plan(
    plan_id: str,
    service: PlanningService
) -> Response:
    """Delete a saved academic plan.

    Args:
        plan_id: Unique academic plan identifier.
        service: Injected academic planning service.

    Returns:
        Empty successful HTTP response.

    Raises:
        HTTPException: If the academic plan does not exist.
    """
    removed = service.plan_repository.remove_plan(plan_id)

    if not removed:
        raise HTTPException(
            status_code=404,
            detail=f"Academic plan not found: {plan_id}"
        )

    return Response(status_code=204)

@router.post(
    "/{plan_id}/validate",
    response_model=ValidationResultResponse
)
def validate_plan(
    plan_id: str,
    request: PlanValidationRequest,
    service: PlanningService
) -> ValidationResultResponse:
    """Validate a saved academic plan against degree requirements.

    Args:
        plan_id: Unique academic plan identifier.
        request: Degree programs to validate against.
        service: Injected academic planning service.

    Returns:
        Validation status and any detected issues.

    Raises:
        HTTPException: If a requested resource is missing
            or the validation request is invalid.
    """
    plan = service.plan_repository.get_plan(plan_id)

    if plan is None:
        raise HTTPException(
            status_code=404,
            detail=f"Academic plan not found: {plan_id}"
        )

    for program_id in request.program_ids:
        if service.program_repository.get_program(program_id) is None:
            raise HTTPException(
                status_code=404,
                detail=f"Degree program not found: {program_id}"
            )

    try:
        result = service.validate_plan(
            plan_id=plan_id,
            program_ids=request.program_ids
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    return serialize_validation_result(result)

def _validate_planning_request(
    request: PlanGenerationRequest,
    service: PlanningService
) -> None:
    """Validate resources required for academic planning.

    Args:
        request: Academic planning request.
        service: Academic planning service.

    Raises:
        HTTPException: If resources are missing or the request
            conflicts with existing data.
    """
    student = service.student_repository.get_student(
        request.student_id
    )

    if student is None:
        raise HTTPException(
            status_code=404,
            detail=f"Student not found: {request.student_id}"
        )

    if len(set(request.program_ids)) != len(request.program_ids):
        raise HTTPException(
            status_code=422,
            detail="Duplicate degree program identifiers."
        )

    for program_id in request.program_ids:
        if service.program_repository.get_program(program_id) is None:
            raise HTTPException(
                status_code=404,
                detail=f"Degree program not found: {program_id}"
            )

    if request.save:
        existing_plan = service.plan_repository.get_plan(
            request.plan_id
        )

        if existing_plan is not None:
            raise HTTPException(
                status_code=409,
                detail=f"Academic plan already exists: {request.plan_id}"
            )

    # Limit the planning horizon to prevent excessively large requests.
    semester_order = {"Spring": 0, "Fall": 1}

    start_index = (
        request.start_year * 2
        + semester_order[request.start_semester]
    )

    end_index = (
        student.graduation_year * 2
        + semester_order[student.graduation_semester]
    )

    semester_count = end_index - start_index + 1

    if not 1 <= semester_count <= 20:
        raise HTTPException(
            status_code=422,
            detail="Planning horizon must contain 1 to 20 semesters."
        )

@router.post(
    "/generate",
    response_model=PlanGenerationResponse
)
def generate_plan(
    request: PlanGenerationRequest,
    service: PlanningService
) -> PlanGenerationResponse:
    """Generate an academic plan using the greedy algorithm.

    Args:
        request: Academic plan generation parameters.
        service: Injected academic planning service.

    Returns:
        Generated academic plan and validation results.

    Raises:
        HTTPException: If the planning request is invalid
            or conflicts with existing records.
    """
    _validate_planning_request(request, service)

    try:
        result = service.generate_plan(
            plan_id=request.plan_id,
            student_id=request.student_id,
            program_ids=request.program_ids,
            start_year=request.start_year,
            start_semester=request.start_semester,
            save=request.save
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Academic plan conflicts with existing records."
        ) from error

    return serialize_generation_result(result)

@router.post(
    "/optimize",
    response_model=PlanOptimizationResponse
)
def optimize_plan(
    request: PlanOptimizationRequest,
    service: PlanningService
) -> PlanOptimizationResponse:
    """Generate an optimized academic plan.

    Args:
        request: Planning parameters and optimization preferences.
        service: Injected academic planning service.

    Returns:
        Optimized plan, scores, and search statistics.

    Raises:
        HTTPException: If the request is invalid or exceeds
            the supported optimization limits.
    """
    _validate_planning_request(request, service)

    # The current optimizer eagerly generates semester combinations.
    # Restrict catalog size until lazy enumeration is implemented.
    catalog = service.load_catalog()

    if len(catalog.get_all_courses()) > 16:
        raise HTTPException(
            status_code=422,
            detail=(
                "Optimization currently supports catalogs "
                "containing at most 16 courses."
            )
        )

    try:
        preferences = OptimizationPreferences(
            **request.preferences.model_dump()
        )

        result = service.optimize_plan(
            plan_id=request.plan_id,
            student_id=request.student_id,
            program_ids=request.program_ids,
            start_year=request.start_year,
            start_semester=request.start_semester,
            preferences=preferences,
            max_states=request.max_states,
            save=request.save
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Academic plan conflicts with existing records."
        ) from error

    return serialize_optimization_result(
        result,
        preferences
    )

@router.post(
    "/compare",
    response_model=PlanComparisonResponse
)
def compare_plans(
    request: PlanComparisonRequest,
    service: PlanningService
) -> PlanComparisonResponse:
    """Compare greedy and optimized academic planning algorithms.

    Args:
        request: Shared planning parameters and optimization
            preferences.
        service: Injected academic planning service.

    Returns:
        Both planning results, weighted scores, and percentage
        score improvement.

    Raises:
        HTTPException: If the request is invalid or exceeds
            the supported optimization limits.
    """
    # Comparisons are read-only and do not save academic plans.
    if request.save:
        raise HTTPException(
            status_code=422,
            detail="Plan comparisons do not support automatic saving."
        )

    _validate_planning_request(request, service)

    # Apply the same catalog restriction as the optimizer.
    catalog = service.load_catalog()

    if len(catalog.get_all_courses()) > 16:
        raise HTTPException(
            status_code=422,
            detail=(
                "Optimization currently supports catalogs "
                "containing at most 16 courses."
            )
        )

    try:
        preferences = OptimizationPreferences(
            **request.preferences.model_dump()
        )

        result = service.compare_plans(
            plan_id=request.plan_id,
            student_id=request.student_id,
            program_ids=request.program_ids,
            start_year=request.start_year,
            start_semester=request.start_semester,
            preferences=preferences,
            max_states=request.max_states
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    return serialize_comparison_result(result)