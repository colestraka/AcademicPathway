/**
 * Create a visual card representing a scheduled course.
 *
 * @param {Object} course - Scheduled course information.
 * @returns {HTMLElement} Course card.
 */
function createScheduledCourse(course) {
    const card = document.createElement("div");
    card.className = "scheduled-course";

    const header = document.createElement("div");
    header.className = "scheduled-course-header";

    const identifier = document.createElement("span");
    identifier.className = "course-id";
    identifier.textContent = course.course_id;

    const credits = document.createElement("span");
    credits.className = "course-credits";
    credits.textContent = `${course.credits} credits`;

    const name = document.createElement("p");
    name.className = "scheduled-course-name";
    name.textContent = course.name;

    header.append(identifier, credits);
    card.append(header, name);

    return card;
}


/**
 * Create a semester card containing its scheduled courses.
 *
 * @param {Object} semester - Semester plan information.
 * @returns {HTMLElement} Semester card.
 */
function createSemesterCard(semester) {
    const card = document.createElement("article");
    card.className = "semester-card";

    const header = document.createElement("div");
    header.className = "semester-card-header";

    const title = document.createElement("h3");
    title.textContent =
        `${semester.semester} ${semester.year}`;

    const credits = document.createElement("span");
    credits.className = "semester-credit-count";

    credits.textContent =
        `${semester.total_credits} / ${semester.max_credits} credits`;

    header.append(title, credits);

    // Calculate how much semester credit capacity is used.
    const utilization = Math.min(
        100,
        Math.max(
            0,
            semester.total_credits / semester.max_credits * 100
        )
    );

    const progress = document.createElement("div");
    progress.className = "semester-progress";

    const fill = document.createElement("div");
    fill.className = "semester-progress-fill";
    fill.style.width = `${utilization}%`;

    progress.append(fill);

    const courses = document.createElement("div");
    courses.className = "scheduled-course-list";

    for (const course of semester.courses) {
        courses.append(createScheduledCourse(course));
    }

    if (semester.courses.length === 0) {
        const message = document.createElement("p");
        message.textContent = "No courses scheduled.";
        courses.append(message);
    }

    card.append(header, progress, courses);

    return card;
}

/**
 * Create a summary statistic for an academic plan.
 *
 * @param {string} label - Statistic description.
 * @param {number} value - Statistic value.
 * @returns {HTMLElement} Summary card.
 */
function createSummaryStat(label, value) {
    const card = document.createElement("div");
    card.className = "plan-summary-stat";

    const description = document.createElement("p");
    description.textContent = label;

    const number = document.createElement("h3");
    number.textContent = value;

    card.append(description, number);

    return card;
}


/**
 * Create an overview of the academic plan.
 *
 * @param {Object} plan - Academic plan.
 * @returns {HTMLElement} Plan summary.
 */
function createPlanSummary(plan) {
    const summary = document.createElement("div");
    summary.className = "plan-summary-grid";

    // Count scheduled course entries across all semesters.
    const courseCount = plan.semesters.reduce(
        (total, semester) => total + semester.courses.length,
        0
    );

    summary.append(
        createSummaryStat("Semesters", plan.semester_count),
        createSummaryStat("Courses", courseCount),
        createSummaryStat("Total credits", plan.total_credits)
    );

    return summary;
}

/**
 * Display validation issues associated with an academic plan.
 *
 * @param {Object} validation - Plan validation result.
 * @returns {HTMLElement} Validation summary.
 */
function createValidationSummary(validation) {
    const section = document.createElement("section");
    section.className = "plan-validation";

    const heading = document.createElement("h3");
    heading.textContent = "Plan validation";

    section.append(heading);

    if (validation.is_valid) {
        const message = document.createElement("p");

        message.className = "validation-success";
        message.textContent = "All validation checks passed.";

        section.append(message);

        return section;
    }

    const message = document.createElement("p");
    message.className = "validation-error";

    message.textContent =
        `${validation.issue_count} validation issue(s) found.`;

    const issues = document.createElement("ul");
    issues.className = "validation-issue-list";

    for (const issue of validation.issues) {
        const item = document.createElement("li");
        item.textContent = issue.message;

        issues.append(item);
    }

    section.append(message, issues);

    return section;
}

/**
 * Render an academic plan and its optional validation results.
 *
 * @param {HTMLElement} container - Output container.
 * @param {Object} plan - Academic plan.
 * @param {Object|null} validation - Optional validation result.
 */
export function renderAcademicPlan(
    container,
    plan,
    validation = null
) {
    const panel = document.createElement("section");
    panel.className = "panel academic-plan";

    const header = document.createElement("div");
    header.className = "panel-header";

    const title = document.createElement("h2");
    title.textContent = "Academic Plan";

    header.append(title);

    if (validation !== null) {
        const status = document.createElement("span");

        status.className = validation.is_valid
            ? "plan-status-valid"
            : "plan-status-invalid";

        status.textContent = validation.is_valid
            ? "Valid plan"
            : "Invalid plan";

        header.append(status);
    }

    const semesters = document.createElement("div");
    semesters.className = "semester-grid";

    for (const semester of plan.semesters) {
        semesters.append(createSemesterCard(semester));
    }

    if (plan.semesters.length === 0) {
        const message = document.createElement("p");
        message.textContent = "No semesters scheduled.";
        semesters.append(message);
    }

    panel.append(
        header,
        createPlanSummary(plan),
        semesters
    );

    if (validation !== null) {
        panel.append(createValidationSummary(validation));
    }

    container.replaceChildren(panel);
}