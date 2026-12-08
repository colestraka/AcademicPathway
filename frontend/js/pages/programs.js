import { api } from "../api.js";


/**
 * Describe the completion criteria for a degree requirement.
 *
 * @param {Object} requirement - Requirement returned by the API.
 * @returns {string} Human-readable completion criteria.
 */
function describeRequirement(requirement) {
    switch (requirement.requirement_type) {
        case "REQUIRED":
            return "Complete all listed courses.";

        case "ELECTIVE":
            return `Complete at least ${requirement.min_courses} courses.`;

        case "CREDIT":
            return `Earn at least ${requirement.min_credits} credits.`;

        default:
            return "Unknown requirement type.";
    }
}


/**
 * Create a visual representation of a degree requirement.
 *
 * @param {Object} requirement - Degree requirement.
 * @param {Map} courseMap - Courses indexed by course ID.
 * @returns {HTMLElement} Requirement information.
 */
function createRequirementCard(requirement, courseMap) {
    const card = document.createElement("div");
    card.className = "requirement-card";

    const header = document.createElement("div");
    header.className = "requirement-header";

    const name = document.createElement("h4");
    name.textContent = requirement.name;

    const type = document.createElement("span");
    type.className = "requirement-type";
    type.textContent = requirement.requirement_type;

    header.append(name, type);

    const description = document.createElement("p");
    description.textContent = requirement.description;

    const criteria = document.createElement("p");
    criteria.className = "requirement-criteria";
    criteria.textContent = describeRequirement(requirement);

    const courseList = document.createElement("ul");
    courseList.className = "requirement-course-list";

    // Resolve course identifiers into readable course names.
    for (const courseId of requirement.course_ids) {
        const course = courseMap.get(courseId);
        const item = document.createElement("li");

        item.textContent = course
            ? `${courseId} — ${course.name} (${course.credits} credits)`
            : courseId;

        courseList.append(item);
    }

    card.append(
        header,
        description,
        criteria,
        courseList
    );

    return card;
}

/**
 * Create a card containing a degree program and its requirements.
 *
 * @param {Object} program - Degree program returned by the API.
 * @param {Map} courseMap - Courses indexed by identifier.
 * @returns {HTMLElement} Degree program card.
 */
function createProgramCard(program, courseMap) {
    const card = document.createElement("article");
    card.className = "program-card";

    const header = document.createElement("div");
    header.className = "program-card-header";

    const identity = document.createElement("div");

    const name = document.createElement("h3");
    name.textContent = program.name;

    const identifier = document.createElement("p");
    identifier.className = "program-id";
    identifier.textContent = program.program_id;

    identity.append(name, identifier);

    const type = document.createElement("span");
    type.className = "program-type";
    type.textContent = program.program_type;

    header.append(identity, type);

    const description = document.createElement("p");
    description.className = "program-description";
    description.textContent = program.description;

    // Use an expandable section to keep the page manageable.
    const details = document.createElement("details");
    details.className = "program-requirements";

    const summary = document.createElement("summary");
    summary.textContent =
        `Degree requirements (${program.requirements.length})`;

    const requirements = document.createElement("div");
    requirements.className = "requirement-list";

    for (const requirement of program.requirements) {
        requirements.append(
            createRequirementCard(requirement, courseMap)
        );
    }

    details.append(summary, requirements);

    card.append(header, description, details);

    return card;
}

/**
 * Load and display available degree programs.
 *
 * @param {HTMLElement} container - Application page container.
 */
export async function renderProgramsPage(container) {
    container.innerHTML = `
        <div class="page-heading">
            <h1>Degree Programs</h1>
            <p>
                Explore majors, minors, and academic requirements.
            </p>
        </div>

        <section class="panel">

            <div class="panel-header">
                <h2>Available programs</h2>
                <span id="program-result-count"></span>
            </div>

            <div class="catalog-filters">

                <label class="form-field catalog-search">
                    Search programs
                    <input
                        type="search"
                        id="program-search"
                        placeholder="Search by program name or ID..."
                    >
                </label>

                <label class="form-field">
                    Program type
                    <select id="program-type-filter">
                        <option value="">All programs</option>
                        <option value="Major">Majors</option>
                        <option value="Minor">Minors</option>
                        <option value="General Education">
                            General Education
                        </option>
                    </select>
                </label>

            </div>

            <div id="program-list" class="program-list">
                <p>Loading degree programs...</p>
            </div>

        </section>
    `;

    const programList = container.querySelector("#program-list");

    const resultCount = container.querySelector(
        "#program-result-count"
    );

    const searchInput = container.querySelector(
        "#program-search"
    );

    const typeFilter = container.querySelector(
        "#program-type-filter"
    );

    try {
        // Retrieve independent resources concurrently.
        const [programs, courses] = await Promise.all([
            api.getPrograms(),
            api.getCourses()
        ]);

        if (!programList.isConnected) {
            return;
        }

        // Index courses for efficient requirement lookups.
        const courseMap = new Map(
            courses.map(course => [course.course_id, course])
        );

        /**
         * Filter programs and refresh the displayed results.
         */
        function updateResults() {
            const query = searchInput.value.trim().toLowerCase();
            const selectedType = typeFilter.value;

            const filteredPrograms = programs.filter(program => {
                const matchesSearch =
                    program.name.toLowerCase().includes(query) ||
                    program.program_id.toLowerCase().includes(query);

                const matchesType =
                    selectedType === "" ||
                    program.program_type === selectedType;

                return matchesSearch && matchesType;
            });

            resultCount.textContent =
                `Showing ${filteredPrograms.length} ` +
                `of ${programs.length} programs`;

            programList.replaceChildren();

            if (filteredPrograms.length === 0) {
                const message = document.createElement("p");
                message.className = "empty-state";

                message.textContent =
                    "No degree programs match your search.";

                programList.append(message);
                return;
            }

            for (const program of filteredPrograms) {
                programList.append(
                    createProgramCard(program, courseMap)
                );
            }
        }

        searchInput.addEventListener("input", updateResults);
        typeFilter.addEventListener("change", updateResults);

        updateResults();

    } catch (error) {
        programList.textContent =
            `Unable to load degree programs: ${error.message}`;
    }
}