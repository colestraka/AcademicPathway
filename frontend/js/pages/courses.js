import { api } from "../api.js";


/**
 * Create a visual card representing an academic course.
 *
 * @param {Object} course - Course returned by the API.
 * @returns {HTMLElement} Course information card.
 */
function createCourseCard(course) {
    const card = document.createElement("article");
    card.className = "course-card";

    const header = document.createElement("div");
    header.className = "course-card-header";

    const courseId = document.createElement("span");
    courseId.className = "course-id";
    courseId.textContent = course.course_id;

    const credits = document.createElement("span");
    credits.className = "course-credits";
    credits.textContent = `${course.credits} credits`;

    header.append(courseId, credits);

    const name = document.createElement("h3");
    name.textContent = course.name;

    // Display semester availability as individual tags.
    const availability = document.createElement("div");
    availability.className = "course-tags";

    for (const semester of course.offered_semesters) {
        const tag = document.createElement("span");

        tag.className =
            `course-tag semester-${semester.toLowerCase()}`;

        tag.textContent = semester;

        availability.append(tag);
    }

    if (course.offered_semesters.length === 0) {
        availability.textContent = "Not currently offered";
    }

    const details = document.createElement("div");
    details.className = "course-details";

    const prerequisiteLabel = document.createElement("h4");
    prerequisiteLabel.textContent = "Prerequisites";

    const prerequisites = document.createElement("p");
    prerequisites.textContent =
        course.prerequisites.join(", ") || "None";

    const requirementLabel = document.createElement("h4");
    requirementLabel.textContent = "Requirements";

    const requirements = document.createElement("p");
    requirements.textContent =
        course.requirements.join(", ") || "None";

    details.append(
        prerequisiteLabel,
        prerequisites,
        requirementLabel,
        requirements
    );

    card.append(
        header,
        name,
        availability,
        details
    );

    return card;
}

/**
 * Filter courses according to the user's search criteria.
 *
 * @param {Object[]} courses - Complete course catalog.
 * @param {string} searchTerm - Course name or identifier.
 * @param {string} semester - Selected semester.
 * @param {string} requirement - Selected requirement.
 * @returns {Object[]} Courses matching every active filter.
 */
function filterCourses(
    courses,
    searchTerm,
    semester,
    requirement
) {
    const query = searchTerm.trim().toLowerCase();

    return courses.filter(course => {
        const matchesSearch =
            course.course_id.toLowerCase().includes(query) ||
            course.name.toLowerCase().includes(query);

        const matchesSemester =
            semester === "" ||
            course.offered_semesters.includes(semester);

        const matchesRequirement =
            requirement === "" ||
            course.requirements.includes(requirement);

        return (
            matchesSearch &&
            matchesSemester &&
            matchesRequirement
        );
    });
}

/**
 * Load and display the searchable course catalog.
 *
 * @param {HTMLElement} container - Page content container.
 */
export async function renderCoursesPage(container) {
    container.innerHTML = `
        <div class="page-heading">
            <h1>Course Catalog</h1>
            <p>Explore available courses and prerequisites.</p>
        </div>

        <section class="panel">

            <div class="panel-header">
                <h2>Available courses</h2>
                <span id="course-result-count"></span>
            </div>

            <div class="catalog-filters">

                <label class="form-field catalog-search">
                    Search courses
                    <input
                        type="search"
                        id="course-search"
                        placeholder="Search by course name or ID..."
                    >
                </label>

                <label class="form-field">
                    Semester
                    <select id="semester-filter">
                        <option value="">All semesters</option>
                        <option value="Fall">Fall</option>
                        <option value="Spring">Spring</option>
                    </select>
                </label>

                <label class="form-field">
                    Requirement
                    <select id="requirement-filter">
                        <option value="">All requirements</option>
                    </select>
                </label>

            </div>

            <div class="catalog-toolbar">
                <button
                    id="clear-filters"
                    class="button-secondary"
                >
                    Clear filters
                </button>
            </div>

            <div id="course-list" class="course-grid">
                <p>Loading courses...</p>
            </div>

        </section>
    `;

    const courseList = container.querySelector("#course-list");

    const resultCount = container.querySelector(
        "#course-result-count"
    );

    const searchInput = container.querySelector(
        "#course-search"
    );

    const semesterFilter = container.querySelector(
        "#semester-filter"
    );

    const requirementFilter = container.querySelector(
        "#requirement-filter"
    );

    const clearButton = container.querySelector(
        "#clear-filters"
    );

    try {
        const courses = await api.getCourses();

        // Ignore responses belonging to an inactive page.
        if (!courseList.isConnected) {
            return;
        }

        // Collect unique requirement tags from the catalog.
        const requirements = new Set();

        for (const course of courses) {
            for (const requirement of course.requirements) {
                requirements.add(requirement);
            }
        }

        // Populate the requirement filter dynamically.
        for (const requirement of [...requirements].sort()) {
            const option = document.createElement("option");

            option.value = requirement;
            option.textContent = requirement;

            requirementFilter.append(option);
        }

        /**
         * Apply active filters and update the displayed courses.
         */
        function updateResults() {
            const filteredCourses = filterCourses(
                courses,
                searchInput.value,
                semesterFilter.value,
                requirementFilter.value
            );

            resultCount.textContent =
                `Showing ${filteredCourses.length} ` +
                `of ${courses.length} courses`;

            courseList.replaceChildren();

            if (filteredCourses.length === 0) {
                const message = document.createElement("p");

                message.className = "empty-state";
                message.textContent =
                    "No courses match your search criteria.";

                courseList.append(message);
                return;
            }

            for (const course of filteredCourses) {
                courseList.append(createCourseCard(course));
            }
        }

        // Update results immediately when filters change.
        searchInput.addEventListener(
            "input",
            updateResults
        );

        semesterFilter.addEventListener(
            "change",
            updateResults
        );

        requirementFilter.addEventListener(
            "change",
            updateResults
        );

        clearButton.addEventListener("click", () => {
            searchInput.value = "";
            semesterFilter.value = "";
            requirementFilter.value = "";

            updateResults();
        });

        // Display the complete catalog initially.
        updateResults();

    } catch (error) {
        courseList.textContent =
            `Unable to load courses: ${error.message}`;
    }
}