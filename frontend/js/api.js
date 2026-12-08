/**
 * Send an HTTP request to the Academic Pathway API.
 *
 * @param {string} endpoint - API endpoint.
 * @param {Object} options - Fetch request options.
 * @returns {Promise<Object|null>} API response.
 */
export async function request(endpoint, options = {}) {
    const response = await fetch(endpoint, options);

    // Convert unsuccessful HTTP responses into readable errors.
    if (!response.ok) {
        const error = await response.json().catch(() => null);

        const message =
            typeof error?.detail === "string"
                ? error.detail
                : `Request failed: HTTP ${response.status}`;

        throw new Error(message);
    }

    // HTTP 204 responses do not contain a response body.
    if (response.status === 204) {
        return null;
    }

    return response.json();
}


/**
 * Centralized API client for frontend communication.
 */
export const api = {

    // System endpoints
    getHealth() {
        return request("/health");
    },


    // Student endpoints
    getStudents() {
        return request("/students");
    },

    createStudent(student) {
        return request("/students", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(student)
        });
    },

    updateStudent(studentId, student) {
        return request(
            `/students/${encodeURIComponent(studentId)}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(student)
            }
        );
    },

    deleteStudent(studentId) {
        return request(
            `/students/${encodeURIComponent(studentId)}`,
            {
                method: "DELETE"
            }
        );
    },


    // Course endpoints
    getCourses() {
        return request("/courses");
    },


    // Degree program endpoints
    getPrograms() {
        return request("/programs");
    },


    // Academic planning endpoints
    generatePlan(configuration) {
        return request("/plans/generate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(configuration)
        });
    },

    optimizePlan(configuration) {
        return request("/plans/optimize", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(configuration)
        });
    },

            /**
         * Compare greedy and optimized academic plans.
         *
         * @param {Object} configuration - Shared planning configuration.
         * @returns {Promise<Object>} Academic plan comparison results.
         */
        comparePlans(configuration) {
            return request("/plans/compare", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(configuration)
            });
        }

};