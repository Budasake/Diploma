# ruff: noqa: F811  (pytest fixtures imported from test_drafts are used as arguments)
"""The «check yourself» question under a chat answer: approved quiz items, graded on the server."""

import copy
import random

from app.core.db import SessionLocal
from app.learning.quiz import practice_question
from tests.test_chat import ask
from tests.test_drafts import (  # noqa: F401  (fixtures)
    DRAFT_JSON,
    approved,
    chat_llm,
    course,
    drafts,
    enrolled_student,
    gemini,
    generate,
    material,
)


def check(client, course_id, question_id, chosen):
    return client.post(
        f"/api/courses/{course_id}/practice/{question_id}", json={"chosen_index": chosen}
    )


def test_answer_comes_with_a_practice_question_without_its_answer(
    enrolled_student, course, approved, chat_llm
):
    result = ask(enrolled_student, course["id"], "Давталт гэж юу вэ?")  # cites page 2

    practice = result["practice"]
    assert practice["question"] == "Давталт юу хийдэг вэ?"
    assert sorted(practice["options"]) == sorted(DRAFT_JSON["quiz"][0]["options"])
    assert (practice["filename"], practice["page"]) == ("lecture.pdf", 2)
    assert "correct_index" not in practice and "explanation" not in practice
    assert chat_llm == []  # still no LLM call


def test_right_and_wrong_choices_are_graded_on_the_server(enrolled_student, course, approved):
    practice = ask(enrolled_student, course["id"], "Давталт гэж юу вэ?")["practice"]
    good = practice["options"].index("Код давтана")  # options are shuffled when saved
    bad = (good + 1) % 4

    right = check(enrolled_student, course["id"], practice["id"], good).json()
    wrong = check(enrolled_student, course["id"], practice["id"], bad).json()

    assert right["correct"] is True
    assert right["explanation"] == "Давталт нь кодыг давтан ажиллуулдаг."
    assert (wrong["correct"], wrong["correct_index"], wrong["page"]) == (False, good, 2)


def test_small_talk_gets_no_practice_question(enrolled_student, course, approved):
    assert ask(enrolled_student, course["id"], "Сайн байна уу")["practice"] is None


def test_unapproved_question_cannot_be_checked(teacher, enrolled_student, course, material, gemini):
    generate(teacher, course["id"], material["id"])  # drafts only
    qid = drafts(teacher, course["id"])["quiz"][0]["id"]

    response = check(enrolled_student, course["id"], qid, 0)

    assert response.status_code == 404
    assert response.json()["detail"] == "question_not_found"


def test_question_of_a_hidden_material_cannot_be_checked(
    teacher, enrolled_student, course, approved
):
    qid = drafts(teacher, course["id"])["quiz"][0]["id"]
    teacher.post(
        f"/api/courses/{course['id']}/materials/publish",
        json={"material_ids": [approved["id"]], "published_at": None},
    )

    assert check(enrolled_student, course["id"], qid, 0).status_code == 404


def test_outsider_cannot_check(other_teacher, course, approved, teacher):
    qid = drafts(teacher, course["id"])["quiz"][0]["id"]

    assert check(other_teacher, course["id"], qid, 0).status_code == 404


def test_choice_must_be_one_of_four(enrolled_student, course, approved, teacher):
    qid = drafts(teacher, course["id"])["quiz"][0]["id"]

    assert check(enrolled_student, course["id"], qid, 4).status_code == 422


def test_question_from_the_cited_page_is_preferred(teacher, course, material, gemini):
    reply = copy.deepcopy(DRAFT_JSON)
    far = {**reply["quiz"][0], "question": "Хувьсагч юу хадгалдаг вэ?", "page": 9}
    reply["quiz"] = [far, reply["quiz"][0]]  # pages 9 and 2
    gemini.reply = reply
    generate(teacher, course["id"], material["id"])
    teacher.post(f"/api/courses/{course['id']}/materials/{material['id']}/drafts/approve-all")
    cited = [{"n": 1, "material_id": material["id"], "filename": "lecture.pdf", "page": 2}]

    with SessionLocal() as db:
        picks = {
            practice_question(db, course["id"], cited, random.Random(seed)).page
            for seed in range(10)
        }

    assert picks == {2}
