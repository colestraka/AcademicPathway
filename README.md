# Academic Pathway Optimizer

## Overview

Academic Pathway Optimizer is an academic planning application designed to help college students create efficient multi-semester degree plans while satisfying academic requirements, course prerequisites, course availability, and credit constraints.

## Motivation

Planning a college education can be challenging, particularly for students pursuing multiple majors or minors. This project aims to simplify academic planning through automated scheduling and optimization algorithms.

## Planned Features

- Course catalog management
- Prerequisite validation
- Semester credit management
- Multi-semester academic plan generation
- Course availability validation
- Academic requirement tracking
- Schedule optimization
- Interactive web interface

## Planned Technologies

- Python
- SQLite
- FastAPI
- HTML, CSS, and JavaScript
- Pytest
- Git and GitHub

## Development Standards

This project follows software engineering practices focused on
readability, maintainability, correctness, and scalability.

- PEP 8 Python coding conventions
- Google-style docstrings
- Type hints for function parameters and return values
- Meaningful comments explaining non-obvious logic
- Separation of concerns and modular architecture
- Automated unit testing with Pytest
- Reusable test fixtures
- Incremental development and descriptive Git commits

## Project Status

Currently in development.

### Automated Testing

The project uses pytest for automated unit and integration testing.

| Component | Tests |
|---|---:|
| Course | 6 |
| CourseCatalog | 18 |
| PrerequisiteGraph | 48 |
| Student | 41 |
| DegreeRequirement | 46 |
| DegreeProgram | 39 |
| SemesterPlan | 59 |
| AcademicPlan | 64 |
| ValidationResult | 18 |
| PlanValidator | 31 |
| PlanGenerator | 192 |
| PlanGenerationResult | 12 |
| OptimizationPreferences | 99 |
| PlanScore | 146 |
| PlanScorer | 229 |
| SearchState | 101 |
| PlanOptimizer | 373 |
| OptimizationResult | 26 |
| **Total** | **1,548** |

### Completed
- Initial project setup and GitHub integration
- Organized project package structure
- Implemented Course class with type hints
- Semester availability checking
- Prerequisite detection and eligibility checking
- Automated unit testing with Pytest
- Six passing unit tests covering core Course functionality
- Refactored unit tests using reusable Pytest fixtures

- Course catalog management using hash-based dictionaries
- Course insertion, retrieval, and removal
- Duplicate course ID prevention
- Semester availability filtering
- Academic requirement filtering
- Prerequisite-based course eligibility
- Shared Pytest fixtures using conftest.py
- 24 automated unit tests

### Prerequisite Graph
- Directed graph representation of course prerequisites.
- Forward and reverse adjacency lists using dictionaries and sets.
- Validation of missing prerequisite references.
- Direct prerequisite and dependent course retrieval.
- Recursive depth-first search for indirect prerequisites.
- Circular dependency detection using DFS.
- Topological sorting using Kahn's algorithm.
- Efficient queue operations using collections.deque.
- O(V + E) graph traversal and topological sorting.
- Automated testing of graph algorithms and edge cases.

### Student Model
- Support for multiple majors and minors.
- Completed course tracking using sets.
- Custom graduation year and semester.
- Configurable minimum and maximum semester credit limits.
- Constructor validation and input normalization.
- Defensive copying of mutable collections.
- Major, minor, and completed course management.
- Completed credit calculation through CourseCatalog integration.
- Efficient completed course membership checks.

### Degree Requirements
- Abstract base class defining a shared requirement interface.
- Inheritance and polymorphic requirement evaluation.
- Required course requirements using set subsets.
- Elective requirements using set intersection.
- Credit requirements using CourseCatalog integration.
- Constructor validation and defensive copying.
- Abstract method enforcement.
- Extensible architecture following the Open-Closed Principle.

### Degree Program Management

- Supports majors, minors, and general education programs.
- Uses enumerations to represent academic program types.
- Stores degree requirements in a dictionary for efficient retrieval.
- Supports adding, removing, and retrieving degree requirements.
- Evaluates program completion through polymorphic requirement evaluation.
- Identifies satisfied and unsatisfied requirements.
- Calculates requirement completion percentages.
- Validates course references and credit requirement feasibility.
- Uses inheritance to share common validation logic.
- Follows the Single Responsibility and Open-Closed principles.

### Semester Planning

- Represents individual academic semesters and calendar years.
- Stores scheduled courses using dictionaries.
- Prevents duplicate course scheduling within a semester.
- Enforces semester-specific course availability.
- Enforces maximum credit limits during course scheduling.
- Dynamically calculates total credits and remaining capacity.
- Validates minimum and maximum credit requirements.
- Supports intermediate schedules for future backtracking algorithms.
- Separates course eligibility checks from schedule modification.
- Includes comprehensive input validation and error handling.

### Academic Planning

- Supports multi-semester academic plans.
- Uses composite dictionary keys for efficient semester retrieval.
- Implements custom chronological sorting.
- Supports semester addition, removal, and retrieval.
- Dynamically calculates total planned credits.
- Retrieves unique scheduled course identifiers.
- Locates courses across multiple semesters.
- Determines which courses are scheduled before a specified semester.
- Supports multiple alternative plans for individual students.
- Includes comprehensive unit testing and input validation.

### Academic Plan Validation

The PlanValidator evaluates multi-semester academic plans
against academic constraints and produces structured
validation results.

Supported validation rules:
- Student and academic plan association
- Graduation deadlines
- Semester credit limits
- Course existence and semester availability
- Duplicate course detection
- Previously completed course detection
- Prerequisite satisfaction and chronological ordering
- Projected degree requirement completion

Implementation concepts:
- Dependency injection
- Encapsulation and abstraction
- Single Responsibility Principle
- Enumerations and immutable dataclasses
- Set operations and efficient membership checks
- Shallow copying and state preservation
- Polymorphic degree requirement evaluation
- Structured validation reporting

## Automatic Academic Plan Generation

The planning engine automatically generates multi-semester
academic plans based on student records, degree requirements,
course prerequisites, semester availability, graduation
deadlines, and credit constraints.

The generation algorithm utilizes:

- Directed prerequisite graphs
- Depth-first search (DFS)
- Memoization
- Greedy course selection
- Normalized requirement contribution scoring
- Prerequisite chain analysis
- Multi-criteria scheduling priorities
- Deterministic sorting
- Independent plan validation

Generated plans include scheduled courses, semester credit
totals, unscheduled courses, validation issues, and overall
generation success.

The current implementation establishes a greedy scheduling
baseline. Future optimization will explore alternative
schedules and improve solution quality.

## Academic Plan Optimization

The Academic Pathway Optimizer supports two approaches
to academic planning:

- Greedy academic plan generation
- Recursive backtracking optimization

The greedy algorithm prioritizes computational efficiency
and quickly generates academic plans using prerequisite
relationships, course availability, and degree requirements.

The optimization algorithm explores alternative academic
pathways to identify the best-scoring valid plan according
to configurable student preferences.

### Optimization Features

- Recursive backtracking
- Immutable search states
- Configurable objective weights
- Normalized multi-objective scoring
- Deterministic tie-breaking
- Semester combination generation
- Credit constraint enforcement
- Prerequisite enforcement
- Multiple degree program support
- Configurable search limits
- Search completion and optimality reporting
- Search performance statistics

### Optimization Objectives

Academic plans are evaluated using six configurable
objectives:

1. Early graduation
2. Balanced semester workloads
3. Minimization of additional courses
4. Minimization of additional credits
5. Reduced heavy semester workloads
6. Alignment with desired graduation dates

Each objective produces a normalized penalty between
0 and 1. A weighted average determines the overall
optimization score, with lower scores representing
more desirable academic plans.

### Search Limitations

The current optimizer uses recursive backtracking
to explore feasible semester combinations.

Optimality is guaranteed within the defined search
space when the search completes successfully.

Large course catalogs may require significant
computational resources. Additional constraint pruning,
memoization, and branch-and-bound techniques are planned
to improve search efficiency.

## Database Persistence

Academic Pathway uses SQLite to persist academic information
through a modular repository layer.

Supported persistent entities:

- Courses and prerequisite relationships
- Course availability and requirement classifications
- Student profiles and completed coursework
- Degree programs and polymorphic degree requirements
- Academic plans and semester schedules

The repository layer supports CRUD operations, foreign key
constraints, cascading deletion, and transactional updates.

## REST API

The Academic Pathway Optimizer provides a REST API built with FastAPI, connecting the academic planning engine to external clients through standardized JSON requests and responses.

### API Features

- Course catalog retrieval
- Degree program and requirement retrieval
- Student management through CRUD operations
- Academic plan retrieval and deletion
- Academic plan validation
- Automatic academic plan generation
- Configurable academic plan optimization
- SQLite-backed persistence
- Pydantic request and response validation
- Interactive OpenAPI documentation
- Automated API integration testing

### Running the API

Install project dependencies:

```bash
python -m pip install -r requirements.txt
```

Initialize and populate the database with demonstration data:

```bash
python seed_database.py
```

Start the development server:

```bash
python -m uvicorn api.app:app --reload
```

### API Documentation

| Resource | URL |
|---|---|
| API Root | http://127.0.0.1:8000/ |
| Health Check | http://127.0.0.1:8000/health |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | API health check |
| GET | `/courses` | Retrieve all courses |
| GET | `/courses/{course_id}` | Retrieve a course |
| GET | `/programs` | Retrieve all degree programs |
| GET | `/programs/{program_id}` | Retrieve a degree program |
| GET | `/students` | Retrieve all students |
| GET | `/students/{student_id}` | Retrieve a student |
| POST | `/students` | Create a student |
| PUT | `/students/{student_id}` | Update a student |
| DELETE | `/students/{student_id}` | Delete a student |
| GET | `/students/{student_id}/plans` | Retrieve a student's saved plans |
| GET | `/plans/{plan_id}` | Retrieve an academic plan |
| DELETE | `/plans/{plan_id}` | Delete an academic plan |
| POST | `/plans/{plan_id}/validate` | Validate an academic plan |
| POST | `/plans/generate` | Generate an academic plan |
| POST | `/plans/optimize` | Optimize an academic plan |

### Current Limitations

- The application uses demonstration academic data.
- Authentication and authorization are not yet implemented.
- The API is intended for local development.
- Planning requests support a maximum horizon of 20 semesters.
- API optimization requests currently support catalogs containing at most 16 courses and a maximum search budget of 100,000 states.
- Optimization limits do not guarantee a fixed execution time.
- Larger academic catalogs will require additional optimization improvements.

## Application Architecture

| Layer | Responsibility |
|---|---|
| Models | Academic domain objects |
| Algorithms | Planning, validation, and optimization |
| Database | SQLite connections and relational schema |
| Repositories | Persistent storage and object reconstruction |
| Services | Coordination of planning and persistence |
| API | HTTP communication (planned) |
| Frontend | Interactive user interface (planned) |

## Running the Application

### In-Memory Demonstration

```bash
python main.py
```

### Database-Backed Demonstration

```bash
python database_demo.py
```

The database-backed demonstration initializes a SQLite
database, populates sample academic information, generates
an academic plan, saves it, and retrieves it for validation.


### Up Next
- Multi-semester plan generation
- Schedule optimization
- SQLite database integration
- FastAPI backend
- Web-based user interface

## Author

Cole Straka