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