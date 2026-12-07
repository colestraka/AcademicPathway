import { api } from "../api.js";

import { openStudentForm } from "./student-form.js";

/**
 * Create an information field for a student card.
 *
 * @param {string} label - Field description.
 * @param {string|number} value - Displayed field value.
 * @returns {HTMLElement} Student information field.
 */
function createInformationField(label, value) {
    const field = document.createElement("div");
    field.className = "information-field";

    const labelElement = document.createElement("p");
    labelElement.className = "information-label";
    labelElement.textContent = label;

    const valueElement = document.createElement("p");
    valueElement.className = "information-value";
    valueElement.textContent = value;

    field.append(labelElement, valueElement);

    return field;
}


/**
 * Create a visual card representing a student.
 *
 * @param {Object} student - Student returned by the API.
 * @returns {HTMLElement} Student profile card.
 */
function createStudentCard(student, onEdit, onDelete) {
    const card = document.createElement("article");
    card.className = "student-card";

    const header = document.createElement("div");
    header.className = "student-card-header";

    const avatar = document.createElement("div");
    avatar.className = "student-avatar";

    // Generate initials from the student's name.
    avatar.textContent = student.name
        .split(/\s+/)
        .slice(0, 2)
        .map(word => word[0].toUpperCase())
        .join("");

    const identity = document.createElement("div");

    const name = document.createElement("h3");
    name.textContent = student.name;

    const studentId = document.createElement("p");
    studentId.className = "student-id";
    studentId.textContent = student.student_id;

    identity.append(name, studentId);
    header.append(avatar, identity);

    const information = document.createElement("div");
    information.className = "student-information";

    information.append(
        createInformationField(
            "Majors",
            student.majors.join(", ") || "None"
        ),

        createInformationField(
            "Minors",
            student.minors.join(", ") || "None"
        ),

        createInformationField(
            "Graduation target",
            `${student.graduation_semester} ${student.graduation_year}`
        ),

        createInformationField(
            "Completed courses",
            student.completed_courses.length
        ),

        createInformationField(
            "Minimum credits",
            student.min_credits_per_semester
        ),

        createInformationField(
            "Maximum credits",
            student.max_credits_per_semester
        )
    );

        // Create student management controls.
        const actions = document.createElement("div");
        actions.className = "student-card-actions";

        const editButton = document.createElement("button");
        editButton.className = "button-secondary";
        editButton.textContent = "Edit";

        editButton.addEventListener("click", () => {
            onEdit(student);
        });

        const deleteButton = document.createElement("button");
        deleteButton.className = "button-danger";
        deleteButton.textContent = "Delete";

        deleteButton.addEventListener("click", () => {
            onDelete(student);
        });

        actions.append(editButton, deleteButton);

        card.append(header, information, actions);

            return card;
}


/**
 * Load and display student profiles.
 *
 * @param {HTMLElement} container - Page content container.
 */
export async function renderStudentsPage(container) {
    container.innerHTML = `
        <div class="page-heading">
            <h1>Students</h1>
            <p>Create and manage student academic profiles.</p>
        </div>

        <section class="panel">
            <div class="panel-header">
    <div>
        <h2>Student profiles</h2>
        <span id="student-list-count"></span>
    </div>

    <button id="add-student" class="button-primary">
        + Add student
    </button>
</div>

<p id="student-page-error" class="form-error"
   role="alert"></p>

            <div id="student-list" class="student-grid">
                <p>Loading students...</p>
            </div>
        </section>
    `;

    const studentList = container.querySelector("#student-list");
    const studentCount = container.querySelector("#student-list-count");
    const addButton = container.querySelector("#add-student");
const pageError = container.querySelector("#student-page-error");

addButton.addEventListener("click", async () => {
    addButton.disabled = true;
    pageError.textContent = "";

    try {
        await openStudentForm(async () => {
            // Refresh the student list after successful creation.
            if (studentList.isConnected) {
                await renderStudentsPage(container);
            }
        });
    } catch (error) {
        pageError.textContent = error.message;
    } finally {
        addButton.disabled = false;
    }
});

    try {
        const students = await api.getStudents();

        // Ignore the response if the user has left this page.
        if (!studentList.isConnected) {
            return;
        }

        studentCount.textContent =
            `${students.length} ${students.length === 1 ? "student" : "students"}`;

        studentList.replaceChildren();

        if (students.length === 0) {
            const message = document.createElement("p");
            message.textContent = "No student profiles found.";

            studentList.append(message);
            return;
        }

/**
* Refresh the student list if the page is still active.
*/
async function refreshStudents() {
    if (studentList.isConnected) {
        await renderStudentsPage(container);
    }
}


/**
 * Open the form for editing an existing student.
 */
async function handleEdit(student) {
    pageError.textContent = "";

    try {
        await openStudentForm(refreshStudents, student);
    } catch (error) {
        pageError.textContent = error.message;
    }
}


/**
 * Confirm and permanently delete a student profile.
 */
async function handleDelete(student) {
    pageError.textContent = "";

    const confirmed = window.confirm(
        `Delete ${student.name} (${student.student_id})?\n\n` +
        "This will also permanently delete their saved " +
        "academic plans.\n\n" +
        "This action cannot be undone."
    );

    if (!confirmed) {
        return;
    }

    try {
        await api.deleteStudent(student.student_id);
        await refreshStudents();
    } catch (error) {
        pageError.textContent = error.message;
    }
}


// Build student cards with their management callbacks.
for (const student of students) {
    studentList.append(
        createStudentCard(
            student,
            handleEdit,
            handleDelete
        )
    );
}

    } catch (error) {
        studentList.textContent =
            `Unable to load students: ${error.message}`;
    }
}