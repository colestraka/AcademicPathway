/**
 * Provide an interface for validating saved academic plans.
 */

import { api } from "../api.js";


/**
 * Create a form for selecting degree programs and
 * validating a saved academic plan.
 *
 * @param {Object} plan - Saved academic plan.
 * @param {Function} onValidated - Validation result callback.
 * @returns {Promise<HTMLElement>} Validation panel.
 */
export async function createPlanValidationPanel(
    plan,
    onValidated
) {
    const panel = document.createElement("section");
    panel.className = "panel";

    const heading = document.createElement("h2");
    heading.textContent = "Validate academic plan";

    const description = document.createElement("p");
    description.textContent =
        "Select the degree programs this plan should satisfy.";

    const form = document.createElement("form");

    const fieldset = document.createElement("fieldset");
    fieldset.className = "course-fieldset";

    const legend = document.createElement("legend");
    legend.textContent = "Degree programs";

    fieldset.append(legend);

    const errorMessage = document.createElement("p");
    errorMessage.className = "form-error";
    errorMessage.setAttribute("role", "alert");

    const submitButton = document.createElement("button");
    submitButton.type = "submit";
    submitButton.className = "button-primary";
    submitButton.textContent = "Validate plan";
    submitButton.disabled = true;

    form.append(fieldset, errorMessage, submitButton);
    panel.append(heading, description, form);

    try {
        const programs = await api.getPrograms();

        for (const program of programs) {
            const label = document.createElement("label");
            label.className = "course-option";

            const checkbox = document.createElement("input");
            checkbox.type = "checkbox";
            checkbox.name = "program_ids";
            checkbox.value = program.program_id;

            const text = document.createElement("span");
            text.textContent =
                `${program.name} (${program.program_type})`;

            label.append(checkbox, text);
            fieldset.append(label);
        }

        if (programs.length === 0) {
            errorMessage.textContent =
                "No degree programs are available.";
        } else {
            submitButton.disabled = false;
        }

    } catch (error) {
        errorMessage.textContent =
            `Unable to load degree programs: ${error.message}`;
    }

    form.addEventListener("submit", async event => {
        event.preventDefault();

        errorMessage.textContent = "";

        const formData = new FormData(form);
        const programIds = formData.getAll("program_ids");

        if (programIds.length === 0) {
            errorMessage.textContent =
                "Select at least one degree program.";
            return;
        }

        submitButton.disabled = true;
        fieldset.disabled = true;
        submitButton.textContent = "Validating...";

        try {
            const result = await api.validatePlan(
                plan.plan_id,
                programIds
            );

            // Do not display results on an inactive page.
            if (!panel.isConnected) {
                return;
            }

            onValidated(result);

        } catch (error) {
            errorMessage.textContent =
                `Validation failed: ${error.message}`;

        } finally {
            submitButton.disabled = false;
            fieldset.disabled = false;
            submitButton.textContent = "Validate plan";
        }
    });

    return panel;
}