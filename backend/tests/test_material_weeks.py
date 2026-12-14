# ruff: noqa: F811  (pytest fixtures imported from test_materials are used as arguments)
"""Books open at once; lectures and labs are placed in semester weeks and opened by the teacher."""

from datetime import date, datetime, time, timedelta

from app.core.semester import current_week, week_start
from app.core.system_settings import LOCAL_TZ
from tests.test_materials import PDF, course, enrolled_student  # noqa: F401  (fixtures)


def upload(client, course_id, name="lecture1.pdf", kind=None, week=None, data=PDF):
    form = {}
    if kind:
        form["kind"] = kind
    if week:
        form["week"] = str(week)
    response = client.post(
        f"/api/courses/{course_id}/materials",
        files={"file": (name, data, "application/pdf")},
        data=form,
    )
    assert response.status_code == 202, response.text
    return response.json()


def student_ids(client, course_id):
    return {m["id"] for m in client.get(f"/api/courses/{course_id}/materials").json()}


def test_book_is_open_to_students_without_publishing(teacher, enrolled_student, course):
    book = upload(teacher, course["id"], "book.pdf", kind="book", week=3)

    book = teacher.get(f"/api/courses/{course['id']}/materials/{book['id']}").json()
    assert (book["kind"], book["week"], book["visible_now"]) == ("book", None, True)
    assert student_ids(enrolled_student, course["id"]) == {book["id"]}
    file = enrolled_student.get(f"/api/courses/{course['id']}/materials/{book['id']}/file")
    assert file.status_code == 200


def test_lecture_and_lab_start_hidden_with_their_week(teacher, enrolled_student, course):
    lecture = upload(teacher, course["id"], kind="lecture", week=1)
    lab = upload(teacher, course["id"], "lab1.pdf", kind="lab", week=1, data=PDF + b"\n%lab")

    assert (lecture["kind"], lecture["week"], lecture["published_at"]) == ("lecture", 1, None)
    assert (lab["kind"], lab["week"]) == ("lab", 1)
    assert student_ids(enrolled_student, course["id"]) == set()


def test_week_must_be_1_to_16(teacher, course):
    response = teacher.post(
        f"/api/courses/{course['id']}/materials",
        files={"file": ("l.pdf", PDF, "application/pdf")},
        data={"week": "17"},
    )
    assert response.status_code == 422


def test_hiding_a_book_does_nothing(teacher, enrolled_student, course):
    book = upload(teacher, course["id"], "book.pdf", kind="book")

    teacher.post(
        f"/api/courses/{course['id']}/materials/publish",
        json={"material_ids": [book["id"]], "published_at": None},
    )

    assert student_ids(enrolled_student, course["id"]) == {book["id"]}


def test_turning_a_lecture_into_a_book_opens_it(teacher, enrolled_student, course):
    lecture = upload(teacher, course["id"], kind="lecture", week=2)

    changed = teacher.patch(
        f"/api/courses/{course['id']}/materials/{lecture['id']}", json={"kind": "book"}
    ).json()

    assert (changed["kind"], changed["week"], changed["visible_now"]) == ("book", None, True)
    assert student_ids(enrolled_student, course["id"]) == {lecture["id"]}


def test_teacher_moves_a_lecture_to_another_week(teacher, course):
    lecture = upload(teacher, course["id"], kind="lecture", week=2)

    changed = teacher.patch(
        f"/api/courses/{course['id']}/materials/{lecture['id']}", json={"week": 5}
    ).json()

    assert (changed["week"], changed["published_at"]) == (5, None)


def test_publish_by_week_schedules_each_file_at_its_week_start(teacher, course):
    starts = date(2027, 2, 1)  # a Monday
    teacher.patch(f"/api/courses/{course['id']}", json={"starts_on": starts.isoformat()})
    w1 = upload(teacher, course["id"], kind="lecture", week=1)
    w3 = upload(teacher, course["id"], "l3.pdf", kind="lab", week=3, data=PDF + b"\n%3")

    result = teacher.post(
        f"/api/courses/{course['id']}/materials/publish-by-week",
        json={"material_ids": [w1["id"], w3["id"]]},
    ).json()

    times = {m["id"]: datetime.fromisoformat(m["published_at"]) for m in result}
    assert times[w1["id"]] == datetime.combine(starts, time.min, tzinfo=LOCAL_TZ)
    assert times[w3["id"]] == datetime.combine(starts + timedelta(days=14), time.min, LOCAL_TZ)


def test_publish_by_week_needs_the_semester_start(teacher, course):
    lecture = upload(teacher, course["id"], kind="lecture", week=1)

    response = teacher.post(
        f"/api/courses/{course['id']}/materials/publish-by-week",
        json={"material_ids": [lecture["id"]]},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "semester_start_missing"


def test_publish_by_week_needs_a_week(teacher, course):
    teacher.patch(f"/api/courses/{course['id']}", json={"starts_on": "2027-02-01"})
    lecture = upload(teacher, course["id"], kind="lecture")

    response = teacher.post(
        f"/api/courses/{course['id']}/materials/publish-by-week",
        json={"material_ids": [lecture["id"]]},
    )

    assert response.json()["detail"] == "week_missing"


def test_course_shows_the_current_week(teacher, course):
    today = datetime.now(LOCAL_TZ).date()
    starts = today - timedelta(days=10)  # day 11 → week 2

    got = teacher.patch(f"/api/courses/{course['id']}", json={"starts_on": starts.isoformat()})

    assert got.json()["current_week"] == 2


def test_week_helpers():
    starts = date(2027, 2, 1)
    assert week_start(starts, 16).date() == date(2027, 5, 17)
    assert current_week(starts, datetime(2027, 1, 31, 12, tzinfo=LOCAL_TZ)) is None
    assert current_week(starts, datetime(2027, 2, 7, 23, tzinfo=LOCAL_TZ)) == 1
    assert current_week(starts, datetime(2027, 5, 23, 12, tzinfo=LOCAL_TZ)) == 16
    assert current_week(starts, datetime(2027, 5, 24, 12, tzinfo=LOCAL_TZ)) is None
    assert current_week(None) is None


def test_calendar_skips_books(teacher, course):
    upload(teacher, course["id"], "book.pdf", kind="book")
    now = datetime.now(LOCAL_TZ)
    params = {
        "start": (now - timedelta(days=7)).isoformat(),
        "end": (now + timedelta(days=7)).isoformat(),
    }
    items = teacher.get("/api/calendar", params=params).json()["items"]
    assert [i for i in items if i["type"] == "unlock"] == []
