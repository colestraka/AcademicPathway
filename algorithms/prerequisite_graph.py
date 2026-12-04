"""Defines a directed graph for academic prerequisite relationships."""

from models.course_catalog import CourseCatalog
from collections import deque

class PrerequisiteGraph:
    """Represents prerequisite relationships between academic courses.

    Edges point from prerequisite courses to dependent courses.

    Attributes:
        _adjacency (dict[str, set[str]]): Mapping of course IDs
            to their directly dependent course IDs.

        _reverse_adjacency (dict[str, set[str]]): Mapping of course
            IDs to their direct prerequisite course IDs.
    """

    def __init__(self, catalog: CourseCatalog) -> None:
        """Initialize a prerequisite graph from a course catalog.

        Args:
            catalog: Course catalog containing the courses and
                their prerequisite relationships.
        """
        self._adjacency: dict[str, set[str]] = {}

        # Reverse graph
        self._reverse_adjacency: dict[str, set[str]] = {}

        # Initialize every course as a vertex before creating edges.
        # Initialize all vertices in both graph representations.
        for course in catalog.get_all_courses():
            self._adjacency[course.course_id] = set()
            self._reverse_adjacency[course.course_id] = set()

        # Construct directed edges from prerequisites to dependents.
        for course in catalog.get_all_courses():
            for prerequisite in course.prerequisites:

                if prerequisite not in self._adjacency:
                    raise ValueError(
                        f"Course {course.course_id} references "
                        f"missing prerequisite {prerequisite}."
                     )

                self._adjacency[prerequisite].add(course.course_id)
                self._reverse_adjacency[course.course_id].add(prerequisite)

    def get_direct_dependents(self, course_id: str) -> set[str]:
        """Retrieve courses that directly depend on a given course.

        Args:
            course_id: Unique identifier of the prerequisite course.

        Returns:
            A set of directly dependent course IDs.

        Raises:
            ValueError: If the course does not exist in the graph.
        """
        if course_id not in self._adjacency:
            raise ValueError(f"Course {course_id} does not exist in graph.")

        return self._adjacency[course_id].copy()

    def get_direct_prerequisites(self, course_id: str) -> set[str]:
        """Retrieve the direct prerequisites of a course.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            A set of direct prerequisite course IDs.

        Raises:
            ValueError: If the course does not exist in the graph.
        """
        if course_id not in self._reverse_adjacency:
            raise ValueError(f"Course {course_id} does not exist in graph.")

        return self._reverse_adjacency[course_id].copy()

    def get_all_prerequisites(self, course_id: str) -> set[str]:
        """Retrieve all direct and indirect prerequisites of a course.

        Uses depth-first search to recursively explore prerequisite
        relationships while avoiding repeated visits.

        Args:
            course_id: Unique identifier of the course.

        Returns:
            A set of all direct and indirect prerequisite course IDs,
            excluding the original course.

        Raises:
            ValueError: If the course does not exist in the graph.
        """
        if course_id not in self._reverse_adjacency:
            raise ValueError(f"Course {course_id} does not exist in graph.")

        visited: set[str] = set()

        def dfs(current_course: str) -> None:
            """Recursively explore the prerequisites of a course."""
            visited.add(current_course)

            for prerequisite in self._reverse_adjacency[current_course]:
                # Avoid exploring courses that have already been visited.
                if prerequisite not in visited:
                    dfs(prerequisite)

        dfs(course_id)

        # Exclude the original course from its own prerequisites.
        visited.remove(course_id)

        return visited

    def has_cycle(self) -> bool:
        """Determine whether the prerequisite graph contains a cycle.

        Uses depth-first search to detect circular dependencies by
        distinguishing between courses currently being explored and
        courses that have been completely explored.

        Returns:
            True if the graph contains a cycle, otherwise False.
        """
        visiting: set[str] = set()
        visited: set[str] = set()

        def dfs(current_course: str) -> bool:
            """Recursively search for a cycle from the current course."""
            # Returning to an active course indicates a circular dependency.
            if current_course in visiting:
                return True

            # Completely explored courses do not need to be revisited.
            if current_course in visited:
                return False

            visiting.add(current_course)

            for dependent in self._adjacency[current_course]:
                if dfs(dependent):
                    return True

            # Mark the course as completely explored.
            visiting.remove(current_course)
            visited.add(current_course)

            return False

        # Check every component, including disconnected courses.
        for course_id in self._adjacency:
            if course_id not in visited:
                if dfs(course_id):
                    return True

        return False

    def topological_sort(self) -> list[str]:
        """Return a prerequisite-respecting ordering of all courses.

        Uses Kahn's algorithm to iteratively process courses with
        no remaining prerequisites.

        Returns:
            A list of course IDs ordered so that every prerequisite
            appears before its dependent courses.

        Raises:
            ValueError: If the prerequisite graph contains a cycle.
        """
        # Calculate the number of direct prerequisites for each course.
        in_degree: dict[str, int] = {
            course_id: len(prerequisites)
            for course_id, prerequisites
            in self._reverse_adjacency.items()
        }

        # Initialize the queue with courses that have no prerequisites.
        queue: deque[str] = deque()

        for course_id, degree in in_degree.items():
            if degree == 0:
                queue.append(course_id)

        ordering: list[str] = []

        # Process courses as their prerequisites are satisfied.
        while queue:
            current_course = queue.popleft()
            ordering.append(current_course)

            for dependent in self._adjacency[current_course]:
                in_degree[dependent] -= 1

                if in_degree[dependent] == 0:
                    queue.append(dependent)

        # Unprocessed courses indicate a circular dependency.
        if len(ordering) < len(self._adjacency):
            raise ValueError("Prerequisite graph contains a cycle.")

        return ordering

    def get_all_dependents(self, course_id: str) -> set[str]:
        """Retrieve all direct and indirect dependents of a course.

        Args:
            course_id: Unique identifier of the starting course.

        Returns:
            Set of course IDs that directly or indirectly
            depend on the specified course.

        Raises:
            ValueError: If the course does not exist in the graph.
        """
        if course_id not in self._adjacency:
            raise ValueError(
                f"Course {course_id} does not exist in graph."
            )

        visited: set[str] = set()

        def dfs(current_course: str) -> None:
            """Recursively explore dependent courses."""
            visited.add(current_course)

            for dependent in self._adjacency[current_course]:
                if dependent not in visited:
                    dfs(dependent)

        dfs(course_id)

        visited.remove(course_id)

        return visited

    def get_longest_dependent_path(
        self,
        course_id: str,
        remaining_courses: set[str]
    ) -> int:
        """Find the longest downstream prerequisite path.

        Uses depth-first search with memoization to calculate
        the longest path through remaining target courses.

        Args:
            course_id: ID of the starting course.
            remaining_courses: IDs of courses that may appear
                downstream in the path.

        Returns:
            Length of the longest downstream path, measured
            in edges.

        Raises:
            ValueError: If the starting course does not exist
                or a cycle is encountered during traversal.
        """
        if course_id not in self._adjacency:
            raise ValueError(
                f"Course {course_id} does not exist in graph."
            )

        memo: dict[str, int] = {}
        visiting: set[str] = set()

        def dfs(current_course: str) -> int:
            """Calculate and cache the longest downstream path."""
            if current_course in memo:
                return memo[current_course]

            if current_course in visiting:
                raise ValueError(
                    "Prerequisite graph contains a cycle."
                )

            visiting.add(current_course)

            longest_path = 0

            # Restrict traversal to remaining target courses.
            dependents = (
                self._adjacency[current_course]
                & remaining_courses
            )

            for dependent in dependents:
                path_length = 1 + dfs(dependent)

                longest_path = max(
                    longest_path,
                    path_length
                )

            visiting.remove(current_course)

            # Cache the result to avoid repeated calculations.
            memo[current_course] = longest_path

            return longest_path

        return dfs(course_id)