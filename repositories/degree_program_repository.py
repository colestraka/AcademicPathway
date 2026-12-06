"""Provide persistent storage and retrieval of degree programs."""

import sqlite3

from database.connection import DatabaseManager
from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    DegreeRequirement,
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)
from collections import defaultdict

class DegreeProgramRepository:
    """Manage degree programs and their associated requirements."""

    def __init__(self, database: DatabaseManager) -> None:
        """Initialize the degree program repository.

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
    def _serialize_requirement(
        requirement: DegreeRequirement
    ) -> tuple[str, int | None, float | None, set[str]]:
        """Convert a degree requirement into database values.

        Args:
            requirement: Degree requirement to serialize.

        Returns:
            Tuple containing the requirement type, minimum
            course count, minimum credits, and course identifiers.

        Raises:
            TypeError: If the requirement type is unsupported.
        """
        if isinstance(requirement, RequiredCourseRequirement):
            return (
                "REQUIRED",
                None,
                None,
                requirement.required_courses
            )

        if isinstance(requirement, ElectiveRequirement):
            return (
                "ELECTIVE",
                requirement.min_courses,
                None,
                requirement.eligible_courses
            )

        if isinstance(requirement, CreditRequirement):
            return (
                "CREDIT",
                None,
                requirement.min_credits,
                requirement.eligible_courses
            )

        raise TypeError(
            f"Unsupported requirement type: "
            f"{type(requirement).__name__}"
        )

    @staticmethod
    def _deserialize_requirement(
        row: sqlite3.Row,
        course_ids: set[str]
    ) -> DegreeRequirement:
        """Reconstruct a degree requirement from database records.

        Args:
            row: Database record containing requirement information.
            course_ids: Courses associated with the requirement.

        Returns:
            Reconstructed degree requirement subclass.

        Raises:
            ValueError: If the stored requirement type is unsupported.
        """
        requirement_type = row["requirement_type"]

        common_attributes = {
            "requirement_id": row["requirement_id"],
            "name": row["name"],
            "description": row["description"]
        }

        if requirement_type == "REQUIRED":
            return RequiredCourseRequirement(
                **common_attributes,
                required_courses=course_ids
            )

        if requirement_type == "ELECTIVE":
            return ElectiveRequirement(
                **common_attributes,
                eligible_courses=course_ids,
                min_courses=row["min_courses"]
            )

        if requirement_type == "CREDIT":
            return CreditRequirement(
                **common_attributes,
                eligible_courses=course_ids,
                min_credits=row["min_credits"]
            )

        raise ValueError(
            f"Unsupported requirement type: {requirement_type}"
        )

    def _insert_program_requirements(
        self,
        connection: sqlite3.Connection,
        program: DegreeProgram
    ) -> None:
        """Insert a program's requirements and associated courses.

        Args:
            connection: Active database connection.
            program: Degree program containing the requirements.
        """
        for requirement in program.get_all_requirements():
            (
                requirement_type,
                min_courses,
                min_credits,
                course_ids
            ) = self._serialize_requirement(requirement)

            connection.execute(
                """
                INSERT INTO degree_requirements (
                    program_id,
                    requirement_id,
                    name,
                    description,
                    requirement_type,
                    min_courses,
                    min_credits
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    program.program_id,
                    requirement.requirement_id,
                    requirement.name,
                    requirement.description,
                    requirement_type,
                    min_courses,
                    min_credits
                )
            )

            connection.executemany(
                """
                INSERT INTO degree_requirement_courses (
                    program_id,
                    requirement_id,
                    course_id
                )
                VALUES (?, ?, ?)
                """,
                [
                    (
                        program.program_id,
                        requirement.requirement_id,
                        course_id
                    )
                    for course_id in course_ids
                ]
            )

    def add_program(self, program: DegreeProgram) -> None:
        """Save a degree program and its requirements.

        Args:
            program: Degree program to persist.

        Raises:
            TypeError: If program is not a DegreeProgram.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(program, DegreeProgram):
            raise TypeError(
                "Program must be a DegreeProgram object."
            )

        with self.database.get_connection() as connection:
            connection.execute(
                """
                INSERT INTO degree_programs (
                    program_id,
                    name,
                    program_type,
                    description
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    program.program_id,
                    program.name,
                    program.program_type.value,
                    program.description
                )
            )

            self._insert_program_requirements(
                connection,
                program
            )

    def _deserialize_programs(
        self,
        program_rows: list[sqlite3.Row],
        requirement_rows: list[sqlite3.Row],
        course_rows: list[sqlite3.Row]
    ) -> list[DegreeProgram]:
        """Reconstruct degree programs from database records.

        Args:
            program_rows: Stored degree program records.
            requirement_rows: Stored degree requirement records.
            course_rows: Requirement-course association records.

        Returns:
            Reconstructed degree programs.
        """
        programs: dict[str, DegreeProgram] = {}

        requirement_courses: dict[
            tuple[str, str], set[str]
        ] = defaultdict(set)

        # Reconstruct the core degree program objects.
        for row in program_rows:
            program = DegreeProgram(
                program_id=row["program_id"],
                name=row["name"],
                program_type=ProgramType(row["program_type"]),
                description=row["description"]
            )

            programs[program.program_id] = program

        # Group courses using the composite requirement key.
        for row in course_rows:
            key = (
                row["program_id"],
                row["requirement_id"]
            )

            requirement_courses[key].add(row["course_id"])

        # Reconstruct each requirement and attach it to its program.
        for row in requirement_rows:
            key = (
                row["program_id"],
                row["requirement_id"]
            )

            requirement = self._deserialize_requirement(
                row,
                requirement_courses[key]
            )

            programs[row["program_id"]].add_requirement(
                requirement
            )

        return list(programs.values())

    def get_program(
        self,
        program_id: str
    ) -> DegreeProgram | None:
        """Retrieve a degree program and its requirements.

        Args:
            program_id: Unique identifier of the program.

        Returns:
            Reconstructed degree program, or None if not found.
        """
        with self.database.get_connection() as connection:
            connection.execute("BEGIN")

            program_rows = connection.execute(
                """
                SELECT *
                FROM degree_programs
                WHERE program_id = ?
                """,
                (program_id,)
            ).fetchall()

            if not program_rows:
                return None

            requirement_rows = connection.execute(
                """
                SELECT *
                FROM degree_requirements
                WHERE program_id = ?
                ORDER BY requirement_id
                """,
                (program_id,)
            ).fetchall()

            course_rows = connection.execute(
                """
                SELECT *
                FROM degree_requirement_courses
                WHERE program_id = ?
                """,
                (program_id,)
            ).fetchall()

        programs = self._deserialize_programs(
            program_rows,
            requirement_rows,
            course_rows
        )

        return programs[0]

    def get_all_programs(self) -> list[DegreeProgram]:
        """Retrieve all degree programs and their requirements.

        Returns:
            Degree programs ordered by their identifiers.
        """
        with self.database.get_connection() as connection:
            connection.execute("BEGIN")

            program_rows = connection.execute(
                """
                SELECT *
                FROM degree_programs
                ORDER BY program_id
                """
            ).fetchall()

            requirement_rows = connection.execute(
                """
                SELECT *
                FROM degree_requirements
                ORDER BY program_id, requirement_id
                """
            ).fetchall()

            course_rows = connection.execute(
                """
                SELECT *
                FROM degree_requirement_courses
                """
            ).fetchall()

        return self._deserialize_programs(
            program_rows,
            requirement_rows,
            course_rows
        )

    def update_program(self, program: DegreeProgram) -> bool:
        """Update a degree program and its requirements.

        Args:
            program: Degree program containing updated information.

        Returns:
            True if the program was updated, otherwise False.

        Raises:
            TypeError: If program is not a DegreeProgram.
            sqlite3.IntegrityError: If a database constraint
                is violated.
        """
        if not isinstance(program, DegreeProgram):
            raise TypeError(
                "Program must be a DegreeProgram object."
            )

        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                UPDATE degree_programs
                SET name = ?,
                    program_type = ?,
                    description = ?
                WHERE program_id = ?
                """,
                (
                    program.name,
                    program.program_type.value,
                    program.description,
                    program.program_id
                )
            )

            if cursor.rowcount == 0:
                return False

            # Cascading deletion also removes course associations.
            connection.execute(
                """
                DELETE FROM degree_requirements
                WHERE program_id = ?
                """,
                (program.program_id,)
            )

            self._insert_program_requirements(
                connection,
                program
            )

            return True

    def remove_program(self, program_id: str) -> bool:
        """Remove a degree program and its requirements.

        Args:
            program_id: Unique identifier of the program.

        Returns:
            True if the program was removed, otherwise False.
        """
        with self.database.get_connection() as connection:
            cursor = connection.execute(
                """
                DELETE FROM degree_programs
                WHERE program_id = ?
                """,
                (program_id,)
            )

            return cursor.rowcount > 0