/**
 * Display and manage previously saved academic plans.
 */

import { api } from "../api.js";

import {
    renderAcademicPlan
} from "../components/plan-view.js";

import {
    createPlanValidationPanel
} from "../components/plan-validation.js";

/**
 * Populate the student selection dropdown.
 *
 * @param {HTMLSelectElement} select - Student dropdown.
 * @param {Object[]} students - Available student profiles.
 */
function populateStudents(select, students) {
    for (const student of students) {
        const option = document.createElement("option");

        option.value = student.student_id;

        option.textContent =
            `${student.name} (${student.student_id})`;

        select.append(option);
    }
}

/**
 * Create a summary card for a saved academic plan.
 *
 * @param {Object} plan - Saved academic plan.
 * @param {Function} onView - Callback for viewing the plan.
 * @param {Function} onDelete - Callback for deleting the plan.
 * @returns {HTMLElement} Saved plan card.
 */
function createSavedPlanCard(plan, onView, onDelete) {
    const card = document.createElement("article");
    card.className = "saved-plan-card";

    const heading = document.createElement("h3");
    heading.textContent = plan.plan_id;

    const student = document.createElement("p");
    student.className = "saved-plan-student";
    student.textContent = `Student: ${plan.student_id}`;

    const summary = document.createElement("div");
    summary.className = "saved-plan-summary";

    const semesters = document.createElement("p");
    semesters.textContent =
        `Semesters: ${plan.semester_count}`;

    const credits = document.createElement("p");
    credits.textContent =
        `Total credits: ${plan.total_credits}`;

    const courseCount = plan.semesters.reduce(
        (total, semester) => total + semester.courses.length,
        0
    );

    const courses = document.createElement("p");
    courses.textContent = `Total courses: ${courseCount}`;

    summary.append(semesters, credits, courses);

    const actions = document.createElement("div");
    actions.className = "saved-plan-actions";

    const viewButton = document.createElement("button");
    viewButton.type = "button";
    viewButton.className = "button-primary";
    viewButton.textContent = "View plan";

    viewButton.addEventListener("click", () => {
        onView(plan.plan_id);
    });

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "button-danger";
    deleteButton.textContent = "Delete";

    deleteButton.addEventListener("click", () => {
        onDelete(plan.plan_id);
    });

    actions.append(viewButton, deleteButton);

    card.append(heading, student, summary, actions);

    return card;
}


/**
 * Display the saved academic plans page.
 *
 * @param {HTMLElement} container - Application page container.
 */
export async function renderSavedPlansPage(container) {
    container.innerHTML = `
        <div class="page-heading">
            <h1>Saved Academic Plans</h1>

            <p>
                View and manage previously generated
                academic pathways.
            </p>
        </div>

        <section class="panel">
            <div class="panel-header">
                <h2>Select a student</h2>
            </div>

            <label class="form-field">
                Student

                <select id="saved-plans-student" disabled>
                    <option value="">
                        Select a student
                    </option>
                </select>
            </label>

            <p
                id="saved-plans-error"
                class="form-error"
                role="alert"
            ></p>
        </section>

        <section class="panel">
            <div class="panel-header">
                <h2>Saved plans</h2>

                <span id="saved-plans-count"></span>
            </div>

            <div id="saved-plans-list">
                <p class="empty-state">
                    Select a student to view saved plans.
                </p>
            </div>
        </section>

        <div id="saved-plan-details"></div>
    `;

    const studentSelect = container.querySelector(
        "#saved-plans-student"
    );

    const errorMessage = container.querySelector(
        "#saved-plans-error"
    );

    const plansList = container.querySelector(
    "#saved-plans-list"
);

const plansCount = container.querySelector(
    "#saved-plans-count"
);

const planDetails = container.querySelector(
    "#saved-plan-details"
);

// Track requests so outdated responses cannot overwrite
// results for a newly selected student.
let requestId = 0;

let viewRequestId = 0;

/**
 * Delete a saved academic plan after user confirmation.
 *
 * @param {string} planId - Academic plan identifier.
 */
async function deleteSavedPlan(planId) {
    const confirmed = window.confirm(
        `Are you sure you want to delete ${planId}?\n\n` +
        "This action cannot be undone."
    );

    if (!confirmed) {
        return;
    }

    const currentRequest = requestId;

    errorMessage.textContent = "";

    try {
        await api.deletePlan(planId);

        // Avoid updating the page if the selected
        // student has changed during deletion.
        if (
            currentRequest !== requestId ||
            !plansList.isConnected
        ) {
            return;
        }

        await loadSavedPlans();

    } catch (error) {
        if (
            currentRequest !== requestId ||
            !plansList.isConnected
        ) {
            return;
        }

        errorMessage.textContent =
            `Unable to delete academic plan: ${error.message}`;
    }
}


/**
 * Retrieve and display an individual saved academic plan
 * with its validation interface.
 *
 * @param {string} planId - Academic plan identifier.
 */
async function viewSavedPlan(planId) {
    const currentViewRequest = ++viewRequestId;
    const currentStudentRequest = requestId;

    errorMessage.textContent = "";
    planDetails.replaceChildren();

    const loading = document.createElement("p");
    loading.className = "empty-state";
    loading.textContent = "Loading academic plan...";

    planDetails.append(loading);


    /**
     * Determine whether this request is still active.
     *
     * @returns {boolean} Whether the request is current.
     */
    function isCurrentRequest() {
        return (
            currentViewRequest === viewRequestId &&
            currentStudentRequest === requestId &&
            planDetails.isConnected
        );
    }

    try {
        const plan = await api.getPlan(planId);

        if (!isCurrentRequest()) {
            return;
        }

        // Keep the plan and validation interface separate
        // so rendering the plan does not remove the form.
        const planContainer = document.createElement("div");

        const validationPanel =
            await createPlanValidationPanel(
                plan,
                validationResult => {
                    if (!isCurrentRequest()) {
                        return;
                    }

                    renderAcademicPlan(
                        planContainer,
                        plan,
                        validationResult
                    );
                }
            );

        if (!isCurrentRequest()) {
            return;
        }

        renderAcademicPlan(planContainer, plan);

        planDetails.replaceChildren(
            planContainer,
            validationPanel
        );

        planDetails.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });

    } catch (error) {
        if (!isCurrentRequest()) {
            return;
        }

        planDetails.replaceChildren();

        errorMessage.textContent =
            `Unable to load academic plan: ${error.message}`;
    }
}

/**
 * Retrieve and display plans for the selected student.
 */
async function loadSavedPlans() {
    const currentRequest = ++requestId;
    const studentId = studentSelect.value;

    errorMessage.textContent = "";
    plansCount.textContent = "";
    plansList.replaceChildren();
    planDetails.replaceChildren();

    const message = document.createElement("p");
    message.className = "empty-state";

    if (!studentId) {
        message.textContent =
            "Select a student to view saved plans.";

        plansList.append(message);
        return;
    }

    message.textContent = "Loading saved plans...";
    plansList.append(message);

    try {
        const plans = await api.getStudentPlans(studentId);

        // Ignore outdated requests and inactive pages.
        if (
            currentRequest !== requestId ||
            !plansList.isConnected
        ) {
            return;
        }

        plansList.replaceChildren();

        plansCount.textContent =
            `${plans.length} saved plan${plans.length === 1 ? "" : "s"}`;

        if (plans.length === 0) {
            message.textContent =
                "This student has no saved academic plans.";

            plansList.append(message);
            return;
        }

        for (const plan of plans) {
            plansList.append(
                createSavedPlanCard(
                    plan,
                    viewSavedPlan,
                    deleteSavedPlan
                )
            );
        }

    } catch (error) {
        if (
            currentRequest !== requestId ||
            !plansList.isConnected
        ) {
            return;
        }

        plansList.replaceChildren();

        errorMessage.textContent =
            `Unable to load saved plans: ${error.message}`;
    }
}

// Reload saved plans whenever the selected student changes.
studentSelect.addEventListener(
    "change",
    loadSavedPlans
);

    try {
        const students = await api.getStudents();

        // Avoid modifying a page that is no longer active.
        if (!studentSelect.isConnected) {
            return;
        }

        populateStudents(studentSelect, students);

        if (students.length === 0) {
            errorMessage.textContent =
                "Create a student profile first.";

            return;
        }

        studentSelect.disabled = false;

    } catch (error) {
        errorMessage.textContent =
            `Unable to load students: ${error.message}`;
    }
}