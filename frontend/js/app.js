import { api } from "./api.js";

import { renderCoursesPage } from "./pages/courses.js";

import { renderProgramsPage } from "./pages/programs.js";

import {
    initializeNavigation,
    getCurrentPage
} from "./navigation.js";

import { renderStudentsPage } from "./pages/students.js";

import { renderPlannerPage } from "./pages/planner.js";

import {
    renderSavedPlansPage
} from "./pages/saved-plans.js";

/**
 * Update the displayed backend connection status.
 *
 * @param {boolean} connected - Whether the API is reachable.
 */
function updateConnectionStatus(connected) {
    const indicator = document.getElementById("status-indicator");
    const status = document.getElementById("api-status");

    indicator.className = connected
        ? "connected"
        : "disconnected";

    status.textContent = connected
        ? "API connected"
        : "API disconnected";
}


/**
 * Retrieve and display application statistics.
 */
async function loadDashboard() {
    const [students, courses, programs] = await Promise.all([
        api.getStudents(),
        api.getCourses(),
        api.getPrograms()
    ]);

    // The user may have navigated away during the API requests.
    if (getCurrentPage() !== "dashboard") {
        return;
    }

    document.getElementById("student-count").textContent =
        students.length;

    document.getElementById("course-count").textContent =
        courses.length;

    document.getElementById("program-count").textContent =
        programs.length;
}

/**
 * Load the data required by the selected page.
 *
 * @param {string} pageId - Selected application page.
 */
async function handleNavigation(pageId) {
    try {
        const container = document.getElementById("page-content");

        switch (pageId) {
            case "dashboard":
                await loadDashboard();
                break;

            case "students":
                await renderStudentsPage(container);
                break;

            case "courses":
                await renderCoursesPage(container);
                break;

            case "programs":
                await renderProgramsPage(container);
                break;

            case "planner":
                await renderPlannerPage(container);
                break;

            case "saved-plans":
                await renderSavedPlansPage(container);
                break;

            default:
                break;
        }

    } catch (error) {
        console.error("Page loading failed:", error);
    }
}


/**
 * Initialize application navigation and backend connectivity.
 */
async function initializeApplication() {
    initializeNavigation(handleNavigation);

    try {
        await api.getHealth();
        updateConnectionStatus(true);
    } catch (error) {
        updateConnectionStatus(false);
        console.error("Backend connection failed:", error);
        return;
    }

    await handleNavigation(getCurrentPage());
}


// Module scripts execute after the HTML document has been parsed.
initializeApplication();