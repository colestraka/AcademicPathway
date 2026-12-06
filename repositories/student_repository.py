"""Provide persistent storage and retrieval of student profiles."""

import sqlite3

from database.connection import DatabaseManager
from models.student import Student
from collections import defaultdict

class StudentRepository:
    """Manage student records in the SQLite database."""

    def __init__(self, database: DatabaseManager) -> None:
        """Initialize the student repository.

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
    def _insert_student_metadata(
        connection: sqlite3.Connection,
        student: Student
    ) -> None:
        """Insert a student's majors, minors, and completed courses.

        Args:
            connection: Active database connection.
            student: Student containing the metadata to persist.
        """
        connection.executemany(
            """
            INSERT INTO student_majors (student_id, major)
            VALUES (?, ?)
            """,
            [
                (student.student_id, major)
                for major in student.majors
            ]
        )

        connection.executemany(
            """
            INSERT INTO student_minors (student_id, minor)
            VALUES (?, ?)
            """,
            [
                (student.student_id, minor)
                for minor in student.minors
            ]
        )

        connection.executemany(
            """
            INSERT INTO student_completed_courses
                (student_id, course_id)
            VALUES (?, ?)
            """,
            [
                (student.student_id, course_id)
                for course_id in student.completed_courses
            ]
        )

    def add_student(self, student: Student) -> None:
        """Save a student and their associated academic information.

        Args:
            student: Student profile to persist.

        Raises:
            TypeError: If student is not a Student object.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(student, Student):
            raise TypeError("Student must be a Student object.")

        with self.database.get_connection() as connection:
            connection.execute(
                """
                INSERT INTO students (
                    student_id,
                    name,
                    graduation_year,
                    graduation_semester,
                    min_credits_per_semester,
                    max_credits_per_semester
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    student.student_id,
                    student.name,
                    student.graduation_year,
                    student.graduation_semester,
                    student.min_credits_per_semester,
                    student.max_credits_per_semester
                )
            )

            self._insert_student_metadata(connection, student)

    def get_student(self, student_id: str) -> Student | None:
        """Retrieve a student and their academic information.

        Args:
            student_id: Unique identifier of the student.

        Returns:
            Reconstructed Student object, or None if not found.
        """
        with self.database.get_connection() as connection:
            student_row = connection.execute(
                """
                SELECT *
                FROM students
                WHERE student_id = ?
                """,
                (student_id,)
            ).fetchone()

            if student_row is None:
                return None

            major_rows = connection.execute(
                """
                SELECT major
                FROM student_majors
                WHERE student_id = ?
                ORDER BY major
                """,
                (student_id,)
            ).fetchall()

            minor_rows = connection.execute(
                """
                SELECT minor
                FROM student_minors
                WHERE student_id = ?
                ORDER BY minor
                """,
                (student_id,)
            ).fetchall()

            completed_rows = connection.execute(
                """
                SELECT course_id
                FROM student_completed_courses
                WHERE student_id = ?
                """,
                (student_id,)
            ).fetchall()

            return Student(
                student_id=student_row["student_id"],
                name=student_row["name"],
                majors=[
                    row["major"] for row in major_rows
                ],
                minors=[
                    row["minor"] for row in minor_rows
                ],
                completed_courses={
                    row["course_id"] for row in completed_rows
                },
                graduation_year=student_row["graduation_year"],
                graduation_semester=student_row[
                    "graduation_semester"
                ],
                min_credits_per_semester=student_row[
                    "min_credits_per_semester"
                ],
                max_credits_per_semester=student_row[
                    "max_credits_per_semester"
                ]
            )

    def get_all_students(self) -> list[Student]:
        """Retrieve all students and their academic information.

        Returns:
            Students ordered by their unique identifiers.
        """
        with self.database.get_connection() as connection:
            # Ensure all queries read from the same database snapshot.
            connection.execute("BEGIN")

            student_rows = connection.execute(
                """
                SELECT *
                FROM students
                ORDER BY student_id
                """
            ).fetchall()

            major_rows = connection.execute(
                """
                SELECT student_id, major
                FROM student_majors
                ORDER BY student_id, major
                """
            ).fetchall()

            minor_rows = connection.execute(
                """
                SELECT student_id, minor
                FROM student_minors
                ORDER BY student_id, minor
                """
            ).fetchall()

            completed_rows = connection.execute(
                """
                SELECT student_id, course_id
                FROM student_completed_courses
                """
            ).fetchall()

        majors: dict[str, list[str]] = defaultdict(list)
        minors: dict[str, list[str]] = defaultdict(list)
        completed_courses: dict[str, set[str]] = defaultdict(set)

        # Group academic information by student identifier.
        for row in major_rows:
            majors[row["student_id"]].append(row["major"])

        for row in minor_rows:
            minors[row["student_id"]].append(row["minor"])

        for row in completed_rows:
            completed_courses[row["student_id"]].add(
                row["course_id"]
            )

        return [
            Student(
                student_id=row["student_id"],
                name=row["name"],
                majors=majors[row["student_id"]],
                minors=minors[row["student_id"]],
                completed_courses=completed_courses[
                    row["student_id"]
                ],
                graduation_year=row["graduation_year"],
                graduation_semester=row["graduation_semester"],
                min_credits_per_semester=row[
                    "min_credits_per_semester"
                ],
                max_credits_per_semester=row[
                    "max_credits_per_semester"
                ]
            )
            for row in student_rows
        ]

    def update_student(self, student: Student) -> bool:
        """Update an existing student's academic information.

        Args:
            student: Student containing updated information.

        Returns:
            True if the student was updated, otherwise False.

        Raises:
            TypeError: If student is not a Student object.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(student, Student):
            raise TypeError("Student must be a Student object.")

        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE students
                SET name = ?,
                    graduation_year = ?,
                    graduation_semester = ?,
                    min_credits_per_semester = ?,
                    max_credits_per_semester = ?
                WHERE student_id = ?
                """,
                (
                    student.name,
                    student.graduation_year,
                    student.graduation_semester,
                    student.min_credits_per_semester,
                    student.max_credits_per_semester,
                    student.student_id
                )
            )

            if cursor.rowcount == 0:
                return False

            # Replace academic metadata within the transaction.
            connection.execute(
                """
                DELETE FROM student_majors
                WHERE student_id = ?
                """,
                (student.student_id,)
            )

            connection.execute(
                """
                DELETE FROM student_minors
                WHERE student_id = ?
                """,
                (student.student_id,)
            )

            connection.execute(
                """
                DELETE FROM student_completed_courses
                WHERE student_id = ?
                """,
                (student.student_id,)
            )

            self._insert_student_metadata(connection, student)

            return True

    def remove_student(self, student_id: str) -> bool:
        """Remove a student and their associated academic records.

        Args:
            student_id: Unique identifier of the student.

        Returns:
            True if the student was removed, otherwise False.

        Raises:
            sqlite3.IntegrityError: If another record prevents
                the student from being deleted.
        """
        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM students
                WHERE student_id = ?
                """,
                (student_id,)
            )

            return cursor.rowcount > 0
