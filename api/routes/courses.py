"""Provide API endpoints for course catalog information."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_planning_service
from api.schemas.course import CourseResponse
from services.academic_planning_service import AcademicPlanningService


router = APIRouter(
    prefix="/courses",
    tags=["Courses"]
)


@router.get("", response_model=list[CourseResponse])
def get_courses(
    service: Annotated[
        AcademicPlanningService,
        Depends(get_planning_service)
    ]
) -> list[CourseResponse]:
    """Retrieve all courses from the stored course catalog.

    Args:
        service: Injected academic planning service.

    Returns:
        List of available courses.
    """
    courses = service.course_repository.get_all_courses()

    return [
        CourseResponse.model_validate(course)
        for course in courses
    ]


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(
    course_id: str,
    service: Annotated[
        AcademicPlanningService,
        Depends(get_planning_service)
    ]
) -> CourseResponse:
    """Retrieve a specific course by its identifier.

    Args:
        course_id: Unique course identifier.
        service: Injected academic planning service.

    Returns:
        Requested course information.

    Raises:
        HTTPException: If the course does not exist.
    """
    course = service.course_repository.get_course(course_id)

    if course is None:
        raise HTTPException(
            status_code=404,
            detail=f"Course not found: {course_id}"
        )

    return CourseResponse.model_validate(course)