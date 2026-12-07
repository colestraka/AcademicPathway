"""Provide shared dependencies for API endpoints."""

from pathlib import Path
from functools import lru_cache

from database.connection import DatabaseManager
from services.academic_planning_service import AcademicPlanningService


DATABASE_PATH = (
    Path(__file__).resolve().parent.parent
    / "academic_pathway.db"
)


@lru_cache(maxsize=1)
def get_database() -> DatabaseManager:
    """Provide the application's database manager.

    Returns:
        Initialized database manager.
    """
    database = DatabaseManager(DATABASE_PATH)
    database.initialize_database()

    return database


def get_planning_service() -> AcademicPlanningService:
    """Provide an academic planning service.

    Returns:
        Service connected to the application database.
    """
    return AcademicPlanningService(get_database())