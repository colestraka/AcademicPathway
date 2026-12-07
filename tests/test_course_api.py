"""Test course catalog API endpoints."""


def test_get_courses(api_client):
    """Verify the API returns all stored courses."""
    response = api_client.get("/courses")

    assert response.status_code == 200

    courses = response.json()

    assert len(courses) == 4

    assert {course["course_id"] for course in courses} == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }


def test_get_course(api_client):
    """Verify individual course information is returned."""
    response = api_client.get("/courses/MCS-102")

    assert response.status_code == 200

    course = response.json()

    assert course["course_id"] == "MCS-102"
    assert course["credits"] == 4.0
    assert course["prerequisites"] == ["MCS-101"]
    assert course["offered_semesters"] == ["Spring"]


def test_get_missing_course(api_client):
    """Verify unknown courses return HTTP 404."""
    response = api_client.get("/courses/UNKNOWN")

    assert response.status_code == 404
    assert response.json()["detail"] == "Course not found: UNKNOWN"