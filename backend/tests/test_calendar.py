"""
Calendar: teacher events, material unlock dates and students' flashcard reviews.
"""

from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import publish
from tests.test_drafts import gemini, generate, upload  # noqa: F401  (fixture)

NOW = datetime.now(UTC)


@pytest.fixture
def course(teacher):
    return teacher.post("/api/courses", json={"title": "Программчлал"}).json()


@pytest.fixture
def enrolled_student(student, course):
    assert student.post("/api/courses/join", json={"join_code": course["join_code"]}).is_success
    return student


def add_event(client, course_id, **fields):
    body = {"title": "Явцын шалгалт", "kind": "exam", "starts_at": NOW.isoformat()} | fields
    return client.post(f"/api/courses/{course_id}/events", json=body)


def calendar(client, **params):
    window = {
        "start": (NOW - timedelta(days=10)).isoformat(),
        "end": (NOW + timedelta(days=30)).isoformat(),
    }
    response = client.get("/api/calendar", params=window | params)
    assert response.status_code == 200, response.text
    return response.json()


def test_teacher_event_shows_for_enrolled_students(teacher, enrolled_student, course):
    created = add_event(teacher, course["id"], description="1–4-р лекц")
    assert created.status_code == 201

    [item] = calendar(enrolled_student)["items"]

    assert (item["type"], item["title"], item["kind"]) == ("event", "Явцын шалгалт", "exam")
    assert item["course_title"] == "Программчлал"
    assert item["description"] == "1–4-р лекц"


def test_other_students_do_not_see_the_event(teacher, course, make_user):
    from tests.conftest import login_as

    add_event(teacher, course["id"])
    make_user(email="outsider@example.com")

    assert calendar(login_as("outsider@example.com"))["items"] == []


def test_only_the_teacher_manages_events(teacher, enrolled_student, other_teacher, course):
    event = add_event(teacher, course["id"]).json()
    url = f"/api/courses/{course['id']}/events/{event['id']}"

    assert add_event(enrolled_student, course["id"]).status_code == 404
    assert other_teacher.delete(url).status_code == 404
    assert teacher.patch(url, json={"title": "Шалгалт 2"}).json()["title"] == "Шалгалт 2"
    assert teacher.delete(url).status_code == 204
    assert calendar(teacher)["items"] == []


def test_event_cannot_end_before_it_starts(teacher, course):
    response = add_event(teacher, course["id"], ends_at=(NOW - timedelta(hours=1)).isoformat())

    assert response.status_code == 422


def test_events_outside_the_range_are_left_out(teacher, course):
    add_event(teacher, course["id"], starts_at=(NOW + timedelta(days=60)).isoformat())

    assert calendar(teacher)["items"] == []


def test_range_is_limited(teacher):
    response = teacher.get(
        "/api/calendar",
        params={"start": NOW.isoformat(), "end": (NOW + timedelta(days=200)).isoformat()},
    )

    assert response.json()["detail"] == "invalid_range"


def test_scheduled_material_shows_as_an_unlock(teacher, enrolled_student, course, gemini):  # noqa: F811
    m = upload(teacher, course["id"], published=False)
    publish(teacher, course["id"], m["id"], when=NOW + timedelta(days=3))

    [teacher_item] = calendar(teacher)["items"]
    [student_item] = calendar(enrolled_student)["items"]

    assert teacher_item["type"] == student_item["type"] == "unlock"
    assert student_item["material_id"] == m["id"] and student_item["unlocked"] is False


def test_hidden_material_is_not_on_the_calendar(teacher, enrolled_student, course, gemini):  # noqa: F811
    upload(teacher, course["id"], published=False)

    assert calendar(teacher)["items"] == calendar(enrolled_student)["items"] == []


def test_student_sees_flashcard_reviews_due(teacher, enrolled_student, course, gemini):  # noqa: F811
    m = upload(teacher, course["id"])
    assert generate(teacher, course["id"], m["id"]).status_code == 202
    teacher.post(f"/api/courses/{course['id']}/materials/{m['id']}/drafts/approve-all")
    cards = enrolled_student.get(f"/api/courses/{course['id']}/flashcards").json()["cards"]
    for card in cards:
        enrolled_student.post(
            f"/api/courses/{course['id']}/flashcards/{card['term_id']}/review",
            json={"known": False},
        )

    items = [i for i in calendar(enrolled_student)["items"] if i["type"] == "review"]

    assert [i["count"] for i in items] == [len(cards)]  # unknown cards are due today
    assert [i for i in calendar(teacher)["items"] if i["type"] == "review"] == []
