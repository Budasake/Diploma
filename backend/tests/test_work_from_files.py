# ruff: noqa: F811  (pytest fixtures imported from test_materials are used as arguments)
"""A lab / assignment (бие даалт) file becomes graded work by itself: no extra form."""

from datetime import UTC, datetime, timedelta

from app.core.work import title_from_filename
from tests.sample_files import make_pdf
from tests.test_labs import gemini, submit  # noqa: F401  (fixture)
from tests.test_material_weeks import upload
from tests.test_materials import course, enrolled_student  # noqa: F401  (fixtures)


def works(client, course_id, kind=None):
    query = f"?kind={kind}" if kind else ""
    response = client.get(f"/api/courses/{course_id}/labs{query}")
    assert response.status_code == 200, response.text
    return response.json()


def publish(teacher, course_id, material_id, at=None):
    response = teacher.post(
        f"/api/courses/{course_id}/materials/publish",
        json={"material_ids": [material_id], "published_at": at or datetime.now(UTC).isoformat()},
    )
    assert response.status_code == 200, response.text


def test_title_from_filename():
    assert title_from_filename("Лаб_ажил__1.PDF") == "Лаб ажил 1"
    assert title_from_filename("Бие даалт 2.docx") == "Бие даалт 2"


def test_uploading_a_lab_file_makes_lab_work(teacher, course):
    material = upload(teacher, course["id"], "Лаб_ажил_1.pdf", kind="lab", week=2)

    [lab] = works(teacher, course["id"])
    assert lab["kind"] == "lab"
    assert lab["title"] == "Лаб ажил 1"
    assert (lab["material_id"], lab["week"]) == (material["id"], 2)
    assert (lab["due_at"], lab["opens_at"], lab["opens_with_file"]) == (None, None, True)
    assert lab["is_open"] is False


def test_uploading_an_assignment_makes_an_assignment(teacher, course):
    upload(teacher, course["id"], "biy_daalt.pdf", kind="assignment", week=5)
    upload(teacher, course["id"], "lab.pdf", kind="lab", data=make_pdf(["другой файл"]))

    assert [w["kind"] for w in works(teacher, course["id"], "assignment")] == ["assignment"]
    assert [w["kind"] for w in works(teacher, course["id"], "lab")] == ["lab"]


def test_lectures_and_books_make_no_work(teacher, course):
    upload(teacher, course["id"], "lecture.pdf", kind="lecture", week=1)
    upload(teacher, course["id"], "book.pdf", kind="book", data=make_pdf(["book text"]))
    assert works(teacher, course["id"]) == []


def test_work_opens_together_with_its_file(teacher, enrolled_student, course):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    assert works(enrolled_student, course["id"]) == []  # file still hidden

    publish(teacher, course["id"], material["id"])

    [lab] = works(enrolled_student, course["id"])
    assert lab["is_open"] is True
    assert enrolled_student.get(f"/api/courses/{course['id']}/labs/{lab['id']}").status_code == 200


def test_work_stays_closed_while_its_file_is_scheduled(teacher, enrolled_student, course):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    later = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    publish(teacher, course["id"], material["id"], at=later)

    assert works(enrolled_student, course["id"]) == []
    [lab] = works(teacher, course["id"])
    assert lab["opens_at"] is not None and lab["is_open"] is False


def test_hand_in_without_a_deadline_is_never_late(teacher, enrolled_student, course, gemini):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    publish(teacher, course["id"], material["id"])
    [lab] = works(enrolled_student, course["id"])

    response = submit(enrolled_student, course["id"], lab["id"])

    assert response.status_code == 202, response.text
    assert response.json()["is_late"] is False


def test_teacher_adds_and_removes_a_deadline(teacher, course):
    upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    [lab] = works(teacher, course["id"])
    url = f"/api/courses/{course['id']}/labs/{lab['id']}"
    due = (datetime.now(UTC) + timedelta(days=7)).isoformat()

    assert teacher.patch(url, json={"due_at": due, "max_score": 20}).json()["max_score"] == 20
    assert teacher.patch(url, json={"due_at": None}).json()["due_at"] is None


def test_changing_the_week_or_kind_updates_the_work(teacher, course):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    url = f"/api/courses/{course['id']}/materials/{material['id']}"

    teacher.patch(url, json={"week": 4, "kind": "assignment"})

    [work] = works(teacher, course["id"])
    assert (work["kind"], work["week"]) == ("assignment", 4)


def test_turning_a_lab_into_a_lecture_removes_unused_work(teacher, course):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    teacher.patch(
        f"/api/courses/{course['id']}/materials/{material['id']}", json={"kind": "lecture"}
    )
    assert works(teacher, course["id"]) == []


def test_turning_a_lecture_into_a_lab_makes_work(teacher, course):
    material = upload(teacher, course["id"], "l.pdf", kind="lecture", week=3)
    teacher.patch(f"/api/courses/{course['id']}/materials/{material['id']}", json={"kind": "lab"})
    [lab] = works(teacher, course["id"])
    assert (lab["material_id"], lab["week"]) == (material["id"], 3)


def test_deleting_the_file_keeps_work_with_hand_ins(teacher, enrolled_student, course, gemini):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    publish(teacher, course["id"], material["id"])
    [lab] = works(enrolled_student, course["id"])
    submit(enrolled_student, course["id"], lab["id"])

    teacher.delete(f"/api/courses/{course['id']}/materials/{material['id']}")

    [kept] = works(enrolled_student, course["id"])  # the student still sees their work
    assert (kept["id"], kept["material_id"], kept["is_open"]) == (lab["id"], None, True)


def test_deleting_the_file_removes_unused_work(teacher, course):
    material = upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    teacher.delete(f"/api/courses/{course['id']}/materials/{material['id']}")
    assert works(teacher, course["id"]) == []


def test_calendar_leaves_out_work_without_deadline(teacher, course):
    upload(teacher, course["id"], "lab.pdf", kind="lab", week=1)
    start = datetime.now(UTC) - timedelta(days=30)
    response = teacher.get(
        "/api/calendar",
        params={"start": start.isoformat(), "end": (start + timedelta(days=60)).isoformat()},
    )
    assert response.status_code == 200, response.text
    assert [i for i in response.json()["items"] if i["type"] == "lab"] == []


def test_deadline_can_be_set_when_uploading_a_lab(teacher, course):
    due = datetime(2026, 12, 20, 15, 59, tzinfo=UTC)
    response = teacher.post(
        f"/api/courses/{course['id']}/materials",
        files={"file": ("lab.pdf", make_pdf(["lab task"]), "application/pdf")},
        data={"kind": "lab", "week": "3", "due_at": due.isoformat()},
    )
    assert response.status_code == 202, response.text

    [lab] = works(teacher, course["id"])
    assert datetime.fromisoformat(lab["due_at"]) == due


def test_upload_deadline_needs_a_timezone(teacher, course):
    response = teacher.post(
        f"/api/courses/{course['id']}/materials",
        files={"file": ("lab.pdf", make_pdf(["lab task"]), "application/pdf")},
        data={"kind": "lab", "due_at": "2026-12-20T15:59:00"},
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "due_needs_timezone"
    assert works(teacher, course["id"]) == []
