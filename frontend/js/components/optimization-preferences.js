/**
 * Default optimization weights used by the planning interface.
 */
const DEFAULT_PREFERENCES = {
    early_graduation_weight: 4,
    workload_balance_weight: 4,
    unnecessary_courses_weight: 5,
    unnecessary_credits_weight: 5,
    heavy_workload_weight: 3,
    graduation_date_weight: 2
};


/**
 * Human-readable descriptions of optimization preferences.
 */
const PREFERENCE_LABELS = {
    early_graduation_weight: "Graduate as early as possible",
    workload_balance_weight: "Balance semester workloads",
    unnecessary_courses_weight: "Minimize unnecessary courses",
    unnecessary_credits_weight: "Minimize unnecessary credits",
    heavy_workload_weight: "Avoid heavy workloads",
    graduation_date_weight: "Finish close to graduation target"
};


/**
 * Create a slider for an individual optimization preference.
 *
 * @param {string} name - Preference identifier.
 * @param {string} label - Human-readable description.
 * @param {number} defaultValue - Initial preference weight.
 * @returns {HTMLElement} Preference control.
 */
function createPreferenceSlider(name, label, defaultValue) {
    const field = document.createElement("label");
    field.className = "preference-field";

    const header = document.createElement("div");
    header.className = "preference-header";

    const description = document.createElement("span");
    description.textContent = label;

    const value = document.createElement("span");
    value.className = "preference-value";
    value.textContent = `${defaultValue}/5`;

    const slider = document.createElement("input");

    slider.type = "range";
    slider.name = name;
    slider.min = "0";
    slider.max = "5";
    slider.step = "1";
    slider.value = defaultValue;

    // Keep the displayed weight synchronized with the slider.
    slider.addEventListener("input", () => {
        value.textContent = `${slider.value}/5`;
    });

    header.append(description, value);
    field.append(header, slider);

    return field;
}


/**
 * Render adjustable optimization preferences.
 *
 * @param {HTMLElement} container - Preferences container.
 */
export function renderOptimizationPreferences(container) {
    container.replaceChildren();

    for (const [name, defaultValue] of Object.entries(
        DEFAULT_PREFERENCES
    )) {
        container.append(
            createPreferenceSlider(
                name,
                PREFERENCE_LABELS[name],
                defaultValue
            )
        );
    }

    const resetButton = document.createElement("button");

    resetButton.type = "button";
    resetButton.className = "button-secondary";
    resetButton.textContent = "Reset defaults";

    resetButton.addEventListener("click", () => {
        renderOptimizationPreferences(container);
    });

    container.append(resetButton);
}


/**
 * Extract optimization weights from submitted form data.
 *
 * @param {FormData} formData - Planning form data.
 * @returns {Object} Optimization preferences.
 */
export function getOptimizationPreferences(formData) {
    const preferences = {};

    for (const name of Object.keys(DEFAULT_PREFERENCES)) {
        preferences[name] = Number(formData.get(name));
    }

    return preferences;
}