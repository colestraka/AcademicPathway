"""Provide persistent storage and retrieval of academic courses."""

from database.connection import DatabaseManager
from models.course import Course
import sqlite3
from collections import defaultdict

class CourseRepository:
    """Manage academic course records in the SQLite database."""

    def __init__(self, database: DatabaseManager) -> None:
        """Initialize the course repository.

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

    @staticmethod
    def _insert_course_metadata(
        connection: sqlite3.Connection,
        course: Course
    ) -> None:
        """Insert the associated metadata for a course.

        Args:
            connection: Active database connection.
            course: Course containing the metadata to insert.
        """
        connection.executemany(
            """
            INSERT INTO course_prerequisites
                (course_id, prerequisite_id)
            VALUES (?, ?)
            """,
            [
                (course.course_id, prerequisite)
                for prerequisite in course.prerequisites
            ]
        )

        connection.executemany(
            """
            INSERT INTO course_availability
                (course_id, semester)
            VALUES (?, ?)
            """,
            [
                (course.course_id, semester)
                for semester in course.offered_semesters
            ]
        )

        connection.executemany(
            """
            INSERT INTO course_requirements
                (course_id, requirement_tag)
            VALUES (?, ?)
            """,
            [
                (course.course_id, requirement)
                for requirement in course.requirements
            ]
        )

    def add_course(self, course: Course) -> None:
        """Save a course and its associated metadata.

        Args:
            course: Academic course to persist.

        Raises:
            TypeError: If course is not a Course object.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(course, Course):
            raise TypeError("Course must be a Course object.")

        with self.database.get_connection() as connection:
            connection.execute(
                """
                INSERT INTO courses (course_id, name, credits)
                VALUES (?, ?, ?)
                """,
                (
                    course.course_id,
                    course.name,
                    course.credits
                )
            )

            self._insert_course_metadata(connection, course)

    def get_course(self, course_id: str) -> Course | None:
        """Retrieve a course and its associated metadata.

        Args:
            course_id: Unique identifier of the requested course.

        Returns:
            Reconstructed Course object, or None if not found.
        """
        with self.database.get_connection() as connection:
            course_row = connection.execute(
                """
                SELECT course_id, name, credits
                FROM courses
                WHERE course_id = ?
                """,
                (course_id,)
            ).fetchone()

            if course_row is None:
                return None

            prerequisite_rows = connection.execute(
                """
                SELECT prerequisite_id
                FROM course_prerequisites
                WHERE course_id = ?
                ORDER BY prerequisite_id
                """,
                (course_id,)
            ).fetchall()

            availability_rows = connection.execute(
                """
                SELECT semester
                FROM course_availability
                WHERE course_id = ?
                ORDER BY semester
                """,
                (course_id,)
            ).fetchall()

            requirement_rows = connection.execute(
                """
                SELECT requirement_tag
                FROM course_requirements
                WHERE course_id = ?
                ORDER BY requirement_tag
                """,
                (course_id,)
            ).fetchall()

            return Course(
                course_id=course_row["course_id"],
                name=course_row["name"],
                credits=course_row["credits"],
                prerequisites=[
                    row["prerequisite_id"]
                    for row in prerequisite_rows
                ],
                requirements=[
                    row["requirement_tag"]
                    for row in requirement_rows
                ],
                offered_semesters=[
                    row["semester"]
                    for row in availability_rows
                ]
            )

    def get_all_courses(self) -> list[Course]:
        """Retrieve all courses and their associated metadata.

        Returns:
            Courses ordered by their unique identifiers.
        """
        with self.database.get_connection() as connection:
            course_rows = connection.execute(
                """
                SELECT course_id, name, credits
                FROM courses
                ORDER BY course_id
                """
            ).fetchall()

            prerequisite_rows = connection.execute(
                """
                SELECT course_id, prerequisite_id
                FROM course_prerequisites
                ORDER BY course_id, prerequisite_id
                """
            ).fetchall()

            availability_rows = connection.execute(
                """
                SELECT course_id, semester
                FROM course_availability
                ORDER BY course_id, semester
                """
            ).fetchall()

            requirement_rows = connection.execute(
                """
                SELECT course_id, requirement_tag
                FROM course_requirements
                ORDER BY course_id, requirement_tag
                """
            ).fetchall()

        prerequisites: dict[str, list[str]] = defaultdict(list)
        availability: dict[str, list[str]] = defaultdict(list)
        requirements: dict[str, list[str]] = defaultdict(list)

        # Group metadata by course identifier.
        for row in prerequisite_rows:
            prerequisites[row["course_id"]].append(
                row["prerequisite_id"]
            )

        for row in availability_rows:
            availability[row["course_id"]].append(
                row["semester"]
            )

        for row in requirement_rows:
            requirements[row["course_id"]].append(
                row["requirement_tag"]
            )

        return [
            Course(
                course_id=row["course_id"],
                name=row["name"],
                credits=row["credits"],
                prerequisites=prerequisites[row["course_id"]],
                requirements=requirements[row["course_id"]],
                offered_semesters=availability[row["course_id"]]
            )
            for row in course_rows
        ]

    def update_course(self, course: Course) -> bool:
        """Update an existing course and its metadata.

        Args:
            course: Course containing updated information.

        Returns:
            True if the course was updated, otherwise False.

        Raises:
            TypeError: If course is not a Course object.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(course, Course):
            raise TypeError("Course must be a Course object.")

        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE courses
                SET name = ?, credits = ?
                WHERE course_id = ?
                """,
                (
                    course.name,
                    course.credits,
                    course.course_id
                )
            )

            if cursor.rowcount == 0:
                return False

            # Replace existing metadata within the transaction.
            connection.execute(
                """
                DELETE FROM course_prerequisites
                WHERE course_id = ?
                """,
                (course.course_id,)
            )

            connection.execute(
                """
                DELETE FROM course_availability
                WHERE course_id = ?
                """,
                (course.course_id,)
            )

            connection.execute(
                """
                DELETE FROM course_requirements
                WHERE course_id = ?
                """,
                (course.course_id,)
            )

            self._insert_course_metadata(connection, course)

            return True

    def remove_course(self, course_id: str) -> bool:
        """Remove a course from the database.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            True if the course was removed, otherwise False.

        Raises:
            sqlite3.IntegrityError: If another record prevents
                the course from being deleted.
        """
        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM courses
                WHERE course_id = ?
                """,
                (course_id,)
            )

            return cursor.rowcount > 0

    def add_courses(self, courses: list[Course]) -> None:
        """Insert multiple courses within a single transaction.

        Courses may appear in any order because core records
        are inserted before prerequisite relationships.

        Args:
            courses: Academic courses to persist.

        Raises:
            TypeError: If an entry is not a Course object.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        for course in courses:
            if not isinstance(course, Course):
                raise TypeError(
                    "All entries must be Course objects."
                )

        with self.database.get_connection() as connection:
            # Insert all course records before their relationships.
            connection.executemany(
                """
                INSERT INTO courses (course_id, name, credits)
                VALUES (?, ?, ?)
                """,
                [
                    (
                        course.course_id,
                        course.name,
                        course.credits
                    )
                    for course in courses
                ]
            )

            for course in courses:
                self._insert_course_metadata(connection, course)