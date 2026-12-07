"""Keyword + hybrid search (M3b). Tests use fake (random) embeddings, so whatever
these tests find, they find it through the keywords."""

import pytest

from app.ai.retrieval import embed_query, extract_keywords, search_hybrid, search_keywords
from app.core.db import SessionLocal
from tests.conftest import publish
from tests.sample_files import make_pdf

PAGES = [
    "Memory management overview for every program",  # 1: common words only
    "External fragmentation wastes free memory blocks",  # 2: the rare word
    "Stack frames store local variables of a procedure",  # 3
    "Memory memory memory program program overview",  # 4: common words, many times
]


@pytest.fixture
def course(teacher):
    course = teacher.post("/api/courses", json={"title": "Хайлт"}).json()
    material = teacher.post(
        f"/api/courses/{course['id']}/materials",
        files={"file": ("lecture.pdf", make_pdf(PAGES), "application/pdf")},
    ).json()
    publish(teacher, course["id"], material["id"])
    return course


def pages_of(course_id: int, question: str) -> list[int]:
    with SessionLocal() as db:
        hits = search_hybrid(db, course_id, question, embed_query(question), limit=4).hits
        return [h.chunk.page for h in hits if h.keyword_score > 0]


def test_question_words_without_meaning_are_dropped():
    assert extract_keywords("Гадаад хэсэгчлэл гэж юу вэ?") == ["гадаад", "хэсэгчлэл"]
    assert extract_keywords("What is a stack?") == ["stack"]


def test_keyword_search_finds_the_page_with_the_word(course):
    assert pages_of(course["id"], "What is fragmentation?") == [2]


def test_word_endings_still_match(course):
    # "fragmentations" is not on the page, "fragmentation" is.
    assert pages_of(course["id"], "fragmentations") == [2]


def test_rare_words_count_more_than_common_ones(course):
    # "memory" is on pages 1, 2 and 4; "fragmentation" only on page 2.
    assert pages_of(course["id"], "memory fragmentation")[0] == 2


def test_no_keywords_means_no_keyword_hits(course):
    with SessionLocal() as db:
        assert search_keywords(db, course["id"], extract_keywords("юу вэ?")) == {}


def test_off_topic_question_sharing_a_word_is_still_not_found(enrolled_or_teacher):
    """The gate looks at meaning only: a shared word must not open the door to the LLM."""
    client, course_id, llm = enrolled_or_teacher
    response = client.post(
        f"/api/courses/{course_id}/chat", json={"message": "Stack overflow site"}
    )

    assert '"route": "not_found"' in response.text
    assert llm.calls == 0


class LLMSpy:
    """Stands in for the LLM and counts calls (here: there must be none)."""

    def __init__(self):
        self.calls = 0

    def __call__(self, *args):
        self.calls += 1
        raise AssertionError("the LLM must not be called")


@pytest.fixture
def enrolled_or_teacher(teacher, course, monkeypatch):
    spy = LLMSpy()
    monkeypatch.setattr("app.api.chat.stream_chat", spy)
    return teacher, course["id"], spy


def test_gate_needs_a_keyword_in_the_grey_zone():
    from app.ai.retrieval import ChunkHit, HybridResult
    from app.ai.router import passes_gate

    def found(best, keyword_score):
        return HybridResult([ChunkHit(None, "f.pdf", best, keyword_score)], best)

    assert passes_gate(found(0.55, 0.0))  # clearly close in meaning
    assert passes_gate(found(0.45, 2.0))  # grey zone + keyword in the material
    assert not passes_gate(found(0.45, 0.0))  # grey zone, no keyword («Монголын нийслэл»)
    assert not passes_gate(found(0.35, 5.0))  # too far, keyword or not
