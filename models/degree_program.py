"""Defines academic degree programs and their requirements."""

from enum import Enum

from models.degree_requirement import DegreeRequirement
from models.student import Student
from models.course_catalog import CourseCatalog


class ProgramType(Enum):
    """Represents the supported types of academic programs."""

    MAJOR = "Major"
    MINOR = "Minor"
    GENERAL_EDUCATION = "General Education"

class DegreeProgram:
    """Represents an academic program containing degree requirements.

    Attributes:
        program_id: Unique identifier of the academic program.
        name: Name of the academic program.
        program_type: Classification of the academic program.
        description: Optional explanation of the program.
    """

    def __init__(
        self,
        program_id: str,
        name: str,
        program_type: ProgramType,
        description: str = ""
    ) -> None:
        """Initialize an academic degree program.

        Args:
            program_id: Unique identifier of the program.
            name: Name of the program.
            program_type: Type of academic program.
            description: Optional explanation of the program.

        Raises:
            ValueError: If the program ID or name is empty.
            TypeError: If program_type is not a ProgramType.
        """
        program_id = program_id.strip()
        name = name.strip()

        if not program_id:
            raise ValueError("Program ID cannot be empty.")

        if not name:
            raise ValueError("Program name cannot be empty.")

        if not isinstance(program_type, ProgramType):
            raise TypeError(
                "Program type must be a ProgramType."
            )

        self.program_id = program_id
        self.name = name
        self.program_type = program_type
        self.description = description.strip()

        self._requirements: dict[str, DegreeRequirement] = {}

    def add_requirement(
        self,
        requirement: DegreeRequirement
    ) -> None:
        """Add a degree requirement to the program.

        Args:
            requirement: Degree requirement to add.

        Raises:
            TypeError: If the object is not a DegreeRequirement.
            ValueError: If the requirement ID already exists.
        """
        if not isinstance(requirement, DegreeRequirement):
            raise TypeError(
                "Requirement must be a DegreeRequirement."
            )

        key = requirement.requirement_id

        if key in self._requirements:
            raise ValueError(
                f"Requirement {key} already exists in program."
            )

        self._requirements[key] = requirement

    def contains_requirement(self, requirement_id: str) -> bool:
        """Determine whether a requirement exists in the program.

        Args:
            requirement_id: Identifier of the requirement.

        Returns:
            True if the requirement exists, otherwise False.
        """
        return requirement_id in self._requirements

    def get_requirement(
        self,
        requirement_id: str
    ) -> DegreeRequirement | None:
        """Retrieve a degree requirement by its identifier.

        Args:
            requirement_id: Identifier of the requirement.

        Returns:
            Matching requirement, or None if it does not exist.
        """
        return self._requirements.get(requirement_id)

    def get_all_requirements(self) -> list[DegreeRequirement]:
        """Retrieve all requirements in the program.

        Returns:
            List containing all degree requirements.
        """
        return list(self._requirements.values())

    def remove_requirement(self, requirement_id: str) -> bool:
        """Remove a requirement from the program.

        Args:
            requirement_id: Identifier of the requirement to remove.

        Returns:
            True if removed, otherwise False.
        """
        if requirement_id not in self._requirements:
            return False

        del self._requirements[requirement_id]
        return True

    def is_satisfied(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> bool:
        """Determine whether all program requirements are satisfied.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Catalog containing course information.

        Returns:
            True if the program contains requirements and all
            requirements are satisfied, otherwise False.
        """
        if not self._requirements:
            return False

        return all(
            requirement.is_satisfied(student, catalog)
            for requirement in self._requirements.values()
        )

    def get_satisfied_requirements(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> list[DegreeRequirement]:
        """Retrieve all satisfied program requirements.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Catalog containing course information.

        Returns:
            List of requirements satisfied by the student.
        """
        return [
            requirement
            for requirement in self._requirements.values()
            if requirement.is_satisfied(student, catalog)
        ]

    def get_unsatisfied_requirements(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> list[DegreeRequirement]:
        """Retrieve all unsatisfied program requirements.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Catalog containing course information.

        Returns:
            List of requirements not satisfied by the student.
        """
        return [
            requirement
            for requirement in self._requirements.values()
            if not requirement.is_satisfied(student, catalog)
        ]

    def get_completion_percentage(
        self,
        student: Student,
        catalog: CourseCatalog
    ) -> float:
        """Calculate the percentage of satisfied program requirements.

        Args:
            student: Student whose academic record is evaluated.
            catalog: Catalog containing course information.

        Returns:
            Percentage of fully satisfied requirements from 0 to 100.
            Returns 0.0 if the program contains no requirements.
        """
        if not self._requirements:
            return 0.0

        satisfied_count = len(
            self.get_satisfied_requirements(student, catalog)
        )

        total_count = len(self._requirements)

        return (satisfied_count / total_count) * 100

    def validate(self, catalog: CourseCatalog) -> None:
        """Validate the program and all its requirements.

        Args:
            catalog: Catalog containing available courses.

        Raises:
            ValueError: If the program contains no requirements
                or any requirement is invalid.
        """
        if not self._requirements:
            raise ValueError(
                f"Program {self.program_id} contains no requirements."
            )

        for requirement in self._requirements.values():
            requirement.validate(catalog)