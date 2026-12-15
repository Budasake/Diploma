# ruff: noqa: F811  (pytest fixtures imported from test_materials are used as arguments)
"""Lab work: deadline, hand-in, AI review for the teacher, grade returned to the student."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.ai import lab_review
from app.ai.llm import LLMResult
from app.core.config import get_settings
from app.models import UserRole
from tests.conftest import login_as
from tests.sample_files import make_docx, make_pdf
from tests.test_materials import course, enrolled_student  # noqa: F401  (fixtures)

WORK = make_pdf(["Stack implementation with push and pop", "Test results: all passed"])
REVIEW = {
    "score": 8.5,
    "meets_requirements": True,
    "summary": "Stack-ийг зөв хэрэгжүүлсэн.",
    "strengths": ["push, pop зөв"],
    "issues": ["peek функц алга"],
    "suggestions": ["peek нэм"],
}


class FakeGemini:
    def __init__(self):
        self.calls = 0
        self.reply: dict | Exception = REVIEW
        self.last_prompt = ""

    def __call__(self, system, prompt, schema=None, max_output_tokens=8192):
        self.calls += 1
        self.last_prompt = prompt
        if isinstance(self.reply, Exception):
            raise self.reply
        return LLMResult(json.dumps(self.reply), "fake-model", 900, 200)


@pytest.fixture
def gemini(monkeypatch):
    fake = FakeGemini()
    monkeypatch.setattr(lab_review, "generate_json", fake)
    return fake


def when(**delta) -> str:
    return (datetime.now(UTC) + timedelta(**delta)).isoformat()


def create_lab(teacher, course_id, **fields):
    body = {
        "title": "Лаб 1: Stack",
        "instructions": "Stack-ийг push/pop-той хэрэгжүүл.",
        "due_at": when(days=7),
        **fields,
    }
    response = teacher.post(f"/api/courses/{course_id}/labs", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def submit(client, course_id, lab_id, data=WORK, name="lab1.pdf", note=None):
    form = {"note": note} if note else {}
    return client.post(
        f"/api/courses/{course_id}/labs/{lab_id}/submission",
        files={"files": (name, data, "application/pdf")},
        data=form,
    )


def roster(teacher, course_id, lab_id):
    return teacher.get(f"/api/courses/{course_id}/labs/{lab_id}/submissions").json()


def my_lab(student, course_id, lab_id):
    return student.get(f"/api/courses/{course_id}/labs/{lab_id}").json()


@pytest.fixture
def lab(teacher, course):
    return create_lab(teacher, course["id"])


# ---------- assignments ----------


def test_teacher_creates_a_lab_with_a_deadline(teacher, course, lab):
    assert lab["title"] == "Лаб 1: Stack"
    assert lab["is_open"] is True and lab["is_past_due"] is False
    assert lab["counts"] == {
        "students": 0,
        "submitted": 0,
        "late": 0,
        "ai_reviewed": 0,
        "returned": 0,
    }


def test_deadline_must_be_after_opening(teacher, course):
    response = teacher.post(
        f"/api/courses/{course['id']}/labs",
        json={"title": "x", "opens_at": when(days=2), "due_at": when(days=1)},
    )
    assert response.status_code == 422


def test_student_sees_only_labs_that_are_open(teacher, enrolled_student, course, lab):
    create_lab(teacher, course["id"], title="Лаб 2", opens_at=when(days=3), due_at=when(days=10))

    titles = [x["title"] for x in enrolled_student.get(f"/api/courses/{course['id']}/labs").json()]

    assert titles == ["Лаб 1: Stack"]


def test_student_list_has_no_counts(enrolled_student, course, lab):
    got = enrolled_student.get(f"/api/courses/{course['id']}/labs").json()[0]
    assert got["counts"] is None and got["my_submission"] is None


def test_student_cannot_create_a_lab(enrolled_student, course):
    response = enrolled_student.post(
        f"/api/courses/{course['id']}/labs", json={"title": "x", "due_at": when(days=1)}
    )
    assert response.status_code == 404


# ---------- hand-in and AI review ----------


def test_hand_in_is_reviewed_by_the_ai_for_the_teacher(
    teacher, enrolled_student, course, lab, gemini
):
    response = submit(enrolled_student, course["id"], lab["id"], note="peek хийж амжсангүй")

    assert response.status_code == 202
    row = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]
    assert row["status"] == "ai_reviewed"
    assert row["ai_review"]["score"] == 8.5
    assert row["ai_review"]["issues"] == ["peek функц алга"]
    assert "Stack implementation" in gemini.last_prompt
    assert "Stack-ийг push/pop-той" in gemini.last_prompt  # the task
    assert "peek хийж амжсангүй" in gemini.last_prompt  # the student's note


def test_student_never_sees_the_ai_review(enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])

    mine = my_lab(enrolled_student, course["id"], lab["id"])["my_submission"]

    assert mine["status"] == "submitted"
    assert mine["score"] is None and "ai_review" not in mine


def test_late_hand_in_is_marked_late(teacher, enrolled_student, course, gemini):
    lab = create_lab(teacher, course["id"], opens_at=when(days=-3), due_at=when(days=-1))

    mine = submit(enrolled_student, course["id"], lab["id"]).json()

    assert mine["is_late"] is True
    assert roster(teacher, course["id"], lab["id"])["lab"]["counts"]["late"] == 1


def test_closed_lab_refuses_late_hand_in(teacher, enrolled_student, course, gemini):
    lab = create_lab(
        teacher, course["id"], opens_at=when(days=-3), due_at=when(days=-1), allow_late=False
    )

    response = submit(enrolled_student, course["id"], lab["id"])

    assert response.status_code == 409
    assert response.json()["detail"] == "lab_closed"


def test_hand_in_again_replaces_the_file(teacher, enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])
    upload_dir = get_settings().upload_dir
    files_before = {p.name for p in upload_dir.iterdir()}

    again = submit(enrolled_student, course["id"], lab["id"], data=make_pdf(["v2"]))

    assert again.json()["attempt"] == 2
    files_after = {p.name for p in upload_dir.iterdir()}
    assert len(files_after) == len(files_before)  # the old file was deleted
    assert files_after != files_before


def test_docx_hand_in_works(teacher, enrolled_student, course, lab, gemini):
    response = enrolled_student.post(
        f"/api/courses/{course['id']}/labs/{lab['id']}/submission",
        files={
            "files": ("тайлан.docx", make_docx(["Stack-ийн тайлан"]), "application/octet-stream")
        },
    )
    assert response.status_code == 202
    assert "Stack-ийн тайлан" in gemini.last_prompt


def hand_in_files(client, course_id, lab_id, items):
    return client.post(
        f"/api/courses/{course_id}/labs/{lab_id}/submission",
        files=[("files", (name, data, "application/octet-stream")) for name, data in items],
    )


def test_source_code_can_be_handed_in(enrolled_student, course, lab, gemini):
    code = "def push(stack, x):\n    stack.append(x)  # Stack-д нэмэх\n".encode()

    response = submit(enrolled_student, course["id"], lab["id"], data=code, name="stack.py")

    assert response.status_code == 202
    assert response.json()["files"][0]["file_type"] == "py"
    assert "stack.append(x)" in gemini.last_prompt  # the AI reads the code as it is


def test_report_and_code_together_up_to_three_files(enrolled_student, course, lab, gemini):
    response = hand_in_files(
        enrolled_student,
        course["id"],
        lab["id"],
        [
            ("report.pdf", WORK),
            ("main.cpp", b"int main() { return 0; }"),
            ("Stack.java", b"class S {}"),
        ],
    )

    assert response.status_code == 202
    assert [f["filename"] for f in response.json()["files"]] == [
        "report.pdf",
        "main.cpp",
        "Stack.java",
    ]
    assert "int main()" in gemini.last_prompt and "class S {}" in gemini.last_prompt


def test_more_than_three_files_are_refused(enrolled_student, course, lab):
    items = [(f"f{n}.py", b"x = 1") for n in range(4)]

    response = hand_in_files(enrolled_student, course["id"], lab["id"], items)

    assert response.status_code == 400
    assert response.json()["detail"] == "too_many_files"


def test_binary_or_unknown_files_are_refused(enrolled_student, course, lab):
    exe = submit(enrolled_student, course["id"], lab["id"], data=b"MZ\x90\x00", name="a.exe")
    fake_code = submit(enrolled_student, course["id"], lab["id"], data=b"\x00\x01", name="a.py")

    assert exe.status_code == 415
    assert fake_code.status_code == 415


def test_teacher_cannot_hand_in(teacher, course, lab):
    assert submit(teacher, course["id"], lab["id"]).status_code == 403


def test_outsider_cannot_hand_in(student, course, lab):
    assert submit(student, course["id"], lab["id"]).status_code == 404


def test_ai_failure_lets_the_teacher_grade_by_hand(teacher, enrolled_student, course, lab, gemini):
    gemini.reply = RuntimeError("Gemini down")

    submit(enrolled_student, course["id"], lab["id"])

    row = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]
    assert (row["status"], row["ai_error"], row["ai_review"]) == ("ai_failed", "ai_error", None)


def test_ai_failed_hand_in_counts_as_waiting_for_the_teacher(
    teacher, enrolled_student, course, lab, gemini
):
    gemini.reply = RuntimeError("Gemini down")

    submit(enrolled_student, course["id"], lab["id"])

    assert roster(teacher, course["id"], lab["id"])["lab"]["counts"]["ai_reviewed"] == 1


def test_daily_llm_limit_skips_the_ai(teacher, enrolled_student, course, lab, gemini, monkeypatch):
    monkeypatch.setattr(lab_review, "llm_limit_reached", lambda db: True)

    submit(enrolled_student, course["id"], lab["id"])

    row = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]
    assert (row["status"], row["ai_error"]) == ("ai_failed", "llm_limit")
    assert gemini.calls == 0


def test_teacher_runs_the_ai_again(teacher, enrolled_student, course, lab, gemini):
    gemini.reply = RuntimeError("busy")
    submit(enrolled_student, course["id"], lab["id"])
    sid = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]["id"]
    gemini.reply = REVIEW

    response = teacher.post(
        f"/api/courses/{course['id']}/labs/{lab['id']}/submissions/{sid}/review"
    )

    assert response.status_code == 202
    row = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]
    assert row["status"] == "ai_reviewed"


def test_ai_score_is_kept_within_the_maximum():
    review = lab_review.parse_review(json.dumps({**REVIEW, "score": 99}), max_score=10)
    assert review.score == 10


def test_ai_review_without_summary_is_rejected():
    with pytest.raises(ValueError):
        lab_review.parse_review(json.dumps({**REVIEW, "summary": " "}), max_score=10)


# ---------- grading ----------


def grade(teacher, course_id, lab_id, sid, **body):
    return teacher.patch(
        f"/api/courses/{course_id}/labs/{lab_id}/submissions/{sid}",
        json={"score": 9, "feedback": "Сайн байна, peek нэмээрэй.", **body},
    )


def test_returned_grade_is_shown_to_the_student(teacher, enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])
    sid = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]["id"]

    assert grade(teacher, course["id"], lab["id"], sid).status_code == 200

    mine = my_lab(enrolled_student, course["id"], lab["id"])["my_submission"]
    assert (mine["status"], mine["score"], mine["feedback"]) == (
        "returned",
        9,
        "Сайн байна, peek нэмээрэй.",
    )


def test_draft_grade_stays_hidden(teacher, enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])
    sid = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]["id"]

    grade(teacher, course["id"], lab["id"], sid, return_to_student=False)

    mine = my_lab(enrolled_student, course["id"], lab["id"])["my_submission"]
    assert (mine["status"], mine["score"]) == ("submitted", None)


def test_score_cannot_exceed_the_maximum(teacher, enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])
    sid = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]["id"]

    response = grade(teacher, course["id"], lab["id"], sid, score=11)

    assert response.json()["detail"] == "score_too_high"


def test_graded_work_cannot_be_handed_in_again_until_reopened(
    teacher, enrolled_student, course, lab, gemini
):
    submit(enrolled_student, course["id"], lab["id"])
    sid = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]["id"]
    grade(teacher, course["id"], lab["id"], sid)

    assert submit(enrolled_student, course["id"], lab["id"]).json()["detail"] == "already_graded"
    teacher.post(f"/api/courses/{course['id']}/labs/{lab['id']}/submissions/{sid}/reopen")
    assert submit(enrolled_student, course["id"], lab["id"]).status_code == 202


# ---------- roster, files, calendar, delete ----------


def test_roster_lists_students_who_have_not_handed_in(
    make_user, teacher, enrolled_student, course, lab, gemini
):
    make_user(email="second@example.com", role=UserRole.student)
    second = login_as("second@example.com")
    second.post("/api/courses/join", json={"join_code": course["join_code"]})
    submit(enrolled_student, course["id"], lab["id"])

    rows = roster(teacher, course["id"], lab["id"])["rows"]

    assert len(rows) == 2
    assert sorted(r["submission"] is None for r in rows) == [False, True]


def test_only_the_teacher_and_the_author_can_open_the_file(
    make_user, teacher, enrolled_student, course, lab, gemini
):
    submit(enrolled_student, course["id"], lab["id"])
    sid = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]["id"]
    make_user(email="classmate@example.com", role=UserRole.student)
    classmate = login_as("classmate@example.com")
    classmate.post("/api/courses/join", json={"join_code": course["join_code"]})
    sub = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]
    url = (
        f"/api/courses/{course['id']}/labs/{lab['id']}/submissions/{sid}"
        f"/files/{sub['files'][0]['id']}"
    )

    assert teacher.get(url).content == WORK
    assert enrolled_student.get(url).status_code == 200
    assert classmate.get(url).status_code == 404


def test_deadline_is_on_the_calendar(enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])

    items = enrolled_student.get(
        "/api/calendar", params={"start": when(days=-1), "end": when(days=30)}
    ).json()["items"]

    labs = [i for i in items if i["type"] == "lab"]
    assert [(i["title"], i["submitted"]) for i in labs] == [("Лаб 1: Stack", True)]


def test_deleting_a_lab_removes_hand_in_files(teacher, enrolled_student, course, lab, gemini):
    submit(enrolled_student, course["id"], lab["id"])
    before = len(list(get_settings().upload_dir.iterdir()))

    assert teacher.delete(f"/api/courses/{course['id']}/labs/{lab['id']}").status_code == 204

    assert len(list(get_settings().upload_dir.iterdir())) == before - 1


def test_teacher_sees_code_as_plain_text(teacher, enrolled_student, course, lab, gemini):
    submit(
        enrolled_student, course["id"], lab["id"], data=b"<script>alert(1)</script>", name="x.html"
    )
    sub = roster(teacher, course["id"], lab["id"])["rows"][0]["submission"]
    url = (
        f"/api/courses/{course['id']}/labs/{lab['id']}/submissions/{sub['id']}"
        f"/files/{sub['files'][0]['id']}"
    )

    response = teacher.get(url)

    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.text == "<script>alert(1)</script>"
