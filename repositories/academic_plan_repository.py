"""Provide persistent storage and retrieval of academic plans."""

import sqlite3

from database.connection import DatabaseManager
from models.academic_plan import AcademicPlan
from models.semester_plan import SemesterPlan
from models.course_catalog import CourseCatalog
from repositories.course_repository import CourseRepository
from collections import defaultdict

class AcademicPlanRepository:
    """Manage academic plans and their associated semesters."""

    def __init__(self, database: DatabaseManager) -> None:
        """Initialize the academic plan repository.

        Args:
            database: Manager responsible for database connections.

        Raises:
            TypeError: If database is not a DatabaseManager.
        """
        if not isinstance(database, DatabaseManager):
            raise TypeError(
                "Database must be a DatabaseManager object."
            )

        self.database = database
        self.course_repository = CourseRepository(database)

    @staticmethod
    def _insert_plan_semesters(
        connection: sqlite3.Connection,
        plan: AcademicPlan
    ) -> None:
        """Insert a plan's semesters and scheduled courses.

        Args:
            connection: Active database connection.
            plan: Academic plan containing semesters to persist.
        """
        for semester_plan in plan.get_all_semesters():
            connection.execute(
                """
                INSERT INTO semester_plans (
                    plan_id,
                    year,
                    semester,
                    min_credits,
                    max_credits
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    plan.plan_id,
                    semester_plan.year,
                    semester_plan.semester,
                    semester_plan.min_credits,
                    semester_plan.max_credits
                )
            )

            connection.executemany(
                """
                INSERT INTO semester_plan_courses (
                    plan_id,
                    year,
                    semester,
                    course_id
                )
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        plan.plan_id,
                        semester_plan.year,
                        semester_plan.semester,
                        course.course_id
                    )
                    for course in semester_plan.get_all_courses()
                ]
            )

    def add_plan(self, plan: AcademicPlan) -> None:
        """Save an academic plan and its scheduled semesters.

        Args:
            plan: Academic plan to persist.

        Raises:
            TypeError: If plan is not an AcademicPlan.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(plan, AcademicPlan):
            raise TypeError(
                "Plan must be an AcademicPlan object."
            )

        with self.database.get_connection() as connection:
            connection.execute(
                """
                INSERT INTO academic_plans (
                    plan_id,
                    student_id
                )
                VALUES (?, ?)
                """,
                (
                    plan.plan_id,
                    plan.student_id
                )
            )

            self._insert_plan_semesters(connection, plan)

    def get_plan(self, plan_id: str) -> AcademicPlan | None:
        """Retrieve an academic plan and its scheduled courses.

        Args:
            plan_id: Unique identifier of the academic plan.

        Returns:
            Reconstructed AcademicPlan, or None if not found.

        Raises:
            ValueError: If a scheduled course cannot be restored.
        """
        with self.database.get_connection() as connection:
            connection.execute("BEGIN")

            plan_row = connection.execute(
                """
                SELECT *
                FROM academic_plans
                WHERE plan_id = ?
                """,
                (plan_id,)
            ).fetchone()

            if plan_row is None:
                return None

            semester_rows = connection.execute(
                """
                SELECT *
                FROM semester_plans
                WHERE plan_id = ?
                """,
                (plan_id,)
            ).fetchall()

            course_rows = connection.execute(
                """
                SELECT year, semester, course_id
                FROM semester_plan_courses
                WHERE plan_id = ?
                ORDER BY course_id
                """,
                (plan_id,)
            ).fetchall()

        # Build a catalog for efficient course lookup.
        catalog = CourseCatalog()

        for course in self.course_repository.get_all_courses():
            catalog.add_course(course)

        scheduled_courses: dict[
            tuple[int, str], list[str]
        ] = defaultdict(list)

        for row in course_rows:
            key = (row["year"], row["semester"])
            scheduled_courses[key].append(row["course_id"])

        plan = AcademicPlan(
            plan_id=plan_row["plan_id"],
            student_id=plan_row["student_id"]
        )

        for row in semester_rows:
            semester_plan = SemesterPlan(
                year=row["year"],
                semester=row["semester"],
                min_credits=row["min_credits"],
                max_credits=row["max_credits"]
            )

            key = (row["year"], row["semester"])

            for course_id in scheduled_courses[key]:
                course = catalog.get_course(course_id)

                if course is None:
                    raise ValueError(
                        f"Unknown scheduled course: {course_id}"
                    )

                semester_plan.add_course(course)

            plan.add_semester(semester_plan)

        return plan

    def get_plans_by_student(
        self,
        student_id: str
    ) -> list[AcademicPlan]:
        """Retrieve all academic plans belonging to a student.

        Args:
            student_id: Unique identifier of the student.

        Returns:
            Academic plans ordered by their identifiers.
        """
        with self.database.get_connection() as connection:
            rows = connection.execute(
                """
                SELECT plan_id
                FROM academic_plans
                WHERE student_id = ?
                ORDER BY plan_id
                """,
                (student_id,)
            ).fetchall()

        plans: list[AcademicPlan] = []

        for row in rows:
            plan = self.get_plan(row["plan_id"])

            if plan is not None:
                plans.append(plan)

        return plans

    def update_plan(self, plan: AcademicPlan) -> bool:
        """Update an existing academic plan and its semesters.

        Args:
            plan: Academic plan containing updated information.

        Returns:
            True if the plan was updated, otherwise False.

        Raises:
            TypeError: If plan is not an AcademicPlan.
            ValueError: If the student association has changed.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(plan, AcademicPlan):
            raise TypeError(
                "Plan must be an AcademicPlan object."
            )

        with self.database.get_connection() as connection:
            connection.execute("BEGIN IMMEDIATE")

            existing_plan = connection.execute(
                """
                SELECT student_id
                FROM academic_plans
                WHERE plan_id = ?
                """,
                (plan.plan_id,)
            ).fetchone()

            if existing_plan is None:
                return False

            # Prevent an existing plan from changing ownership.
            if existing_plan["student_id"] != plan.student_id:
                raise ValueError(
                    "Cannot change the student associated "
                    "with an academic plan."
                )

            # Cascading deletion removes scheduled course records.
            connection.execute(
                """
                DELETE FROM semester_plans
                WHERE plan_id = ?
                """,
                (plan.plan_id,)
            )

            self._insert_plan_semesters(connection, plan)

            return True

    def remove_plan(self, plan_id: str) -> bool:
        """Remove an academic plan and its scheduled semesters.

        Args:
            plan_id: Unique identifier of the academic plan.

        Returns:
            True if the plan was removed, otherwise False.
        """
        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM academic_plans
                WHERE plan_id = ?
                """,
                (plan_id,)
            )

            return cursor.rowcount > 0