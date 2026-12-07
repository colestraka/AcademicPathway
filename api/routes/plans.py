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