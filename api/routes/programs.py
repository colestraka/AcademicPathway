"""Provide API endpoints for academic degree programs."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_planning_service
from api.schemas.degree_program import DegreeProgramResponse
from api.serializers import serialize_program
from services.academic_planning_service import AcademicPlanningService


router = APIRouter(
    prefix="/programs",
    tags=["Degree Programs"]
)


@router.get("", response_model=list[DegreeProgramResponse])
def get_programs(
    service: Annotated[
        AcademicPlanningService,
        Depends(get_planning_service)
    ]
) -> list[DegreeProgramResponse]:
    """Retrieve all stored degree programs.

    Args:
        service: Injected academic planning service.

    Returns:
        Available degree programs and their requirements.
    """
    programs = service.program_repository.get_all_programs()

    return [
        serialize_program(program)
        for program in programs
    ]


@router.get("/{program_id}", response_model=DegreeProgramResponse)
def get_program(
    program_id: str,
    service: Annotated[
        AcademicPlanningService,
        Depends(get_planning_service)
    ]
) -> DegreeProgramResponse:
    """Retrieve a specific degree program.

    Args:
        program_id: Unique degree program identifier.
        service: Injected academic planning service.

    Returns:
        Requested degree program.

    Raises:
        HTTPException: If the degree program does not exist.
    """
    program = service.program_repository.get_program(program_id)

    if program is None:
        raise HTTPException(
            status_code=404,
            detail=f"Degree program not found: {program_id}"
        )

    return serialize_program(program)