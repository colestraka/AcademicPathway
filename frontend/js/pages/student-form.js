import { api } from "../api.js";


/**
 * Convert comma-separated text into an array of nonempty values.
 *
 * @param {string} value - Comma-separated text.
 * @returns {string[]} Cleaned values.
 */
function parseList(value) {
    return value
        .split(",")
        .map(item => item.trim())
        .filter(item => item.length > 0);
}


/**
 * Open a dialog for creating a student profile.
 *
 * @param {Function} onSuccess - Callback after successful creation.
 */
export async function openStudentForm(onSuccess, student = null) {
    const isEditing = student !== null;
    const courses = await api.getCourses();

    const dialog = document.createElement("dialog");
    dialog.className = "form-dialog";

    dialog.innerHTML = `
        <form id="student-form">

            <div class="dialog-header">
                <h2>${isEditing ? "Edit student" : "Create student"}</h2>
                <p>Enter the student's academic information.</p>
            </div>

            <div class="form-grid">

                <label class="form-field">
                    Student ID
                    <input name="student_id" required
                           placeholder="S002">
                </label>

                <label class="form-field">
                    Full name
                    <input name="name" required
                           placeholder="Alex Smith">
                </label>

                <label class="form-field">
                    Majors
                    <input name="majors"
                           placeholder="Computer Science">
                </label>

                <label class="form-field">
                    Minors
                    <input name="minors"
                           placeholder="Optional">
                </label>

                <label class="form-field">
                    Graduation year
                    <input type="number"
                           name="graduation_year"
                           min="1" value="2029" required>
                </label>

                <label class="form-field">
                    Graduation semester
                    <select name="graduation_semester">
                        <option>Spring</option>
                        <option>Fall</option>
                    </select>
                </label>

                <label class="form-field">
                    Minimum credits
                    <input type="number"
                           name="min_credits_per_semester"
                           min="0" step="0.5"
                           value="4" required>
                </label>

                <label class="form-field">
                    Maximum credits
                    <input type="number"
                           name="max_credits_per_semester"
                           min="0.5" step="0.5"
                           value="16" required>
                </label>

            </div>

            <p class="form-hint">
                Separate multiple majors or minors with commas.
            </p>

            <fieldset class="course-fieldset">
                <legend>Completed courses</legend>
                <div id="completed-course-options"></div>
            </fieldset>

            <p id="form-error" class="form-error"
               role="alert"></p>

            <div class="form-actions">
                <button type="button"
                        class="button-secondary"
                        id="cancel-student">
                    Cancel
                </button>

                <button type="submit"
                        class="button-primary">
                    Create student
                </button>
            </div>

        </form>
    `;

    const form = dialog.querySelector("#student-form");
    const courseOptions = dialog.querySelector(
        "#completed-course-options"
    );

    const errorMessage = dialog.querySelector("#form-error");
    const submitButton = form.querySelector(
        'button[type="submit"]'
    );

    // Populate existing values when editing a student.
if (isEditing) {
    form.elements.student_id.value = student.student_id;
    form.elements.student_id.readOnly = true;

    form.elements.name.value = student.name;
    form.elements.majors.value = student.majors.join(", ");
    form.elements.minors.value = student.minors.join(", ");

    form.elements.graduation_year.value =
        student.graduation_year;

    form.elements.graduation_semester.value =
        student.graduation_semester;

    form.elements.min_credits_per_semester.value =
        student.min_credits_per_semester;

    form.elements.max_credits_per_semester.value =
        student.max_credits_per_semester;
}


    // Build course checkboxes using data from the API.
    for (const course of courses) {
        const label = document.createElement("label");
        label.className = "course-option";

        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "completed_courses";
        checkbox.value = course.course_id;
        // Preserve previously completed courses when editing.
    checkbox.checked = isEditing &&
        student.completed_courses.includes(course.course_id);

        const description = document.createElement("span");
        description.textContent =
            `${course.course_id} — ${course.name}`;

        label.append(checkbox, description);
        courseOptions.append(label);
    }

    dialog.querySelector("#cancel-student")
        .addEventListener("click", () => {
            dialog.close();
        });

    // Remove the dialog from the DOM when it closes.
    dialog.addEventListener("close", () => {
        dialog.remove();
    });

    form.addEventListener("submit", async event => {
        event.preventDefault();

        errorMessage.textContent = "";

        const formData = new FormData(form);

        const student = {
            student_id: formData.get("student_id").trim(),
            name: formData.get("name").trim(),

            majors: parseList(formData.get("majors")),
            minors: parseList(formData.get("minors")),

            completed_courses: formData.getAll(
                "completed_courses"
            ),

            graduation_year: Number(
                formData.get("graduation_year")
            ),

            graduation_semester: formData.get(
                "graduation_semester"
            ),

            min_credits_per_semester: Number(
                formData.get("min_credits_per_semester")
            ),

            max_credits_per_semester: Number(
                formData.get("max_credits_per_semester")
            )
        };

        if (
            student.min_credits_per_semester >
            student.max_credits_per_semester
        ) {
            errorMessage.textContent =
                "Minimum credits cannot exceed maximum credits.";
            return;
        }

        // Prevent duplicate submissions while saving.
        submitButton.disabled = true;
        submitButton.textContent = isEditing
        ? "Saving..."
        : "Creating...";

        try {
            if (isEditing) {
                // The update endpoint receives the ID through the URL.
                const { student_id, ...updatedStudent } = student;

                await api.updateStudent(student_id, updatedStudent);
            } else {
                await api.createStudent(student);
            }
        } catch (error) {
            errorMessage.textContent = error.message;
            submitButton.disabled = false;
            submitButton.textContent = isEditing
                ? "Save changes"
                : "Create student";
            return;
        }

        dialog.close();
        await onSuccess();
    });

    document.body.append(dialog);
    dialog.showModal();
}