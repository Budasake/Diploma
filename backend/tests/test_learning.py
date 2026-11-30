"""
M5: topics, quizzes, flashcards, progress — built from approved M4 drafts, no LLM.
"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.db import SessionLocal
from app.learning.flashcards import next_box
from app.models import FlashcardReview
from tests.sample_files import make_pdf
from tests.test_chat import ask
from tests.test_drafts import chat_llm, gemini, generate, upload  # noqa: F401  (fixtures)


def approve_all(client, cid, mid):
    response = client.post(f"/api/courses/{cid}/materials/{mid}/drafts/approve-all")
    assert response.status_code == 200, response.text


@pytest.fixture
def course(teacher):
    return teacher.post("/api/courses", json={"title": "Программчлал"}).json()


@pytest.fixture
def enrolled_student(student, course):
    assert student.post("/api/courses/join", json={"join_code": course["join_code"]}).is_success
    return student


@pytest.fixture
def setup(teacher, course, gemini):  # noqa: F811
    """Two topics, one lecture in each, all drafts approved (1 question + 2 terms per lecture)."""
    cid = course["id"]
    topics = [
        teacher.post(f"/api/courses/{cid}/topics", json={"title": t}).json()
        for t in ("Хувьсагч", "Давталт")
    ]
    materials = []
    for n, topic in enumerate(topics, start=1):
        m = upload(
            teacher,
            cid,
            f"lecture{n}.pdf",
            make_pdf([f"Lecture {n}: variables store values", f"Lecture {n}: loops repeat code"]),
        )
        assert teacher.patch(
            f"/api/courses/{cid}/materials/{m['id']}/topic", json={"topic_id": topic["id"]}
        ).is_success
        assert generate(teacher, cid, m["id"]).status_code == 202
        approve_all(teacher, cid, m["id"])
        materials.append(m)
    return {"cid": cid, "topics": topics, "materials": materials}


def start(client, cid, **body):
    return client.post(f"/api/courses/{cid}/quiz", json=body)


# ---------- topics ----------


def test_teacher_manages_topics(teacher, course, enrolled_student, other_teacher):
    cid = course["id"]
    first = teacher.post(f"/api/courses/{cid}/topics", json={"title": "  1-р долоо хоног "}).json()
    second = teacher.post(f"/api/courses/{cid}/topics", json={"title": "2-р долоо хоног"}).json()
    teacher.patch(f"/api/courses/{cid}/topics/{second['id']}", json={"position": 0})

    listed = enrolled_student.get(f"/api/courses/{cid}/topics").json()

    assert first["title"] == "1-р долоо хоног"
    assert [t["title"] for t in listed] == ["2-р долоо хоног", "1-р долоо хоног"]
    assert (
        enrolled_student.post(f"/api/courses/{cid}/topics", json={"title": "x"}).status_code == 404
    )
    assert other_teacher.get(f"/api/courses/{cid}/topics").status_code == 404


def test_deleting_a_topic_keeps_its_materials(teacher, setup):
    cid, topic, material = setup["cid"], setup["topics"][0], setup["materials"][0]

    assert teacher.delete(f"/api/courses/{cid}/topics/{topic['id']}").status_code == 204

    files = {m["id"]: m for m in teacher.get(f"/api/courses/{cid}/materials").json()}
    assert files[material["id"]]["topic_id"] is None


def test_material_topic_must_belong_to_the_course(teacher, setup, other_teacher):
    other = other_teacher.post("/api/courses", json={"title": "Өөр"}).json()
    foreign = other_teacher.post(f"/api/courses/{other['id']}/topics", json={"title": "x"}).json()

    response = teacher.patch(
        f"/api/courses/{setup['cid']}/materials/{setup['materials'][0]['id']}/topic",
        json={"topic_id": foreign["id"]},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "topic_not_found"


# ---------- quiz ----------


def test_quiz_questions_come_without_the_answers(enrolled_student, setup):
    response = start(enrolled_student, setup["cid"])

    assert response.status_code == 201, response.text
    body = response.json()
    assert len(body["questions"]) == 2  # one approved question per lecture
    assert set(body["questions"][0]) == {"id", "question", "options"}  # no correct_index


def test_quiz_can_be_limited_to_a_topic(enrolled_student, setup):
    body = start(enrolled_student, setup["cid"], topic_id=setup["topics"][1]["id"]).json()

    assert len(body["questions"]) == 1
    assert body["topic_id"] == setup["topics"][1]["id"]


def test_quiz_is_graded_on_the_server(enrolled_student, setup):
    cid = setup["cid"]
    body = start(enrolled_student, cid).json()
    first, second = body["questions"]
    right = first["options"].index("Код давтана")  # options were shuffled in M4

    result = enrolled_student.post(
        f"/api/courses/{cid}/quiz/{body['attempt_id']}/submit",
        json={"answers": {str(first["id"]): right, str(second["id"]): 9}},  # 9 = invalid
    ).json()

    assert (result["score"], result["total"]) == (1, 2)
    graded = {i["question_id"]: i for i in result["items"]}
    assert graded[first["id"]]["is_correct"] and graded[first["id"]]["correct_index"] == right
    assert graded[second["id"]]["chosen_index"] is None  # out of range → skipped
    assert (
        graded[first["id"]]["filename"].startswith("lecture") and graded[first["id"]]["page"] == 2
    )
    again = enrolled_student.post(
        f"/api/courses/{cid}/quiz/{body['attempt_id']}/submit", json={"answers": {}}
    )
    assert again.json()["detail"] == "quiz_finished"


def test_quiz_needs_approved_questions(teacher, course, enrolled_student, gemini):  # noqa: F811
    m = upload(teacher, course["id"])
    generate(teacher, course["id"], m["id"])  # drafts only

    response = start(enrolled_student, course["id"])

    assert response.status_code == 409
    assert response.json()["detail"] == "no_quiz_questions"


def test_students_cannot_submit_each_others_quiz(enrolled_student, setup, make_user):
    from tests.conftest import login_as

    body = start(enrolled_student, setup["cid"]).json()
    make_user(email="other-student@example.com")
    other = login_as("other-student@example.com")

    response = other.post(
        f"/api/courses/{setup['cid']}/quiz/{body['attempt_id']}/submit", json={"answers": {}}
    )

    assert response.status_code == 404  # not even enrolled; and not their attempt


def test_finished_attempts_are_listed(enrolled_student, setup):
    cid = setup["cid"]
    body = start(enrolled_student, cid, topic_id=setup["topics"][0]["id"]).json()
    start(enrolled_student, cid)  # started but never submitted → not listed
    enrolled_student.post(
        f"/api/courses/{cid}/quiz/{body['attempt_id']}/submit", json={"answers": {}}
    )

    attempts = enrolled_student.get(f"/api/courses/{cid}/quiz/attempts").json()

    assert [(a["topic_title"], a["score"], a["total"]) for a in attempts] == [("Хувьсагч", 0, 1)]


# ---------- flashcards ----------


def test_leitner_boxes():
    assert [next_box(b, True) for b in (1, 2, 3, 4, 5)] == [2, 3, 4, 5, 5]
    assert next_box(4, False) == 1


def test_known_card_waits_unknown_card_comes_back(enrolled_student, setup):
    cid = setup["cid"]
    deck = enrolled_student.get(f"/api/courses/{cid}/flashcards").json()
    assert (deck["new_count"], deck["due_count"], deck["total"]) == (4, 0, 4)
    known, unknown = deck["cards"][0], deck["cards"][1]

    k = enrolled_student.post(
        f"/api/courses/{cid}/flashcards/{known['term_id']}/review", json={"known": True}
    ).json()
    u = enrolled_student.post(
        f"/api/courses/{cid}/flashcards/{unknown['term_id']}/review", json={"known": False}
    ).json()

    assert (k["box"], u["box"]) == (2, 1)
    boxes = enrolled_student.get(f"/api/courses/{cid}/flashcards").json()["boxes"]
    assert boxes == [1, 1, 0, 0, 0]  # one card in box 1, one in box 2
    deck = enrolled_student.get(f"/api/courses/{cid}/flashcards").json()
    ids = [c["term_id"] for c in deck["cards"]]
    # The unknown card is due again now and comes first; the known one waits a day.
    assert ids[0] == unknown["term_id"] and known["term_id"] not in ids
    assert (deck["due_count"], deck["new_count"]) == (1, 2)


def test_card_comes_back_when_its_wait_is_over(enrolled_student, setup):
    cid = setup["cid"]
    term_id = enrolled_student.get(f"/api/courses/{cid}/flashcards").json()["cards"][0]["term_id"]
    enrolled_student.post(f"/api/courses/{cid}/flashcards/{term_id}/review", json={"known": True})
    with SessionLocal() as db:
        db.scalar(select(FlashcardReview)).next_review_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()

    deck = enrolled_student.get(f"/api/courses/{cid}/flashcards").json()

    assert deck["cards"][0]["term_id"] == term_id and deck["cards"][0]["box"] == 2


def test_only_approved_terms_can_be_reviewed(teacher, course, enrolled_student, gemini):  # noqa: F811
    m = upload(teacher, course["id"])
    generate(teacher, course["id"], m["id"])
    draft_term = teacher.get(f"/api/courses/{course['id']}/drafts").json()["glossary"][0]

    response = enrolled_student.post(
        f"/api/courses/{course['id']}/flashcards/{draft_term['id']}/review", json={"known": True}
    )

    assert response.status_code == 404
    assert enrolled_student.get(f"/api/courses/{course['id']}/flashcards").json()["total"] == 0


# ---------- progress ----------


def test_progress_per_topic(enrolled_student, setup):
    cid, topic = setup["cid"], setup["topics"][0]
    body = start(enrolled_student, cid, topic_id=topic["id"]).json()
    q = body["questions"][0]
    enrolled_student.post(
        f"/api/courses/{cid}/quiz/{body['attempt_id']}/submit",
        json={"answers": {str(q["id"]): q["options"].index("Код давтана")}},
    )
    deck = enrolled_student.get(f"/api/courses/{cid}/flashcards", params={"topic_id": topic["id"]})
    for card in deck.json()["cards"]:
        enrolled_student.post(
            f"/api/courses/{cid}/flashcards/{card['term_id']}/review", json={"known": True}
        )

    progress = enrolled_student.get(f"/api/courses/{cid}/progress").json()

    first, second = progress["topics"]
    assert (first["title"], first["term_count"], first["cards_seen"], first["due_now"]) == (
        "Хувьсагч",
        2,
        2,
        0,
    )
    assert (first["attempts"], first["best_percent"], first["last_percent"]) == (1, 100, 100)
    assert (second["cards_seen"], second["due_now"], second["attempts"]) == (0, 2, 0)
    total = progress["total"]
    assert (total["term_count"], total["quiz_count"], total["attempts"]) == (4, 2, 1)


def test_teacher_sees_each_students_progress(teacher, enrolled_student, setup):
    cid = setup["cid"]
    body = start(enrolled_student, cid).json()
    enrolled_student.post(
        f"/api/courses/{cid}/quiz/{body['attempt_id']}/submit", json={"answers": {}}
    )

    result = teacher.get(f"/api/courses/{cid}/progress/students").json()

    assert (result["term_count"], result["quiz_count"]) == (4, 2)
    [row] = result["students"]
    assert (row["attempts"], row["average_percent"], row["cards_seen"]) == (1, 0, 0)
    assert row["last_activity"] is not None
    assert enrolled_student.get(f"/api/courses/{cid}/progress/students").status_code == 404


# ---------- chat: «quiz me» ----------


def test_quiz_request_in_chat_points_to_the_quiz_page(enrolled_student, setup, chat_llm):  # noqa: F811
    result = ask(enrolled_student, setup["cid"], "Надад сорил өгөөч")

    assert result["route"] == "precomputed"
    assert "2 сорилын асуулт" in result["text"]
    assert chat_llm == []


def test_question_about_the_exam_is_not_a_quiz_request(enrolled_student, setup, chat_llm):  # noqa: F811
    result = ask(enrolled_student, setup["cid"], "Тест хэзээ болох вэ?")

    assert result["route"] != "precomputed"
