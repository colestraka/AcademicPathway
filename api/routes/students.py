"""Provide API endpoints for student management."""

import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from api.dependencies import get_planning_service

from api.schemas.student import (
    StudentCreate,
    StudentUpdate,
    StudentResponse
)

from models.student import Student
from services.academic_planning_service import AcademicPlanningService

from api.schemas.academic_plan import AcademicPlanResponse
from api.serializers import serialize_plan

router = APIRouter(
    prefix="/students",
    tags=["Students"]
)


PlanningService = Annotated[
    AcademicPlanningService,
    Depends(get_planning_service)
]

@router.get("", response_model=list[StudentResponse])
def get_students(
    service: PlanningService
) -> list[StudentResponse]:
    """Retrieve all stored students.

    Args:
        service: Injected academic planning service.

    Returns:
        List of stored students.
    """
    students = service.student_repository.get_all_students()

    return [
        StudentResponse.model_validate(student)
        for student in students
    ]


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(
    student_id: str,
    service: PlanningService
) -> StudentResponse:
    """Retrieve a specific student.

    Args:
        student_id: Unique student identifier.
        service: Injected academic planning service.

    Returns:
        Requested student information.

    Raises:
        HTTPException: If the student does not exist.
    """
    student = service.student_repository.get_student(student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail=f"Student not found: {student_id}"
        )

    return StudentResponse.model_validate(student)

def _validate_completed_courses(
    completed_courses: set[str],
    service: PlanningService
) -> None:
    """Ensure all completed courses exist in the catalog.

    Args:
        completed_courses: Identifiers of completed courses.
        service: Academic planning service.

    Raises:
        HTTPException: If any completed courses are unknown.
    """
    catalog = service.load_catalog()

    unknown_courses = {
        course_id
        for course_id in completed_courses
        if not catalog.contains_course(course_id)
    }

    if unknown_courses:
        raise HTTPException(
            status_code=422,
            detail=(
                "Unknown completed courses: "
                + ", ".join(sorted(unknown_courses))
            )
        )

@router.post(
    "",
    response_model=StudentResponse,
    status_code=201
)
def create_student(
    request: StudentCreate,
    service: PlanningService
) -> StudentResponse:
    """Create and persist a new student.

    Args:
        request: Validated student creation request.
        service: Injected academic planning service.

    Returns:
        Newly created student.

    Raises:
        HTTPException: If the student data is invalid
            or the identifier already exists.
    """
    _validate_completed_courses(
        request.completed_courses,
        service
    )

    try:
        student = Student(**request.model_dump())

        service.student_repository.add_student(student)

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Student conflicts with existing database records."
        ) from error

    return StudentResponse.model_validate(student)

@router.put(
    "/{student_id}",
    response_model=StudentResponse
)
def update_student(
    student_id: str,
    request: StudentUpdate,
    service: PlanningService
) -> StudentResponse:
    """Replace an existing student's information.

    Args:
        student_id: Identifier of the student to update.
        request: Validated replacement student information.
        service: Injected academic planning service.

    Returns:
        Updated student information.

    Raises:
        HTTPException: If the student is missing
            or the replacement data is invalid.
    """
    _validate_completed_courses(
        request.completed_courses,
        service
    )

    try:
        student = Student(
            student_id=student_id,
            **request.model_dump()
        )

        updated = service.student_repository.update_student(
            student
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except sqlite3.IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Student update conflicts with database records."
        ) from error

    if not updated:
        raise HTTPException(
            status_code=404,
            detail=f"Student not found: {student_id}"
        )

    return StudentResponse.model_validate(student)

@router.delete(
    "/{student_id}",
    status_code=204
)
def delete_student(
    student_id: str,
    service: PlanningService
) -> Response:
    """Delete a student and associated stored information.

    Args:
        student_id: Identifier of the student to delete.
        service: Injected academic planning service.

    Returns:
        Empty successful HTTP response.

    Raises:
        HTTPException: If the student does not exist.
    """
    removed = service.student_repository.remove_student(
        student_id
    )

    if not removed:
        raise HTTPException(
            status_code=404,
            detail=f"Student not found: {student_id}"
        )

    return Response(status_code=204)

@router.get(
    "/{student_id}/plans",
    response_model=list[AcademicPlanResponse]
)
def get_student_plans(
    student_id: str,
    service: PlanningService
) -> list[AcademicPlanResponse]:
    """Retrieve all academic plans belonging to a student.

    Args:
        student_id: Unique student identifier.
        service: Injected academic planning service.

    Returns:
        List of the student's saved academic plans.

    Raises:
        HTTPException: If the student does not exist.
    """
    student = service.student_repository.get_student(student_id)

    if student is None:
        raise HTTPException(
            status_code=404,
            detail=f"Student not found: {student_id}"
        )

    plans = service.plan_repository.get_plans_by_student(
        student_id
    )

    return [
        serialize_plan(plan)
        for plan in plans
    ]