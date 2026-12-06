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