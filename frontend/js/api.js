/**
 * Send an HTTP request to the academic planning API.
 *
 * @param {string} endpoint - API endpoint to request.
 * @param {Object} options - Optional fetch configuration.
 * @returns {Promise<any>} Parsed API response.
 * @throws {Error} If the API request fails.
 */
export async function request(endpoint, options = {}) {
    const response = await fetch(endpoint, options);

    if (!response.ok) {
        const error = await response.json().catch(() => null);

        const detail = error?.detail;

        throw new Error(
            typeof detail === "string"
                ? detail
                : `Request failed: HTTP ${response.status}`
        );
    }

    // Successful deletion requests do not contain a response body.
    if (response.status === 204) {
        return null;
    }

    return response.json();
}


/**
 * Provide reusable functions for communicating with the backend.
 */
export const api = {

    getHealth() {
        return request("/health");
    },

    getStudents() {
        return request("/students");
    },

    getCourses() {
        return request("/courses");
    },

    getPrograms() {
        return request("/programs");
    },

    /**
 * Create and persist a new student profile.
 */
createStudent(student) {
    return request("/students", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(student)
    });
},

/**
 * Update an existing student profile.
 */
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

/**
 * Delete an existing student profile.
 */
deleteStudent(studentId) {
    return request(
        `/students/${encodeURIComponent(studentId)}`,
        {
            method: "DELETE"
        }
    );
}

};