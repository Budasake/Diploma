# ruff: noqa: F811  (pytest fixtures imported from test_drafts are used as arguments)
"""Follow-up question buttons under an answer: built in code, answered without the LLM."""

from app.ai.suggestions import follow_ups
from app.core.db import SessionLocal
from tests.test_chat import ask
from tests.test_drafts import (  # noqa: F401  (fixtures)
    approved,
    chat_llm,
    course,
    enrolled_student,
    gemini,
    generate,
    material,
)


def test_answer_offers_other_terms_and_the_summary(enrolled_student, course, approved, chat_llm):
    result = ask(enrolled_student, course["id"], "Давталт гэж юу вэ?")

    # «Давталт» itself was just asked, so it is not offered again.
    assert result["suggestions"] == ["Хувьсагч гэж юу вэ?", "«lecture» хураангуй"]


def test_every_suggestion_is_answered_without_the_llm(enrolled_student, course, approved, chat_llm):
    first = ask(enrolled_student, course["id"], "Давталт гэж юу вэ?")

    for text in first["suggestions"]:
        assert ask(enrolled_student, course["id"], text)["route"] == "precomputed"
    assert chat_llm == []


def test_small_talk_gets_no_suggestions(enrolled_student, course, approved):
    assert ask(enrolled_student, course["id"], "Сайн байна уу")["suggestions"] == []


def test_no_suggestions_without_approved_content(teacher, course, material, gemini):
    generate(teacher, course["id"], material["id"])  # drafts only, nothing approved
    citations = [{"n": 1, "material_id": material["id"], "filename": "lecture.pdf", "page": 1}]

    with SessionLocal() as db:
        assert follow_ups(db, course["id"], "Хувьсагч юу хадгалдаг вэ?", "…", citations) == []


def test_terms_in_the_answer_come_first(teacher, course, approved):
    citations = [{"n": 1, "material_id": approved["id"], "filename": "lecture.pdf", "page": 1}]

    with SessionLocal() as db:
        got = follow_ups(
            db, course["id"], "Код яаж давтах вэ?", "**Давталт** нь кодыг давтана.", citations
        )

    assert got[0] == "Давталт гэж юу вэ?"
