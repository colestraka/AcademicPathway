-- Store the core information for each academic course.
CREATE TABLE IF NOT EXISTS courses (
    course_id TEXT NOT NULL PRIMARY KEY,
    name TEXT NOT NULL,
    credits REAL NOT NULL,

    CHECK (length(trim(course_id)) > 0),
    CHECK (length(trim(name)) > 0),
    CHECK (credits >= 0)
);


-- Store prerequisite relationships between courses.
CREATE TABLE IF NOT EXISTS course_prerequisites (
    course_id TEXT NOT NULL,
    prerequisite_id TEXT NOT NULL,

    PRIMARY KEY (course_id, prerequisite_id),

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE CASCADE,

    FOREIGN KEY (prerequisite_id)
        REFERENCES courses(course_id)
        ON DELETE RESTRICT,

    CHECK (course_id <> prerequisite_id)
);


-- Store the semesters in which each course is offered.
CREATE TABLE IF NOT EXISTS course_availability (
    course_id TEXT NOT NULL,
    semester TEXT NOT NULL,

    PRIMARY KEY (course_id, semester),

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE CASCADE,

    CHECK (semester IN ('Fall', 'Spring'))
);


-- Store requirement tags associated with courses.
CREATE TABLE IF NOT EXISTS course_requirements (
    course_id TEXT NOT NULL,
    requirement_tag TEXT NOT NULL,

    PRIMARY KEY (course_id, requirement_tag),

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE CASCADE,

    CHECK (length(trim(requirement_tag)) > 0)
);


-- Improve queries that search for dependent courses.
CREATE INDEX IF NOT EXISTS idx_prerequisite_id
    ON course_prerequisites(prerequisite_id);


-- Store student profiles and academic planning preferences.
CREATE TABLE IF NOT EXISTS students (
    student_id TEXT NOT NULL PRIMARY KEY,
    name TEXT NOT NULL,
    graduation_year INTEGER NOT NULL,
    graduation_semester TEXT NOT NULL,
    min_credits_per_semester REAL NOT NULL,
    max_credits_per_semester REAL NOT NULL,

    CHECK (length(trim(student_id)) > 0),
    CHECK (length(trim(name)) > 0),
    CHECK (graduation_year > 0),
    CHECK (graduation_semester IN ('Fall', 'Spring')),
    CHECK (min_credits_per_semester >= 0),
    CHECK (max_credits_per_semester > 0),
    CHECK (
        min_credits_per_semester <= max_credits_per_semester
    )
);


-- Store each student's declared majors.
CREATE TABLE IF NOT EXISTS student_majors (
    student_id TEXT NOT NULL,
    major TEXT NOT NULL,

    PRIMARY KEY (student_id, major),

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CHECK (length(trim(major)) > 0)
);


-- Store each student's declared minors.
CREATE TABLE IF NOT EXISTS student_minors (
    student_id TEXT NOT NULL,
    minor TEXT NOT NULL,

    PRIMARY KEY (student_id, minor),

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CHECK (length(trim(minor)) > 0)
);


-- Store courses that students have already completed.
CREATE TABLE IF NOT EXISTS student_completed_courses (
    student_id TEXT NOT NULL,
    course_id TEXT NOT NULL,

    PRIMARY KEY (student_id, course_id),

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE RESTRICT
);


-- Improve queries that search for students by completed course.
CREATE INDEX IF NOT EXISTS idx_completed_course_id
    ON student_completed_courses(course_id);


-- Store academic majors, minors, and general education programs.
CREATE TABLE IF NOT EXISTS degree_programs (
    program_id TEXT NOT NULL PRIMARY KEY,
    name TEXT NOT NULL,
    program_type TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',

    CHECK (length(trim(program_id)) > 0),
    CHECK (length(trim(name)) > 0),
    CHECK (
        program_type IN (
            'Major',
            'Minor',
            'General Education'
        )
    )
);


-- Store the different types of degree requirements.
CREATE TABLE IF NOT EXISTS degree_requirements (
    program_id TEXT NOT NULL,
    requirement_id TEXT NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    requirement_type TEXT NOT NULL,
    min_courses INTEGER,
    min_credits REAL,

    PRIMARY KEY (program_id, requirement_id),

    FOREIGN KEY (program_id)
        REFERENCES degree_programs(program_id)
        ON DELETE CASCADE,

    CHECK (length(trim(requirement_id)) > 0),
    CHECK (length(trim(name)) > 0),

    CHECK (
        requirement_type IN (
            'REQUIRED',
            'ELECTIVE',
            'CREDIT'
        )
    ),

    -- Ensure each requirement has the appropriate attributes.
    CHECK (
        (
            requirement_type = 'REQUIRED'
            AND min_courses IS NULL
            AND min_credits IS NULL
        )
        OR
        (
            requirement_type = 'ELECTIVE'
            AND min_courses IS NOT NULL
            AND min_courses > 0
            AND min_credits IS NULL
        )
        OR
        (
            requirement_type = 'CREDIT'
            AND min_courses IS NULL
            AND min_credits IS NOT NULL
            AND min_credits > 0
        )
    )
);


-- Associate requirements with required or eligible courses.
CREATE TABLE IF NOT EXISTS degree_requirement_courses (
    program_id TEXT NOT NULL,
    requirement_id TEXT NOT NULL,
    course_id TEXT NOT NULL,

    PRIMARY KEY (
        program_id,
        requirement_id,
        course_id
    ),

    FOREIGN KEY (program_id, requirement_id)
        REFERENCES degree_requirements(
            program_id,
            requirement_id
        )
        ON DELETE CASCADE,

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE RESTRICT
);


-- Improve queries that locate requirements referencing a course.
CREATE INDEX IF NOT EXISTS idx_requirement_course_id
    ON degree_requirement_courses(course_id);


-- Store academic plans associated with students.
CREATE TABLE IF NOT EXISTS academic_plans (
    plan_id TEXT NOT NULL PRIMARY KEY,
    student_id TEXT NOT NULL,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE,

    CHECK (length(trim(plan_id)) > 0)
);


-- Store individual semesters within academic plans.
CREATE TABLE IF NOT EXISTS semester_plans (
    plan_id TEXT NOT NULL,
    year INTEGER NOT NULL,
    semester TEXT NOT NULL,
    min_credits REAL NOT NULL,
    max_credits REAL NOT NULL,

    PRIMARY KEY (plan_id, year, semester),

    FOREIGN KEY (plan_id)
        REFERENCES academic_plans(plan_id)
        ON DELETE CASCADE,

    CHECK (year > 0),
    CHECK (semester IN ('Fall', 'Spring')),
    CHECK (min_credits >= 0),
    CHECK (max_credits > 0),
    CHECK (min_credits <= max_credits)
);


-- Associate courses with individual semester plans.
CREATE TABLE IF NOT EXISTS semester_plan_courses (
    plan_id TEXT NOT NULL,
    year INTEGER NOT NULL,
    semester TEXT NOT NULL,
    course_id TEXT NOT NULL,

    PRIMARY KEY (
        plan_id,
        year,
        semester,
        course_id
    ),

    FOREIGN KEY (plan_id, year, semester)
        REFERENCES semester_plans(
            plan_id,
            year,
            semester
        )
        ON DELETE CASCADE,

    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
        ON DELETE RESTRICT
);


-- Improve queries that retrieve plans for a student.
CREATE INDEX IF NOT EXISTS idx_plan_student_id
    ON academic_plans(student_id);


-- Improve queries that locate scheduled courses.
CREATE INDEX IF NOT EXISTS idx_scheduled_course_id
    ON semester_plan_courses(course_id);