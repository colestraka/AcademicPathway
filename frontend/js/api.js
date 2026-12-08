/**
 * Send an HTTP request to the Academic Pathway API.
 *
 * @param {string} endpoint - API endpoint.
 * @param {Object} options - Fetch request options.
 * @returns {Promise<Object|null>} API response.
 * @throws {Error} If the request or response fails.
 */
export async function request(endpoint, options = {}) {
    let response;

    try {
        response = await fetch(endpoint, options);

    } catch (error) {
        throw new Error(
            "Unable to reach the backend. " +
            "Make sure the API server is running.",
            { cause: error }
        );
    }

    // Convert unsuccessful HTTP responses into readable errors.
    if (!response.ok) {
        const error = await response.json().catch(() => null);

        let message = `Request failed: HTTP ${response.status}`;

        if (typeof error?.detail === "string") {
            message = error.detail;

        } else if (Array.isArray(error?.detail)) {
            // FastAPI may return multiple validation errors.
            message = error.detail
                .map(issue => {
                    const field = (issue.loc ?? [])
                        .filter(part => part !== "body")
                        .join(".");

                    return field
                        ? `${field}: ${issue.msg}`
                        : issue.msg;
                })
                .join("; ");
        }

        throw new Error(message);
    }

    // HTTP 204 responses do not contain a response body.
    if (response.status === 204) {
        return null;
    }

    try {
        return await response.json();

    } catch (error) {
        throw new Error(
            "The backend returned an invalid JSON response.",
            { cause: error }
        );
    }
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
     * @param {Object} configuration - Planning configuration.
     * @returns {Promise<Object>} Comparison results.
     */
    comparePlans(configuration) {
        return request("/plans/compare", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(configuration)
        });
    },

/**
 * Retrieve all saved plans belonging to a student.
 *
 * @param {string} studentId - Student identifier.
 * @returns {Promise<Object[]>} Saved academic plans.
 */
getStudentPlans(studentId) {
    return request(
        `/students/${encodeURIComponent(studentId)}/plans`
    );
},

/**
 * Retrieve a specific saved academic plan.
 *
 * @param {string} planId - Academic plan identifier.
 * @returns {Promise<Object>} Saved academic plan.
 */
getPlan(planId) {
    return request(
        `/plans/${encodeURIComponent(planId)}`
    );
},

/**
 * Delete a saved academic plan.
 *
 * @param {string} planId - Academic plan identifier.
 * @returns {Promise<null>} Successful deletion.
 */
deletePlan(planId) {
    return request(
        `/plans/${encodeURIComponent(planId)}`,
        {
            method: "DELETE"
        }
    );
},

    /**
     * Validate a saved plan against selected degree programs.
     *
     * @param {string} planId - Academic plan identifier.
     * @param {string[]} programIds - Degree program identifiers.
     * @returns {Promise<Object>} Validation results.
     */
    validatePlan(planId, programIds) {
        return request(
            `/plans/${encodeURIComponent(planId)}/validate`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    program_ids: programIds
                })
            }
        );
    }
};