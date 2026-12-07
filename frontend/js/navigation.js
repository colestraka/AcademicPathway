/**
 * Define the available application pages and their descriptions.
 */
const pages = {
    dashboard: {
        title: "Dashboard",
        description: "Build your personalized pathway to graduation."
    },

    students: {
        title: "Students",
        description: "Create and manage student academic profiles."
    },

    courses: {
        title: "Course Catalog",
        description: "Explore available courses and prerequisites."
    },

    programs: {
        title: "Degree Programs",
        description: "Explore degree programs and academic requirements."
    },

    planner: {
        title: "Academic Planner",
        description: "Generate and optimize your academic pathway."
    },

    "saved-plans": {
        title: "Saved Plans",
        description: "Manage and validate saved academic plans."
    }
};


/**
 * Preserve the original dashboard content.
 */
const dashboardContent =
    document.getElementById("page-content").innerHTML;


/**
 * Track the currently displayed page.
 */
let currentPage = "dashboard";


/**
 * Retrieve the identifier of the currently displayed page.
 *
 * @returns {string} Current page identifier.
 */
export function getCurrentPage() {
    return currentPage;
}


/**
 * Display the selected application page.
 *
 * @param {string} pageId - Unique page identifier.
 */
export function navigateTo(pageId) {
    const page = pages[pageId];

    if (!Object.hasOwn(pages, pageId)) {
        throw new Error(`Unknown page: ${pageId}`);
    }

    currentPage = pageId;

    const content = document.getElementById("page-content");
    const breadcrumb = document.getElementById("breadcrumb");

    breadcrumb.textContent = `Workspace / ${page.title}`;

    // Highlight only the currently selected navigation button.
    document.querySelectorAll(".nav-item").forEach(button => {
        const isActive = button.dataset.page === pageId;

        button.classList.toggle("active", isActive);

        if (isActive) {
            button.setAttribute("aria-current", "page");
        } else {
            button.removeAttribute("aria-current");
        }
    });

    if (pageId === "dashboard") {
        content.innerHTML = dashboardContent;
    } else {
        content.innerHTML = `
            <div class="page-heading">
                <h1>${page.title}</h1>
                <p>${page.description}</p>
            </div>

            <section class="panel">
                <h2>${page.title}</h2>
                <p>This page is currently under development.</p>
            </section>
        `;
    }
}


/**
 * Register navigation button event listeners.
 *
 * @param {Function} onNavigate - Callback after navigation.
 */
export function initializeNavigation(onNavigate) {
    document.querySelectorAll(".nav-item").forEach(button => {
        button.addEventListener("click", () => {
            const pageId = button.dataset.page;

            navigateTo(pageId);
            onNavigate(pageId);
        });
    });
}