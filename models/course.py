class Course:
    def __init__(self, course_id: str, name: str, credits: float,
                 prerequisites: list[str], requirements: list[str],
                 offered_semesters: list[str]):
        self.course_id = course_id
        self.name = name
        self.credits = credits
        self.prerequisites = prerequisites
        self.requirements = requirements
        self.offered_semesters = offered_semesters

    def is_offered(self, semester: str) -> bool:
        return semester in self.offered_semesters

    def has_prerequisites(self) -> bool:
        return len(self.prerequisites) > 0

    def prerequisites_met(self, completed_courses: set[str]) -> bool:
        for prereq in self.prerequisites:
            if prereq not in completed_courses:
                return False

        return True

