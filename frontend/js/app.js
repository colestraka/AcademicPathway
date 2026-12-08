/**
 * Central application controller.
 *
 * Coordinates navigation, dashboard statistics,
 * backend connectivity, and application initialization.
 */

import { api } from "./api.js";

import {
    initializeNavigation,
    getCurrentPage
} from "./navigation.js";

import { renderStudentsPage } from "./pages/students.js";
import { renderCoursesPage } from "./pages/courses.js";
import { renderProgramsPage } from "./pages/programs.js";
import { renderPlannerPage } from "./pages/planner.js";
import { renderSavedPlansPage } from "./pages/saved-plans.js";


// Identify the most recent dashboard request.
let dashboardRequestId = 0;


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
 * Display an application-level error message.
 *
 * @param {string} message - User-facing error message.
 */
function displayPageError(message) {
    const container = document.getElementById("page-content");

    let errorMessage = container.querySelector(
        ".application-error"
    );

    if (!errorMessage) {
        errorMessage = document.createElement("div");

        errorMessage.className = "application-error";
        errorMessage.setAttribute("role", "alert");

        container.prepend(errorMessage);
    }

    errorMessage.textContent = message;
}


/**
 * Remove any existing application-level error.
 */
function clearPageError() {
    const errorMessage = document.querySelector(
        ".application-error"
    );

    if (errorMessage) {
        errorMessage.remove();
    }
}


/**
 * Retrieve and display application statistics.
 */
async function loadDashboard() {
    const currentRequest = ++dashboardRequestId;

    const studentCount = document.getElementById(
        "student-count"
    );

    const courseCount = document.getElementById(
        "course-count"
    );

    const programCount = document.getElementById(
        "program-count"
    );

    studentCount.textContent = "...";
    courseCount.textContent = "...";
    programCount.textContent = "...";

    try {
        const [students, courses, programs] =
            await Promise.all([
                api.getStudents(),
                api.getCourses(),
                api.getPrograms()
            ]);

        // Ignore outdated requests and inactive dashboards.
        if (
            currentRequest !== dashboardRequestId ||
            getCurrentPage() !== "dashboard" ||
            !studentCount.isConnected
        ) {
            return;
        }

        studentCount.textContent = students.length;
        courseCount.textContent = courses.length;
        programCount.textContent = programs.length;

    } catch (error) {
        if (
            currentRequest !== dashboardRequestId ||
            getCurrentPage() !== "dashboard" ||
            !studentCount.isConnected
        ) {
            return;
        }

        studentCount.textContent = "—";
        courseCount.textContent = "—";
        programCount.textContent = "—";

        throw error;
    }
}


/**
 * Load the data required by the selected page.
 *
 * @param {string} pageId - Selected application page.
 */
async function handleNavigation(pageId) {
    clearPageError();

    // Invalidate pending dashboard requests when navigating.
    dashboardRequestId++;

    try {
        const container = document.getElementById(
            "page-content"
        );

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

        if (getCurrentPage() === pageId) {
            displayPageError(
                "Unable to load this page. " +
                "Please try again. " +
                error.message
            );
        }
    }
}


/**
 * Connect dashboard quick actions to the existing
 * application navigation system.
 */
function initializeQuickActions() {
    const pageContent = document.getElementById(
        "page-content"
    );

    pageContent.addEventListener("click", event => {
        const button = event.target.closest(
            "[data-quick-page]"
        );

        if (!button) {
            return;
        }

        const pageId = button.dataset.quickPage;

        const navigationButton = document.querySelector(
            `.nav-item[data-page="${pageId}"]`
        );

        if (navigationButton) {
            navigationButton.click();
        }
    });
}


/**
 * Initialize application navigation and backend connectivity.
 */
async function initializeApplication() {
    initializeNavigation(handleNavigation);
    initializeQuickActions();

    try {
        await api.getHealth();

        updateConnectionStatus(true);

    } catch (error) {
        updateConnectionStatus(false);

        console.error("Backend connection failed:", error);

        displayPageError(
            "Unable to connect to the backend. " +
            "Make sure the FastAPI server is running, " +
            "then refresh this page."
        );

        return;
    }

    await handleNavigation(getCurrentPage());
}


// Module scripts execute after the HTML document has been parsed.
initializeApplication();