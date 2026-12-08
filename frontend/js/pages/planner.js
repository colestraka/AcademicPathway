import { api } from "../api.js";

import { renderAcademicPlan } from "../components/plan-view.js";

import {
    renderOptimizationPreferences,
    getOptimizationPreferences
} from "../components/optimization-preferences.js";

import {
    renderOptimizationResults
} from "../components/optimization-view.js";

import {
    renderComparisonResults
} from "../components/comparison-view.js";
/**
 * Generate a unique identifier for an academic plan.
 *
 * @returns {string} Unique plan identifier.
 */
function generatePlanId() {
    return `PLAN-${crypto.randomUUID()}`;
}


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
 * Create selectable degree program checkboxes.
 *
 * @param {HTMLElement} container - Program options container.
 * @param {Object[]} programs - Available degree programs.
 */
function populatePrograms(container, programs) {
    for (const program of programs) {
        const label = document.createElement("label");
        label.className = "course-option";

        const checkbox = document.createElement("input");

        checkbox.type = "checkbox";
        checkbox.name = "program_ids";
        checkbox.value = program.program_id;

        const description = document.createElement("span");

        description.textContent =
            `${program.name} — ${program.program_type}`;

        label.append(checkbox, description);

        container.append(label);
    }
}

/**
 * Display the academic planning configuration form.
 *
 * @param {HTMLElement} container - Application page container.
 */
export async function renderPlannerPage(container) {
    container.innerHTML = `
        <div class="page-heading">
            <h1>Academic Planner</h1>
            <p>
                Generate a personalized academic pathway
                toward graduation.
            </p>
        </div>

        <section class="panel">

            <div class="panel-header">
                <h2>Planning configuration</h2>
            </div>

            <form id="planner-form">

                <div class="form-grid">

                    <label class="form-field planner-full-width">
                        Student
                        <select name="student_id" required>
                            <option value="">
                                Select a student
                            </option>
                        </select>
                    </label>

                    <label class="form-field">
                        Starting year
                        <input
                            type="number"
                            name="start_year"
                            min="1"
                            value="2027"
                            required
                        >
                    </label>

                    <label class="form-field">
                        Starting semester
                        <select name="start_semester">
                            <option value="Spring">Spring</option>
                            <option value="Fall">Fall</option>
                        </select>
                    </label>

                </div>

                <fieldset class="course-fieldset">
                    <legend>Degree programs</legend>

                    <div id="planner-program-options">
                        Loading degree programs...
                    </div>
                </fieldset>

                <fieldset class="course-fieldset">

    <fieldset class="course-fieldset">
    <legend>Planning method</legend>

    <label class="course-option">
        <input
            type="radio"
            name="planning_method"
            value="greedy"
            checked
        >
        Greedy generation
    </label>

    <label class="course-option">
        <input
            type="radio"
            name="planning_method"
            value="optimized"
        >
        Optimized generation
    </label>

    <label class="course-option">
        <input
            type="radio"
            name="planning_method"
            value="comparison"
        >
        Compare both algorithms
    </label>
</fieldset>


<fieldset
    id="optimization-settings"
    class="course-fieldset"
    hidden
>
    <legend>Optimization preferences</legend>

    <p class="form-hint">
        0 = Not important. 5 = Highest importance.
    </p>

    <div id="optimization-preferences"></div>

    <label class="form-field optimization-budget">
        Maximum search states

        <input
            type="number"
            name="max_states"
            min="1"
            max="100000"
            value="100000"
            required
        >
    </label>
</fieldset>


                <label class="course-option">
                    <input type="checkbox" name="save">
                    Save successful plan to database
                </label>

                <p
                    id="planner-error"
                    class="form-error"
                    role="alert"
                ></p>

                <div class="form-actions">
                    <button
                        type="submit"
                        class="button-primary"
                        disabled
                    >
                        Generate academic plan
                    </button>
                </div>

            </form>

        </section>

        <div id="planner-results"></div>
    `;

    const form = container.querySelector("#planner-form");

    const optimizationSettings = container.querySelector(
    "#optimization-settings"
);

    const preferencesContainer = container.querySelector(
        "#optimization-preferences"
    );

    renderOptimizationPreferences(preferencesContainer);

    const saveCheckbox = form.elements.save;

    /**
     * Update planning controls based on the selected method.
     */
    function updatePlanningMethod() {
        const method = form.elements.planning_method.value;

        const usesPreferences =
            method === "optimized" ||
            method === "comparison";

        optimizationSettings.hidden = !usesPreferences;
        optimizationSettings.disabled = !usesPreferences;

        // Comparisons are read-only operations.
        if (method === "comparison") {
            saveCheckbox.checked = false;
            saveCheckbox.disabled = true;
        } else {
            saveCheckbox.disabled = false;
        }
    }

    // Update controls when the planning method changes.
    for (const radio of form.querySelectorAll(
        'input[name="planning_method"]'
    )) {
        radio.addEventListener(
            "change",
            updatePlanningMethod
        );
    }

    // Initialize the controls.
    updatePlanningMethod();

    const studentSelect = form.elements.student_id;

    const programOptions = container.querySelector(
        "#planner-program-options"
    );

    const errorMessage = container.querySelector(
        "#planner-error"
    );

    const results = container.querySelector(
        "#planner-results"
    );

    const submitButton = form.querySelector(
        'button[type="submit"]'
    );

    try {
        const [students, programs] = await Promise.all([
            api.getStudents(),
            api.getPrograms()
        ]);

        // Avoid modifying a page that is no longer active.
        if (!form.isConnected) {
            return;
        }

        populateStudents(studentSelect, students);

        programOptions.replaceChildren();

        populatePrograms(programOptions, programs);

        if (students.length === 0) {
            errorMessage.textContent =
                "Create a student profile before generating a plan.";

            return;
        }

        if (programs.length === 0) {
            errorMessage.textContent =
                "No degree programs are available.";

            return;
        }

        submitButton.disabled = false;

    } catch (error) {
        errorMessage.textContent =
            `Unable to load planning data: ${error.message}`;

        return;
    }

        form.addEventListener("submit", async event => {
        event.preventDefault();

        errorMessage.textContent = "";

        const formData = new FormData(form);

        const method = formData.get("planning_method");

        const isOptimized = method === "optimized";
        const isComparison = method === "comparison";

        const configuration = {
            plan_id: generatePlanId(),
            student_id: formData.get("student_id"),
            program_ids: formData.getAll("program_ids"),
            start_year: Number(formData.get("start_year")),
            start_semester: formData.get("start_semester"),
            save: !isComparison && formData.has("save")
        };

        if (configuration.program_ids.length === 0) {
            errorMessage.textContent =
                "Select at least one degree program.";

            return;
        }

        // Both optimization and comparison require preferences.
        if (isOptimized || isComparison) {
            configuration.preferences =
                getOptimizationPreferences(formData);

            configuration.max_states =
                Number(formData.get("max_states"));
        }

        submitButton.disabled = true;

        if (isComparison) {
            submitButton.textContent = "Comparing...";

        } else if (isOptimized) {
            submitButton.textContent = "Optimizing...";

        } else {
            submitButton.textContent = "Generating...";
        }

        results.replaceChildren();

        try {
            let result;

            // Call the API endpoint for the selected method.
            if (isComparison) {
                result = await api.comparePlans(configuration);

            } else if (isOptimized) {
                result = await api.optimizePlan(configuration);

            } else {
                result = await api.generatePlan(configuration);
            }

            // Ignore results if the user navigated away.
            if (!results.isConnected) {
                return;
            }

            // Comparison responses have a different structure.
            if (isComparison) {
                renderComparisonResults(results, result);

                return;
            }

            if (result.plan !== null) {
                renderAcademicPlan(
                    results,
                    result.plan,
                    result.validation_result
                );
            }

            if (isOptimized) {
                renderOptimizationResults(results, result);

            } else if (result.unscheduled_courses.length > 0) {
                const warning = document.createElement("div");
                warning.className = "plan-warning";

                warning.textContent =
                    "Unscheduled courses: " +
                    result.unscheduled_courses.join(", ");

                results.append(warning);
            }

        } catch (error) {
            errorMessage.textContent = error.message;

        } finally {
            submitButton.disabled = false;

            submitButton.textContent =
                "Generate academic plan";
        }
    });
}