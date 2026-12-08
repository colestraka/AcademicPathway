/**
 * Render side-by-side comparisons of academic planning algorithms.
 */

import { renderAcademicPlan } from "./plan-view.js";


/**
 * Count the total number of courses in an academic plan.
 *
 * @param {Object} plan - Academic plan.
 * @returns {number} Total scheduled courses.
 */
function countCourses(plan) {
    return plan.semesters.reduce(
        (total, semester) => total + semester.courses.length,
        0
    );
}


/**
 * Create a comparison table cell.
 *
 * @param {string|number} value - Cell contents.
 * @param {string} tag - HTML element type.
 * @returns {HTMLElement} Table cell.
 */
function createCell(value, tag = "td") {
    const cell = document.createElement(tag);
    cell.textContent = value;

    return cell;
}


/**
 * Create a row comparing two academic plans.
 *
 * @param {string} label - Comparison metric.
 * @param {string|number} greedy - Greedy result.
 * @param {string|number} optimized - Optimized result.
 * @returns {HTMLElement} Comparison row.
 */
function createComparisonRow(label, greedy, optimized) {
    const row = document.createElement("tr");

    row.append(
        createCell(label, "th"),
        createCell(greedy),
        createCell(optimized)
    );

    return row;
}


/**
 * Format a weighted optimization score.
 *
 * @param {Object|null} score - Academic plan score.
 * @returns {string} Formatted score.
 */
function formatScore(score) {
    return score === null
        ? "N/A"
        : score.weighted_score.toFixed(6);
}


/**
 * Build a table comparing both planning algorithms.
 *
 * @param {Object} result - Comparison API response.
 * @returns {HTMLElement} Comparison table.
 */
function createComparisonTable(result) {
    const greedy = result.greedy_result;
    const optimized = result.optimized_result;

    const greedyPlan = greedy.plan;
    const optimizedPlan = optimized.plan;

    const table = document.createElement("table");
    table.className = "comparison-table";

    const header = document.createElement("thead");
    const headerRow = document.createElement("tr");

    headerRow.append(
        createCell("Metric", "th"),
        createCell("Greedy", "th"),
        createCell("Optimized", "th")
    );

    header.append(headerRow);

    const body = document.createElement("tbody");

    body.append(
        createComparisonRow(
            "Weighted score",
            formatScore(result.greedy_score),
            formatScore(optimized.score)
        ),

        createComparisonRow(
            "Semesters",
            greedyPlan.semester_count,
            optimizedPlan?.semester_count ?? "N/A"
        ),

        createComparisonRow(
            "Total courses",
            countCourses(greedyPlan),
            optimizedPlan
                ? countCourses(optimizedPlan)
                : "N/A"
        ),

        createComparisonRow(
            "Total credits",
            greedyPlan.total_credits,
            optimizedPlan?.total_credits ?? "N/A"
        ),

        createComparisonRow(
            "Successful plan",
            greedy.is_successful ? "Yes" : "No",
            optimized.is_successful ? "Yes" : "No"
        )
    );

    table.append(header, body);

    return table;
}


/**
 * Create a summary of the weighted score improvement.
 *
 * @param {number|null} improvement - Percentage improvement.
 * @returns {HTMLElement} Improvement summary.
 */
function createImprovementSummary(improvement) {
    const section = document.createElement("div");
    section.className = "comparison-improvement";

    const heading = document.createElement("h3");
    heading.textContent = "Weighted score improvement";

    const value = document.createElement("div");
    value.className = "comparison-improvement-value";

    const description = document.createElement("p");

    if (improvement === null) {
        value.textContent = "N/A";

        description.textContent =
            "A percentage improvement could not be calculated.";

    } else {
        value.textContent = `${improvement.toFixed(2)}%`;

        if (improvement > 0) {
            value.classList.add("improvement-positive");

            description.textContent =
                "The optimized plan has a lower weighted score.";

        } else if (improvement < 0) {
            value.classList.add("improvement-negative");

            description.textContent =
                "The greedy plan has a lower weighted score.";

        } else {
            description.textContent =
                "Both plans have identical weighted scores.";
        }
    }

    section.append(heading, value, description);

    return section;
}


/**
 * Render the results of comparing both planning algorithms.
 *
 * @param {HTMLElement} container - Results container.
 * @param {Object} result - Comparison API response.
 */
export function renderComparisonResults(container, result) {
    container.replaceChildren();

    const panel = document.createElement("section");
    panel.className = "panel comparison-results";

    const heading = document.createElement("h2");
    heading.textContent = "Academic Plan Comparison";

    const explanation = document.createElement("p");
    explanation.textContent =
        "Lower weighted scores indicate better plans " +
        "under the selected preferences.";

    panel.append(
        heading,
        explanation,
        createComparisonTable(result),
        createImprovementSummary(result.score_improvement)
    );

    container.append(panel);

    // Use separate containers so rendering one plan does
    // not overwrite the other plan.
    const plans = document.createElement("div");
    plans.className = "comparison-plan-grid";

    const greedyContainer = document.createElement("div");
    const optimizedContainer = document.createElement("div");

    const greedyHeading = document.createElement("h2");
    greedyHeading.textContent = "Greedy Plan";

    const optimizedHeading = document.createElement("h2");
    optimizedHeading.textContent = "Optimized Plan";

    const greedyContent = document.createElement("div");
    const optimizedContent = document.createElement("div");

    greedyContainer.append(
        greedyHeading,
        greedyContent
    );

    optimizedContainer.append(
        optimizedHeading,
        optimizedContent
    );

    renderAcademicPlan(
        greedyContent,
        result.greedy_result.plan,
        result.greedy_result.validation_result
    );

    if (result.greedy_result.unscheduled_courses.length > 0) {
        const warning = document.createElement("p");
        warning.className = "plan-warning";

        warning.textContent =
            "Unscheduled courses: " +
            result.greedy_result.unscheduled_courses.join(", ");

        greedyContent.append(warning);
    }

    // An unsuccessful optimization may not contain a plan.
    if (result.optimized_result.plan !== null) {
        renderAcademicPlan(
            optimizedContent,
            result.optimized_result.plan,
            result.optimized_result.validation_result
        );

    } else {
        const message = document.createElement("p");
        message.className = "plan-warning";

        message.textContent =
            "No valid optimized plan was found.";

        optimizedContent.append(message);
    }

    // An incomplete search cannot guarantee optimality.
    if (!result.optimized_result.search_completed) {
        const warning = document.createElement("p");
        warning.className = "plan-warning";

        warning.textContent =
            "The optimization search reached its state limit. " +
            "A better plan may still exist.";

        optimizedContent.append(warning);
    }

    plans.append(greedyContainer, optimizedContainer);

    container.append(plans);
}