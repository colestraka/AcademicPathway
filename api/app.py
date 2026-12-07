"""Configure the Academic Pathway REST API."""

from fastapi import FastAPI
from api.routes.courses import router as courses_router
from api.routes.programs import router as programs_router
from api.routes.students import router as students_router
from api.routes.plans import router as plans_router
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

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

# Resolve frontend paths independently of the working directory.
FRONTEND_DIRECTORY = (
    Path(__file__).resolve().parent.parent / "frontend"
)


# Serve frontend stylesheets, scripts, and other static resources.
app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIRECTORY),
    name="static"
)


@app.get("/app", include_in_schema=False)
def serve_frontend() -> FileResponse:
    """Serve the main academic planning web application.

    Returns:
        HTML document containing the frontend application.
    """
    return FileResponse(
        FRONTEND_DIRECTORY / "index.html"
    )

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