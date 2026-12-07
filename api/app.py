"""Configure the Academic Pathway REST API."""

from fastapi import FastAPI
from api.routes.courses import router as courses_router
from api.routes.programs import router as programs_router
from api.routes.students import router as students_router
from api.routes.plans import router as plans_router

app = FastAPI(
    title="Academic Pathway Optimizer API",
    description=(
        "A REST API for academic planning, degree requirement "
        "validation, and course schedule optimization."
    ),
    version="1.0.0"
)

app.include_router(courses_router)

app.include_router(programs_router)

app.include_router(students_router)

app.include_router(plans_router)


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    """Return basic information about the API.

    Returns:
        Application name, version, and operational status.
    """
    return {
        "application": "Academic Pathway Optimizer",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Check whether the API is responding.

    Returns:
        Current API liveness status.
    """
    return {
        "status": "healthy"
    }