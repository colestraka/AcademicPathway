"""Entry point for the Academic Pathway Optimizer.

Currently demonstrates core academic planning models using sample
course data. This module will eventually serve as the application's
entry point.
"""

from models.course import Course

# Create sample courses for demonstrating academic planning functionality.
course1 = Course(
    course_id="MCS-101",
    name="Computer Science I",
    credits=4.0,
    prerequisites=[],
    requirements=["Computer Science"],
    offered_semesters=["Fall", "Spring"]
)

course2 = Course(
    course_id="MCS-102",
    name="Computer Science II",
    credits=4.0,
    prerequisites=["MCS-101"],
    requirements=["Computer Science"],
    offered_semesters=["Spring"]
)

print(course1.name)
print(course1.prerequisites)

print(course2.name)
print(course2.prerequisites)


# Demonstrate course availability across different semesters.
print(course1.is_offered("Fall"))
print(course1.is_offered("Spring"))
print(course2.is_offered("Fall"))
print(course2.is_offered("Spring"))

# Demonstrate prerequisite detection for individual courses.
print(course1.has_prerequisites())
print(course2.has_prerequisites())

# Evaluate course eligibility using different sets of completed courses.
print(course1.prerequisites_met(set()))
print(course2.prerequisites_met(set()))
print(course2.prerequisites_met({"MCS-101"}))
print(course2.prerequisites_met({"MCS-150"}))
print(course2.prerequisites_met({"MCS-101", "MCS-150"}))

from models.degree_program import DegreeProgram, ProgramType
from models.degree_requirement import (
    RequiredCourseRequirement,
    ElectiveRequirement,
    CreditRequirement
)


def main():
    """Demonstrate degree program construction."""

    program = DegreeProgram(
        program_id="CS-MAJOR",
        name="Computer Science",
        program_type=ProgramType.MAJOR
    )

    core = RequiredCourseRequirement(
        "CS-CORE",
        "Core Courses",
        {"MCS-101", "MCS-102", "MCS-201"}
    )

    electives = ElectiveRequirement(
        "CS-ELECTIVES",
        "Electives",
        {"MCS-301", "MCS-302", "MCS-303"},
        2
    )

    credits = CreditRequirement(
        "CS-CREDITS",
        "Minimum Credits",
        {
            "MCS-101", "MCS-102", "MCS-201",
            "MCS-301", "MCS-302", "MCS-303"
        },
        20.0
    )

    program.add_requirement(core)
    program.add_requirement(electives)
    program.add_requirement(credits)

    print(f"Program: {program.name}")
    print(f"Type: {program.program_type.value}")

    print("\nRequirements:")

    for requirement in program.get_all_requirements():
        print(
            f"{requirement.requirement_id}: "
            f"{requirement.name}"
        )

    print(
        "\nContains CS-CORE:",
        program.contains_requirement("CS-CORE")
    )

    print(
        "Contains CS-UNKNOWN:",
        program.contains_requirement("CS-UNKNOWN")
    )


if __name__ == "__main__":
    main()