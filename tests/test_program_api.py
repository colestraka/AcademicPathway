"""Test degree program API endpoints."""


def test_get_programs(api_client):
    """Verify stored degree programs are returned."""
    response = api_client.get("/programs")

    assert response.status_code == 200

    programs = response.json()

    assert len(programs) == 1
    assert programs[0]["program_id"] == "FULL-CS"


def test_get_program(api_client):
    """Verify degree requirements are serialized correctly."""
    response = api_client.get("/programs/FULL-CS")

    assert response.status_code == 200

    program = response.json()

    assert program["program_id"] == "FULL-CS"
    assert program["program_type"] == "Major"

    requirements = program["requirements"]

    assert len(requirements) == 1

    requirement = requirements[0]

    assert requirement["requirement_type"] == "REQUIRED"

    assert set(requirement["course_ids"]) == {
        "MCS-101",
        "MCS-102",
        "MCS-201",
        "MCS-301"
    }


def test_get_missing_program(api_client):
    """Verify unknown degree programs return HTTP 404."""
    response = api_client.get("/programs/UNKNOWN")

    assert response.status_code == 404


def test_serialize_requirement_types(
    required_requirement,
    elective_requirement,
    credit_requirement
):
    """Verify each supported requirement subtype is serialized."""
    from api.serializers import serialize_requirement

    required = serialize_requirement(required_requirement)
    elective = serialize_requirement(elective_requirement)
    credit = serialize_requirement(credit_requirement)

    assert required.requirement_type == "REQUIRED"
    assert required.course_ids == sorted(
        required_requirement.required_courses
    )

    assert elective.requirement_type == "ELECTIVE"
    assert elective.min_courses == elective_requirement.min_courses

    assert credit.requirement_type == "CREDIT"
    assert credit.min_credits == credit_requirement.min_credits