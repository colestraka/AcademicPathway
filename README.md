# Academic Pathway Optimizer

A full-stack academic planning application that generates, validates, and optimizes multi-semester degree plans using graph algorithms, constraint-based scheduling, and multi-objective optimization.

**Python | FastAPI | SQLite | JavaScript | HTML | CSS | Pytest**

## Overview

Academic Pathway Optimizer helps college students create efficient academic plans while satisfying degree requirements, course prerequisites, semester availability, graduation deadlines, and credit constraints.

The application provides two planning approaches: a greedy generation algorithm for efficient scheduling and a recursive optimization algorithm that explores alternative schedules based on configurable student preferences.

An interactive web interface allows users to manage student profiles, explore courses and degree programs, generate academic plans, compare algorithms, and save results.

## Motivation

Planning a college education can be challenging, particularly for students pursuing multiple majors or minors.

This project was developed to explore how computer science concepts, including graph theory, data structures, search algorithms, optimization, and database design, can be applied to a practical academic planning problem.

## Features

### Student and Academic Management

- Create, edit, and delete student profiles.
- Track completed coursework.
- Support multiple majors, minors, and degree programs.
- Browse and filter the course catalog.
- Explore degree requirements.
- Configure graduation deadlines and semester credit limits.

### Academic Planning

- Automatically generate multi-semester academic plans.
- Resolve direct and indirect course prerequisites.
- Enforce semester-specific course availability.
- Enforce semester credit constraints.
- Detect scheduling conflicts and duplicate courses.
- Evaluate projected degree requirement completion.
- Provide structured validation results.

### Plan Optimization

- Explore alternative academic schedules.
- Customize six optimization objectives.
- Compare greedy and optimized academic plans.
- Display optimization scores and individual penalties.
- Report search statistics and cache performance.
- Configure search limits.
- Report whether the modeled search completed.

### Web Application

- Interactive dashboard.
- Student management interface.
- Searchable course catalog.
- Degree program explorer.
- Academic planning workspace.
- Side-by-side algorithm comparison.
- Saved academic plan management.
- Responsive interface and structured error handling.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Core application and algorithms |
| FastAPI | REST API and backend communication |
| Pydantic | Request and response validation |
| SQLite | Relational database persistence |
| HTML5 | Frontend structure |
| CSS3 | Styling and responsive layouts |
| JavaScript | Frontend interaction and API communication |
| Pytest | Automated unit and integration testing |
| pytest-cov | Statement and branch coverage |
| Git and GitHub | Version control |

## Application Architecture

The application follows a layered architecture that separates domain modeling, algorithm implementation, database persistence, business logic, and presentation.

```mermaid
flowchart TD
    A[Web Interface] --> B[FastAPI REST API]
    B --> C[Academic Planning Service]
    C --> D[Planning Algorithms]
    C --> E[Repositories]
    D --> F[Domain Models]
    E --> F
    E --> G[SQLite Database]
```

| Layer | Responsibility |
|---|---|
| Models | Academic domain objects and business constraints |
| Algorithms | Prerequisite analysis, generation, validation, and optimization |
| Database | SQLite connections and relational schema |
| Repositories | Database operations and object reconstruction |
| Services | Coordination of planning algorithms and persistence |
| API | HTTP endpoints and data serialization |
| Frontend | User interaction and academic plan visualization |

### Project Structure

```text
AcademicPathway/
├── algorithms/
├── api/
│   ├── routes/
│   └── schemas/
├── database/
├── docs/
├── frontend/
│   ├── assets/
│   ├── css/
│   └── js/
│       ├── components/
│       └── pages/
├── models/
├── repositories/
├── services/
├── tests/
├── main.py
├── database_demo.py
├── seed_database.py
├── requirements.txt
└── README.md
```

## Algorithms and Technical Implementation

### Prerequisite Graph

Course prerequisites are represented using a directed graph with forward and reverse adjacency structures.

Implemented graph operations include:

- Depth-first search (DFS).
- Direct and indirect prerequisite retrieval.
- Dependent course analysis.
- Circular dependency detection.
- Topological sorting using Kahn's algorithm.
- Memoized longest prerequisite chain analysis.

Standard graph traversal and topological sorting operate in O(V + E) time, where V represents courses and E represents prerequisite relationships.

Dictionaries and sets provide efficient graph representation, membership checking, and course retrieval.

### Greedy Plan Generation

The greedy planning algorithm generates academic schedules by selecting courses that contribute toward outstanding degree requirements.

The generation process:

1. Identify unsatisfied degree requirements.
2. Determine mandatory courses.
3. Resolve missing prerequisites.
4. Score elective and credit requirement candidates.
5. Select courses based on normalized requirement contributions.
6. Prioritize courses according to prerequisite chains and availability.
7. Schedule eligible courses within semester credit constraints.
8. Validate the resulting academic plan.

The greedy approach provides a computationally efficient baseline but does not guarantee a globally optimal schedule.

### Academic Plan Optimization

The optimization engine uses recursive backtracking to explore alternative semester schedules and identify valid plans with lower weighted penalty scores.

Implemented optimization techniques include:

- Immutable search states.
- Recursive backtracking.
- Feasible semester combination generation.
- Constraint-based pruning.
- Branch-and-bound optimization.
- Memoized feasibility analysis.
- Deterministic course ordering.
- Configurable search-state budgets.
- Independent validation of candidate plans.

Constraint pruning eliminates branches that cannot satisfy remaining academic requirements. Branch-and-bound eliminates branches whose estimated lower-bound score cannot improve the best solution found.

Optimality is reported within the implemented search model when the search completes successfully. If the search budget is exhausted, the optimizer reports the best valid solution found, if one exists.

### Multi-Objective Scoring

Academic plans are evaluated using six configurable objectives.

| Objective | Purpose |
|---|---|
| Early graduation | Reduce the number of semesters required |
| Workload balance | Encourage consistent semester credit loads |
| Additional courses | Favor fewer additional courses |
| Additional credits | Favor fewer additional credits |
| Heavy workloads | Penalize high semester credit utilization |
| Graduation alignment | Finish closer to the desired graduation date |

Each objective produces a normalized penalty between 0 and 1.

The overall score is calculated as a weighted average:

```text
Weighted Score = Sum(Weight × Penalty) / Sum(Weights)
```

When all objective weights are zero, the overall score is zero.

Lower scores represent more desirable academic plans according to the selected preferences.

Course and credit penalties serve as proxies for minimizing additional coursework rather than directly measuring unnecessary courses.

### Algorithm Comparison

The application supports side-by-side comparison of greedy and optimized academic plans.

Comparison results include:

- Number of semesters.
- Number of scheduled courses.
- Total planned credits.
- Academic plan validity.
- Weighted optimization scores.
- Percentage score improvement when defined.
- Search completion and performance statistics.

Additional optimization benchmark documentation is available in the [Optimization Benchmarks](docs/OPTIMIZATION_BENCHMARKS.md) document.

## Database Design

SQLite provides persistent storage through a modular repository layer.

Stored academic information includes:

- Courses and prerequisite relationships.
- Course availability and requirement classifications.
- Student profiles and completed coursework.
- Degree programs and degree requirements.
- Academic plans and semester schedules.

The persistence layer uses relational tables, foreign key constraints, cascading deletion, transactional operations, and object reconstruction.

Repository classes separate database operations from the core planning algorithms.

## REST API

The backend exposes REST endpoints using FastAPI and JSON-based communication.

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | API health check |
| GET | `/app` | Web application |
| GET | `/courses` | Retrieve all courses |
| GET | `/courses/{course_id}` | Retrieve a course |
| GET | `/programs` | Retrieve degree programs |
| GET | `/programs/{program_id}` | Retrieve a degree program |
| GET | `/students` | Retrieve all students |
| GET | `/students/{student_id}` | Retrieve a student |
| POST | `/students` | Create a student |
| PUT | `/students/{student_id}` | Update a student |
| DELETE | `/students/{student_id}` | Delete a student |
| GET | `/students/{student_id}/plans` | Retrieve saved student plans |
| GET | `/plans/{plan_id}` | Retrieve an academic plan |
| DELETE | `/plans/{plan_id}` | Delete an academic plan |
| POST | `/plans/{plan_id}/validate` | Validate an academic plan |
| POST | `/plans/generate` | Generate an academic plan |
| POST | `/plans/optimize` | Optimize an academic plan |
| POST | `/plans/compare` | Compare planning algorithms |

Interactive API documentation is automatically generated using OpenAPI and Swagger UI.

## Getting Started

### Prerequisites

- Python 3.14
- Git
- A modern web browser

### 1. Clone the Repository

```bash
git clone https://github.com/colestraka/AcademicPathway.git
cd AcademicPathway
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Initialize the Database

Populate the SQLite database with demonstration academic data.

```bash
python seed_database.py
```

### 5. Start the Application

```bash
python -m uvicorn api.app:app --reload
```

### 6. Open the Application

| Resource | URL |
|---|---|
| Web Application | http://127.0.0.1:8000/app |
| API Root | http://127.0.0.1:8000/ |
| Swagger UI | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health Check | http://127.0.0.1:8000/health |

## Additional Demonstrations

### In-Memory Planning Demonstration

Run the planning algorithms without database persistence.

```bash
python main.py
```

### Database-Backed Demonstration

Initialize demonstration data, generate an academic plan, save it to SQLite, and retrieve it for validation.

```bash
python database_demo.py
```

## Application Screenshots

### Student Management

Create and manage student profiles, completed coursework, graduation targets, and semester credit constraints.

![Student Management](docs/screenshots/students.png)

### Academic Planner

Configure academic requirements, select planning algorithms, and customize six optimization objectives.

![Academic Planner](docs/screenshots/planner.png)

### Algorithm Comparison

Compare greedy and branch-and-bound planning results using weighted optimization scores, semester counts, course totals, and credit distributions.

![Algorithm Comparison](docs/screenshots/comparison.png)

### Saved Academic Plans

Retrieve, visualize, validate, and manage academic plans stored in the SQLite database.

![Saved Academic Plans](docs/screenshots/saved-plans.png)


## Automated Testing

The project uses Pytest for automated unit and integration testing.

The test suite evaluates domain models, graph algorithms, scheduling constraints, optimization behavior, database repositories, application services, and REST API endpoints.

### Testing Results

| Metric | Result |
|---|---:|
| Passing tests | 1,735 |
| Failed tests | 0 |
| Overall Python coverage | 96% |
| Statements analyzed | 2,099 |
| Observed execution time | 8.55 seconds |

### Core Algorithm Coverage

| Component | Coverage |
|---|---:|
| Prerequisite Graph | 100% |
| Plan Validator | 100% |
| Plan Scorer | 100% |
| Plan Generator | 99% |
| Plan Optimizer | 99% |

Coverage includes statement and branch analysis across the Python application packages. Frontend JavaScript is not included in these coverage measurements.

### Run Tests

```bash
python -m pytest -q
```

### Run Coverage Analysis

```bash
python -m pytest --cov=models --cov=algorithms --cov=database --cov=repositories --cov=services --cov=api --cov-branch --cov-report=term-missing -q
```

## Software Engineering Practices

The project emphasizes readability, maintainability, correctness, and separation of concerns.

Development practices include:

- PEP 8 Python coding conventions.
- Google-style docstrings.
- Function and method type hints.
- Object-oriented programming.
- Abstract classes and polymorphism.
- Immutable dataclasses.
- Dependency injection.
- Repository and service design patterns.
- Defensive copying and input validation.
- Reusable test fixtures and parameterized tests.
- Incremental development and descriptive Git commits.

## Current Limitations

- The application uses fictional demonstration academic data.
- University catalog and student information system integrations are not implemented.
- Authentication and authorization are not implemented.
- The application is intended for local demonstration and development.
- API planning requests support a maximum horizon of 20 semesters.
- API optimization requests currently support catalogs containing at most 16 courses.
- API optimization requests support a maximum search budget of 100,000 states.
- Search-state limits do not guarantee a fixed execution time.
- Optimization guarantees apply only within the implemented search model.
- Frontend functionality has been manually tested rather than covered by an automated browser test suite.

## Future Improvements

Potential extensions include:

- Real university course catalog integration.
- Improved optimization scalability.
- Support for alternative prerequisite structures.
- Additional academic scheduling constraints.
- User authentication and authorization.
- Automated frontend testing.
- Academic plan export functionality.
- Production deployment.

## Author

**Cole Straka**

Computer Science and Music Performance student at Gustavus Adolphus College.

GitHub: [colestraka](https://github.com/colestraka)
