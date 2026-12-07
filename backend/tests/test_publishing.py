"""
Material visibility: uploads start hidden; the teacher publishes them now, schedules
them for later, or hides them again. Hidden files never reach students or the AI.
"""

from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import publish
from tests.sample_files import make_pdf
from tests.test_chat import ON_TOPIC, ask, llm  # noqa: F401  (fixture)

LECTURE = make_pdf(["Variables store values in memory", "Loops repeat a block of code"])


@pytest.fixture
def course(teacher):
    return teacher.post("/api/courses", json={"title": "Программчлал"}).json()


@pytest.fixture
def enrolled_student(student, course):
    assert student.post("/api/courses/join", json={"join_code": course["join_code"]}).is_success
    return student


@pytest.fixture
def hidden(teacher, course):
    """A ready lecture the teacher has not published."""
    response = teacher.post(
        f"/api/courses/{course['id']}/materials",
        files={"file": ("lecture1.pdf", LECTURE, "application/pdf")},
    )
    assert response.status_code == 202
    return response.json()


def student_files(client, course_id):
    return [m["filename"] for m in client.get(f"/api/courses/{course_id}/materials").json()]


def test_new_upload_is_hidden_from_students(teacher, enrolled_student, course, hidden):
    url = f"/api/courses/{course['id']}/materials/{hidden['id']}"

    [mine] = teacher.get(f"/api/courses/{course['id']}/materials").json()

    assert (mine["published_at"], mine["visible_now"]) == (None, False)
    assert student_files(enrolled_student, course["id"]) == []
    assert enrolled_student.get(f"{url}/file").status_code == 404


def test_chat_does_not_use_hidden_files(enrolled_student, course, hidden, llm):  # noqa: F811
    result = ask(enrolled_student, course["id"], ON_TOPIC)

    assert result["route"] == "not_found"
    assert llm.calls == 0


def test_teacher_test_search_still_sees_hidden_files(teacher, course, hidden):
    response = teacher.get(
        f"/api/courses/{course['id']}/search", params={"q": "Loops repeat a block of code"}
    )

    assert response.json()["chunks"][0]["filename"] == "lecture1.pdf"


def test_publish_then_hide_again(teacher, enrolled_student, course, hidden, llm):  # noqa: F811
    publish(teacher, course["id"], hidden["id"])
    assert student_files(enrolled_student, course["id"]) == ["lecture1.pdf"]
    assert ask(enrolled_student, course["id"], ON_TOPIC)["route"] == "llm"

    response = teacher.post(
        f"/api/courses/{course['id']}/materials/publish",
        json={"material_ids": [hidden["id"]], "published_at": None},
    )

    assert response.json()[0]["published_at"] is None
    assert student_files(enrolled_student, course["id"]) == []
    # The cached answer was built from the hidden file, so it must not come back.
    assert ask(enrolled_student, course["id"], ON_TOPIC)["route"] == "not_found"


def test_scheduled_file_is_listed_locked_until_its_time(teacher, enrolled_student, course, hidden):
    later = datetime.now(UTC) + timedelta(days=2)
    publish(teacher, course["id"], hidden["id"], when=later)

    [listed] = enrolled_student.get(f"/api/courses/{course['id']}/materials").json()

    assert listed["visible_now"] is False
    url = f"/api/courses/{course['id']}/materials/{hidden['id']}/file"
    assert enrolled_student.get(url).status_code == 404


def test_publish_many_at_once(teacher, enrolled_student, course, hidden):
    second = teacher.post(
        f"/api/courses/{course['id']}/materials",
        files={
            "file": (
                "lab1.pdf",
                make_pdf(["Lab one: write a program with loops and variables"]),
                "application/pdf",
            )
        },
    ).json()

    response = teacher.post(
        f"/api/courses/{course['id']}/materials/publish",
        json={
            "material_ids": [hidden["id"], second["id"]],
            "published_at": datetime.now(UTC).isoformat(),
        },
    )

    assert response.status_code == 200
    assert sorted(student_files(enrolled_student, course["id"])) == ["lab1.pdf", "lecture1.pdf"]


def test_only_the_courses_teacher_can_publish(enrolled_student, other_teacher, course, hidden):
    body = {"material_ids": [hidden["id"]], "published_at": datetime.now(UTC).isoformat()}
    url = f"/api/courses/{course['id']}/materials/publish"

    assert enrolled_student.post(url, json=body).status_code == 404
    assert other_teacher.post(url, json=body).status_code == 404


def test_publish_rejects_files_of_another_course(teacher, course, hidden):
    other = teacher.post("/api/courses", json={"title": "Өөр"}).json()

    response = teacher.post(
        f"/api/courses/{other['id']}/materials/publish",
        json={"material_ids": [hidden["id"]], "published_at": None},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "material_not_found"


def test_publish_time_needs_a_time_zone(teacher, course, hidden):
    response = teacher.post(
        f"/api/courses/{course['id']}/materials/publish",
        json={"material_ids": [hidden["id"]], "published_at": "2026-12-10T09:00:00"},
    )

    assert response.status_code == 422
