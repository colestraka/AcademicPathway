/**
 * Human-readable descriptions of optimization penalties.
 */
const PENALTY_LABELS = {
    early_graduation_penalty: "Early graduation",
    workload_balance_penalty: "Workload balance",
    unnecessary_courses_penalty: "Additional courses",
    unnecessary_credits_penalty: "Additional credits",
    heavy_workload_penalty: "Heavy workload",
    graduation_date_penalty: "Graduation target"
};


/**
 * Create an individual optimization statistic.
 *
 * @param {string} label - Statistic description.
 * @param {string|number} value - Statistic value.
 * @returns {HTMLElement} Statistic card.
 */
function createOptimizationStat(label, value) {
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
 * Create a visual representation of an optimization penalty.
 *
 * @param {string} label - Penalty description.
 * @param {number} penalty - Normalized penalty between 0 and 1.
 * @returns {HTMLElement} Penalty visualization.
 */
function createPenaltyBar(label, penalty) {
    const field = document.createElement("div");
    field.className = "penalty-field";

    const header = document.createElement("div");
    header.className = "penalty-header";

    const description = document.createElement("span");
    description.textContent = label;

    const value = document.createElement("span");
    value.className = "penalty-value";
    value.textContent = penalty.toFixed(4);

    header.append(description, value);

    const progress = document.createElement("div");
    progress.className = "penalty-progress";

    const fill = document.createElement("div");
    fill.className = "penalty-progress-fill";

    fill.style.width = `${penalty * 100}%`;

    progress.append(fill);

    field.append(header, progress);

    return field;
}

/**
 * Create a summary of the optimization search.
 *
 * @param {Object} result - Optimization API response.
 * @returns {HTMLElement} Search statistics section.
 */
function createSearchStatistics(result) {
    const section = document.createElement("div");
    section.className = "optimization-statistics";

    const heading = document.createElement("h3");
    heading.textContent = "Search statistics";

    const statistics = document.createElement("div");
    statistics.className = "optimization-stat-grid";

    statistics.append(
        createOptimizationStat(
            "States explored",
            result.states_explored.toLocaleString()
        ),

        createOptimizationStat(
            "Valid plans found",
            result.valid_plans_found.toLocaleString()
        ),

        createOptimizationStat(
            "Cache hits",
            result.cache_hits.toLocaleString()
        ),

        createOptimizationStat(
            "Cache misses",
            result.cache_misses.toLocaleString()
        ),

        createOptimizationStat(
            "Cache hit rate",
            `${result.cache_hit_rate.toFixed(2)}%`
        ),

        createOptimizationStat(
            "Search completed",
            result.search_completed ? "Yes" : "No"
        )
    );

    section.append(heading, statistics);

    return section;
}

/**
 * Display optimization scores and search statistics.
 *
 * @param {HTMLElement} container - Results container.
 * @param {Object} result - Optimization API response.
 */
export function renderOptimizationResults(container, result) {
    const panel = document.createElement("section");
    panel.className = "panel optimization-results";

    const header = document.createElement("div");
    header.className = "panel-header";

    const heading = document.createElement("h2");
    heading.textContent = "Optimization Results";

    const status = document.createElement("span");

    if (result.is_optimal) {
        status.className = "plan-status-valid";
        status.textContent = "Optimal within search model";

    } else if (result.is_successful) {
        status.className = "optimization-status-warning";
        status.textContent = "Best plan found";

    } else {
        status.className = "plan-status-invalid";
        status.textContent = "No valid plan found";
    }

    header.append(heading, status);

    panel.append(header);

    if (result.score !== null) {
        const scoreSection = document.createElement("div");
        scoreSection.className = "optimization-score";

        const scoreLabel = document.createElement("p");
        scoreLabel.textContent = "Weighted optimization score";

        const scoreValue = document.createElement("h3");
        scoreValue.textContent =
            result.score.weighted_score.toFixed(6);

        const explanation = document.createElement("p");
        explanation.textContent =
            "Lower scores represent better plans under the selected preferences.";

        scoreSection.append(
            scoreLabel,
            scoreValue,
            explanation
        );

        const penalties = document.createElement("div");
        penalties.className = "optimization-penalties";

        const penaltyHeading = document.createElement("h3");
        penaltyHeading.textContent = "Individual penalties";

        penalties.append(penaltyHeading);

        for (const [key, label] of Object.entries(
            PENALTY_LABELS
        )) {
            penalties.append(
                createPenaltyBar(label, result.score[key])
            );
        }

        panel.append(scoreSection, penalties);
    }

    panel.append(createSearchStatistics(result));

    if (!result.search_completed) {
        const warning = document.createElement("p");
        warning.className = "plan-warning";

        warning.textContent =
            "The search reached its state limit. " +
            "A better academic plan may still exist.";

        panel.append(warning);
    }

    if (!result.is_successful) {
        const message = document.createElement("p");
        message.className = "plan-warning";

        message.textContent = result.search_completed
            ? "No valid academic plan was found within the modeled search space."
            : "No valid academic plan was found before the search limit was reached.";

        panel.append(message);
    }

    container.append(panel);
}