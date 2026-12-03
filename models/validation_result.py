"""Defines structured academic plan validation results."""

from dataclasses import dataclass
from enum import Enum


class ValidationIssueType(Enum):
    """Represents the supported types of validation issues."""

    STUDENT_MISMATCH = "student_mismatch"
    UNKNOWN_COURSE = "unknown_course"
    COURSE_UNAVAILABLE = "course_unavailable"
    MISSING_PREREQUISITE = "missing_prerequisite"
    DUPLICATE_COURSE = "duplicate_course"
    ALREADY_COMPLETED = "already_completed"
    INVALID_CREDIT_LOAD = "invalid_credit_load"
    GRADUATION_DEADLINE = "graduation_deadline"
    UNSATISFIED_REQUIREMENT = "unsatisfied_requirement"

@dataclass(frozen=True)
class ValidationIssue:
    """Represents an individual academic plan validation issue.

    Attributes:
        issue_type: Category of the validation issue.
        message: Human-readable explanation of the issue.
        course_id: Associated course identifier, if applicable.
        year: Associated calendar year, if applicable.
        semester: Associated academic semester, if applicable.
        requirement_id: Associated degree requirement, if applicable.
        program_id: Associated degree program, if applicable.
    """

    issue_type: ValidationIssueType
    message: str
    course_id: str | None = None
    year: int | None = None
    semester: str | None = None
    requirement_id: str | None = None
    program_id: str | None = None

class ValidationResult:
    """Stores and manages academic plan validation issues.

    A validation result is considered valid when no issues
    have been recorded. Issues are grouped by their category
    to support efficient retrieval and filtering.
    """

    def __init__(self) -> None:
        """Initialize an empty validation result."""
        self._issues: dict[
            ValidationIssueType, list[ValidationIssue]
        ] = {}

    @property
    def is_valid(self) -> bool:
        """Determine whether the validation result contains no issues.

        Returns:
            True if no validation issues exist; otherwise, False.
        """
        return not self._issues

    def add_issue(self, issue: ValidationIssue) -> None:
        """Record an individual validation issue.

        Args:
            issue: Validation issue to record.

        Raises:
            TypeError: If issue is not a ValidationIssue object.
        """
        if not isinstance(issue, ValidationIssue):
            raise TypeError("Issue must be a ValidationIssue object.")

        key = issue.issue_type

        if key not in self._issues:
            self._issues[key] = []

        self._issues[key].append(issue)

    def get_issues_by_type(
        self, issue_type: ValidationIssueType
    ) -> list[ValidationIssue]:
        """Retrieve all validation issues of a specified type.

        Args:
            issue_type: Category of issues to retrieve.

        Returns:
            A list of matching validation issues, or an empty
            list if no matching issues exist.
        """
        return self._issues.get(issue_type, []).copy()

    def get_all_issues(self) -> list[ValidationIssue]:
        """Retrieve all recorded validation issues.

        Returns:
            A combined list of validation issues grouped
            by their category.
        """
        all_issues: list[ValidationIssue] = []

        for issues in self._issues.values():
            all_issues.extend(issues)

        return all_issues

    def get_issue_count(self) -> int:
        """Calculate the total number of validation issues.

        Returns:
            Total number of individual validation issues
            across all categories.
        """
        return sum(
            len(issues) for issues in self._issues.values()
        )
