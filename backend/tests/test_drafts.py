"""
M4: AI drafts (summary, glossary, quiz) → teacher review → router step 1b.

Gemini is replaced by a fake that returns fixed JSON, so tests never call it.
FastAPI's TestClient runs background tasks right after the response, so the
draft job has finished by the time the next line of a test runs.
"""

import json
import random

import pytest
from sqlalchemy import select

from app.ai import drafts as ai_drafts
from app.ai.drafts import material_text, parse_drafts
from app.ai.llm import LLMError, LLMResult
from app.core.db import SessionLocal
from app.ingest.parse import Page
from app.models import GenerationJob, JobStatus, Material, MaterialStatus, Summary
from tests.conftest import publish
from tests.sample_files import make_pdf
from tests.test_chat import ask

LECTURE = make_pdf(["Variables store values in memory", "Loops repeat a block of code"])

DRAFT_JSON = {
    "summary": (
        "Хувьсагч болон давталтын тухай лекц.\n- Хувьсагч утга хадгална\n- Давталт код давтана"
    ),
    "glossary": [
        {"term": "Хувьсагч (variable)", "definition": "Утга хадгалах нэртэй байрлал.", "page": 1},
        {"term": "Давталт", "definition": "Кодыг олон удаа ажиллуулах бүтэц.", "page": 2},
    ],
    "quiz": [
        {
            "question": "Давталт юу хийдэг вэ?",
            "options": ["Код давтана", "Утга устгана", "Файл нээнэ", "Сүлжээ холбоно"],
            "correct_index": 0,
            "explanation": "Давталт нь кодыг давтан ажиллуулдаг.",
            "page": 2,
        }
    ],
}


class FakeGenerate:
    def __init__(self):
        self.calls = 0
        self.reply: dict | str | Exception = DRAFT_JSON
        self.last_prompt = ""
        self.last_system = ""

    def __call__(self, system, prompt, schema=None, max_output_tokens=8192):
        self.calls += 1
        self.last_prompt = prompt
        self.last_system = system
        if isinstance(self.reply, Exception):
            raise self.reply
        text = self.reply if isinstance(self.reply, str) else json.dumps(self.reply)
        return LLMResult(text, "fake-model", prompt_tokens=1000, output_tokens=300)


@pytest.fixture
def gemini(monkeypatch):
    fake = FakeGenerate()
    monkeypatch.setattr(ai_drafts, "generate_json", fake)
    return fake


@pytest.fixture
def chat_llm(monkeypatch):
    """The chat's LLM — must NOT be called when step 1b answers."""
    calls = []

    def fake(system, turns):
        calls.append(turns)
        raise LLMError("should not be called")

    monkeypatch.setattr("app.api.chat.stream_chat", fake)
    return calls


def upload(client, course_id, name="lecture.pdf", content=LECTURE, published=True):
    response = client.post(
        f"/api/courses/{course_id}/materials", files={"file": (name, content, "application/pdf")}
    )
    assert response.status_code == 202, response.text
    if published:
        publish(client, course_id, response.json()["id"])
    return response.json()


@pytest.fixture
def course(teacher):
    return teacher.post("/api/courses", json={"title": "Программчлал"}).json()


@pytest.fixture
def material(teacher, course):
    return upload(teacher, course["id"])


@pytest.fixture
def enrolled_student(student, course):
    assert student.post("/api/courses/join", json={"join_code": course["join_code"]}).is_success
    return student


def generate(client, course_id, material_id):
    return client.post(f"/api/courses/{course_id}/materials/{material_id}/drafts")


def drafts(client, course_id, **params):
    response = client.get(f"/api/courses/{course_id}/drafts", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def approve(client, course_id, kind, item_id, **changes):
    response = client.patch(
        f"/api/courses/{course_id}/{kind}/{item_id}", json={"review_status": "approved", **changes}
    )
    assert response.status_code == 200, response.text
    return response.json()


# ---------- checking the model's JSON ----------


def test_parse_drafts_keeps_good_items_and_drops_broken_ones():
    raw = json.dumps(
        {
            "summary": "  Товч  ",
            "glossary": [
                {"term": "A", "definition": "a", "page": 2},
                {"term": "a", "definition": "duplicate"},  # same term → dropped
                {"term": "B", "definition": "b", "page": 99},  # page doesn't exist → None
                {"term": "C"},  # no definition → dropped
            ],
            "quiz": [
                {"question": "Q1", "options": ["w", "x", "y", "z"], "correct_index": 2},
                {"question": "Q2", "options": ["only", "three", "options"], "correct_index": 0},
                {"question": "Q3", "options": ["a", "b", "c", "d"], "correct_index": 7},
                {"question": "Q4", "options": ["same", "same", "c", "d"], "correct_index": 0},
            ],
        }
    )
    result = parse_drafts(f"```json\n{raw}\n```", page_count=3, rng=random.Random(1))

    assert result.summary == "Товч"
    assert [(t.term, t.page) for t in result.glossary] == [("A", 2), ("B", None)]
    assert [q.question for q in result.quiz] == ["Q1"]
    # Options are shuffled, but the correct index still points to the right answer.
    assert result.quiz[0].options[result.quiz[0].correct_index] == "y"


def test_parse_drafts_unwraps_an_object_inside_a_list():
    # Seen with real Gemini (before the JSON schema was added).
    result = parse_drafts(json.dumps([{"summary": "Товч", "glossary": [], "quiz": []}]), 1)

    assert result.summary == "Товч"


def test_parse_drafts_rejects_text_that_is_not_json():
    with pytest.raises(ValueError):
        parse_drafts("Уучлаарай, би чадахгүй", page_count=1)


def test_long_material_is_sampled_evenly_with_page_markers():
    pages = [Page(n, f"page {n} " + "x" * 990) for n in range(1, 101)]  # 100 pages × 1000 chars

    text, used, sampled = material_text(pages, max_chars=10_000)

    assert sampled and used <= 10
    assert len(text) <= 10_000
    assert "[Хуудас 1]" in text and "[Хуудас 91]" in text  # spread over the whole file


# ---------- generating drafts ----------


def test_teacher_generates_drafts_saved_for_review(teacher, course, material, gemini):
    response = generate(teacher, course["id"], material["id"])
    assert response.status_code == 202, response.text
    assert response.json()["status"] == "running"

    result = drafts(teacher, course["id"])
    assert gemini.calls == 1
    assert "[Хуудас 2]" in gemini.last_prompt and "Loops repeat" in gemini.last_prompt
    assert result["jobs"][0]["status"] == "done"
    assert result["jobs"][0]["prompt_tokens"] == 1000
    assert len(result["summaries"]) == 1
    assert [t["term"] for t in result["glossary"]] == ["Хувьсагч (variable)", "Давталт"]
    assert len(result["quiz"]) == 1
    every = result["summaries"] + result["glossary"] + result["quiz"]
    assert {i["review_status"] for i in every} == {"draft"}


def test_students_never_see_unapproved_drafts(teacher, course, material, enrolled_student, gemini):
    generate(teacher, course["id"], material["id"])

    study = enrolled_student.get(f"/api/courses/{course['id']}/study").json()
    assert study == {"summaries": [], "glossary": [], "quiz_count": 0}
    # …and they can't open the review list at all.
    assert enrolled_student.get(f"/api/courses/{course['id']}/drafts").status_code == 404


def test_only_the_course_teacher_can_generate(
    course, material, enrolled_student, other_teacher, gemini
):
    assert generate(enrolled_student, course["id"], material["id"]).status_code == 404
    assert generate(other_teacher, course["id"], material["id"]).status_code == 404
    assert gemini.calls == 0


def test_material_must_be_ready(teacher, course, material, gemini):
    with SessionLocal() as db:
        db.get(Material, material["id"]).status = MaterialStatus.failed
        db.commit()

    response = generate(teacher, course["id"], material["id"])

    assert response.status_code == 409
    assert response.json()["detail"] == "material_not_ready"


def test_second_job_while_one_is_running_is_refused(teacher, course, material, gemini):
    with SessionLocal() as db:
        db.add(GenerationJob(material_id=material["id"], status=JobStatus.running))
        db.commit()

    response = generate(teacher, course["id"], material["id"])

    assert response.status_code == 409
    assert response.json()["detail"] == "drafts_running"


def test_llm_failure_marks_the_job_failed(teacher, course, material, gemini):
    gemini.reply = LLMError("gemini 429: quota")

    generate(teacher, course["id"], material["id"])

    result = drafts(teacher, course["id"])
    assert result["jobs"][0]["status"] == "failed"
    assert "quota" in result["jobs"][0]["error"]
    assert result["summaries"] == result["glossary"] == result["quiz"] == []


def job_stats(client, course_id):
    return drafts(client, course_id)["jobs"][0]["stats"]


def test_generating_again_adds_only_new_items_and_deletes_nothing(
    teacher, course, material, gemini
):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    first = drafts(teacher, cid)
    approve(teacher, cid, "glossary", first["glossary"][0]["id"])  # one approved, rest drafts

    generate(teacher, cid, material["id"])  # Gemini returns the same items again

    second = drafts(teacher, cid)
    ids = lambda d: sorted(x["id"] for k in ("summaries", "glossary", "quiz") for x in d[k])  # noqa: E731
    assert ids(second) == ids(first)  # nothing deleted, nothing doubled
    assert job_stats(teacher, cid) == {
        "summary": "kept",
        "terms_added": 0,
        "terms_skipped": 2,
        "quiz_added": 0,
        "quiz_skipped": 1,
    }


def test_new_terms_and_questions_are_added_but_look_alikes_are_skipped(
    teacher, course, material, gemini
):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    old_q = DRAFT_JSON["quiz"][0]
    gemini.reply = {
        "summary": "Өөр хураангуй",
        "glossary": [
            {"term": "variable", "definition": "Давхардсан (хаалтан доторх нэр).", "page": 1},
            {"term": "Функц", "definition": "Дахин ашиглах кодын хэсэг.", "page": 2},
        ],
        "quiz": [
            {**old_q, "question": "Давталт юу хийдэг вэ ?!"},  # same words, other punctuation
            {**old_q, "question": "Хувьсагч юу хадгалдаг вэ?"},
        ],
    }

    generate(teacher, cid, material["id"])

    result = drafts(teacher, cid)
    assert len(result["summaries"]) == 1  # no second summary
    assert sorted(t["term"] for t in result["glossary"]) == [
        "Давталт",
        "Функц",
        "Хувьсагч (variable)",
    ]
    assert sorted(q["question"] for q in result["quiz"]) == [
        "Давталт юу хийдэг вэ?",
        "Хувьсагч юу хадгалдаг вэ?",
    ]
    assert job_stats(teacher, cid) == {
        "summary": "kept",
        "terms_added": 1,
        "terms_skipped": 1,
        "quiz_added": 1,
        "quiz_skipped": 1,
    }


def test_gemini_is_told_what_already_exists(teacher, course, material, gemini):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    assert "АНХААР" not in gemini.last_prompt  # first run: nothing to avoid yet

    generate(teacher, cid, material["id"])

    assert "Байгаа нэр томьёо: Хувьсагч (variable), Давталт" in gemini.last_prompt
    assert "- Давталт юу хийдэг вэ?" in gemini.last_prompt
    assert "Хураангуй аль хэдийн байгаа" in gemini.last_prompt


def test_rejected_summary_is_replaced_by_a_new_one(teacher, course, material, gemini):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    old = drafts(teacher, cid)["summaries"][0]
    teacher.patch(f"/api/courses/{cid}/summaries/{old['id']}", json={"review_status": "rejected"})
    gemini.reply = {**DRAFT_JSON, "summary": "Шинэ хураангуй"}

    generate(teacher, cid, material["id"])

    summaries = {s["content"]: s["review_status"] for s in drafts(teacher, cid)["summaries"]}
    assert summaries == {old["content"]: "rejected", "Шинэ хураангуй": "draft"}
    assert job_stats(teacher, cid)["summary"] == "added"


def test_interrupted_jobs_are_marked_failed_on_startup(material):
    with SessionLocal() as db:
        db.add(GenerationJob(material_id=material["id"], status=JobStatus.running))
        db.commit()

    ai_drafts.fail_interrupted_jobs()

    with SessionLocal() as db:
        job = db.scalar(select(GenerationJob))
        assert (job.status, job.error) == (JobStatus.failed, "interrupted")


# ---------- reviewing ----------


def test_approved_items_appear_for_students(teacher, course, material, enrolled_student, gemini):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    result = drafts(teacher, cid)
    approve(teacher, cid, "summaries", result["summaries"][0]["id"], content="Засварласан товч.")
    approve(teacher, cid, "glossary", result["glossary"][1]["id"])
    teacher.patch(
        f"/api/courses/{cid}/glossary/{result['glossary'][0]['id']}",
        json={"review_status": "rejected"},
    )
    approve(teacher, cid, "quiz", result["quiz"][0]["id"])

    study = enrolled_student.get(f"/api/courses/{cid}/study").json()
    assert study["summaries"] == [
        {
            "material_id": material["id"],
            "filename": "lecture.pdf",
            "topic_id": None,
            "content": "Засварласан товч.",
        }
    ]
    assert [(t["term"], t["page"]) for t in study["glossary"]] == [("Давталт", 2)]
    assert study["quiz_count"] == 1


def test_approve_all_approves_every_draft_of_the_material(teacher, course, material, gemini):
    generate(teacher, course["id"], material["id"])

    response = teacher.post(
        f"/api/courses/{course['id']}/materials/{material['id']}/drafts/approve-all"
    )

    assert response.json() == {"summaries": 1, "glossary": 2, "quiz": 1}
    assert drafts(teacher, course["id"], review_status="draft")["glossary"] == []


def test_approving_a_new_summary_retires_the_old_one(teacher, course, material, gemini):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    old = drafts(teacher, cid)["summaries"][0]
    approve(teacher, cid, "summaries", old["id"])
    with SessionLocal() as db:  # e.g. made before «one summary per material» existed
        db.add(Summary(material_id=material["id"], course_id=cid, content="Шинэ хураангуй"))
        db.commit()
    new = next(s for s in drafts(teacher, cid)["summaries"] if s["review_status"] == "draft")

    approve(teacher, cid, "summaries", new["id"])

    statuses = {s["id"]: s["review_status"] for s in drafts(teacher, cid)["summaries"]}
    assert statuses == {old["id"]: "rejected", new["id"]: "approved"}


def test_quiz_edit_is_checked(teacher, course, material, gemini):
    cid = course["id"]
    generate(teacher, cid, material["id"])
    qid = drafts(teacher, cid)["quiz"][0]["id"]

    three = teacher.patch(f"/api/courses/{cid}/quiz/{qid}", json={"options": ["a", "b", "c"]})
    same = teacher.patch(f"/api/courses/{cid}/quiz/{qid}", json={"options": ["a", "a", "b", "c"]})
    page = teacher.patch(f"/api/courses/{cid}/quiz/{qid}", json={"page": 5})  # PDF has 2 pages
    ok = teacher.patch(
        f"/api/courses/{cid}/quiz/{qid}",
        json={"options": ["1", "2", "3", "4"], "correct_index": 3, "page": 1},
    )

    assert three.status_code == same.status_code == 422
    assert page.json()["detail"] == "invalid_page"
    assert (ok.json()["options"][3], ok.json()["correct_index"], ok.json()["page"]) == ("4", 3, 1)


def test_other_teacher_cannot_review(teacher, course, material, other_teacher, gemini):
    generate(teacher, course["id"], material["id"])
    sid = drafts(teacher, course["id"])["summaries"][0]["id"]

    response = other_teacher.patch(
        f"/api/courses/{course['id']}/summaries/{sid}", json={"review_status": "approved"}
    )

    assert response.status_code == 404


# ---------- router step 1b: precomputed ----------


@pytest.fixture
def approved(teacher, course, material, gemini):
    """The lecture's drafts, all approved by the teacher."""
    generate(teacher, course["id"], material["id"])
    teacher.post(f"/api/courses/{course['id']}/materials/{material['id']}/drafts/approve-all")
    return material


def test_term_question_is_answered_from_the_approved_glossary(
    enrolled_student, course, approved, chat_llm
):
    result = ask(enrolled_student, course["id"], "Давталт гэж юу вэ?")

    assert result["route"] == "precomputed"
    assert result["text"].startswith("Давталт — Кодыг олон удаа ажиллуулах бүтэц. [1]")
    assert result["message"]["citations"] == [
        {"n": 1, "material_id": approved["id"], "filename": "lecture.pdf", "page": 2}
    ]
    assert chat_llm == []


def test_term_can_be_asked_by_its_name_in_brackets(enrolled_student, course, approved, chat_llm):
    result = ask(enrolled_student, course["id"], "What is a variable?")

    assert result["route"] == "precomputed"
    assert result["text"].startswith("Хувьсагч (variable) — ")


def test_draft_terms_are_not_used_by_the_router(
    teacher, enrolled_student, course, material, gemini
):
    generate(teacher, course["id"], material["id"])  # drafts only, nothing approved

    result = ask(enrolled_student, course["id"], "Давталт гэж юу вэ?")

    assert result["route"] != "precomputed"


def test_summary_request_gets_the_approved_summary(enrolled_student, course, approved, chat_llm):
    result = ask(enrolled_student, course["id"], "Хураангуй өгөөч")

    assert result["route"] == "precomputed"
    assert "«lecture.pdf» материалын хураангуй" in result["text"]
    assert "Хувьсагч болон давталтын тухай лекц." in result["text"]


def test_summary_of_the_numbered_material_is_chosen(
    teacher, enrolled_student, course, gemini, chat_llm
):
    cid = course["id"]
    for n in (1, 2):
        m = upload(teacher, cid, f"lecture{n}.pdf", make_pdf([f"Lecture {n} text about topic {n}"]))
        gemini.reply = {**DRAFT_JSON, "summary": f"Лекц {n}-ийн хураангуй"}
        generate(teacher, cid, m["id"])
        teacher.post(f"/api/courses/{cid}/materials/{m['id']}/drafts/approve-all")

    second = ask(enrolled_student, cid, "Lecture 2 хураангуй")
    glued = ask(enrolled_student, cid, "lecture1-ийн хураангуй өгөөч")  # seen with real data
    unnamed = ask(enrolled_student, cid, "Хураангуй өгөөч")

    assert second["route"] == "precomputed" and "Лекц 2-ийн хураангуй" in second["text"]
    assert glued["route"] == "precomputed" and "Лекц 1-ийн хураангуй" in glued["text"]
    # Two summaries and none named: the student is asked which one.
    assert unnamed["route"] == "precomputed"
    assert "lecture1.pdf" in unnamed["text"] and "lecture2.pdf" in unnamed["text"]


def test_summary_of_a_topic_goes_on_to_the_normal_steps(
    enrolled_student, course, approved, chat_llm
):
    result = ask(enrolled_student, course["id"], "Монголын түүхийн хураангуй")

    assert result["route"] != "precomputed"


def test_gemini_is_told_to_keep_term_names_untranslated(teacher, course, material, gemini):
    generate(teacher, course["id"], material["id"])

    assert "Нэр томьёо, гарчиг, нэрийг ОРЧУУЛАХГҮЙ" in gemini.last_system
    assert "орчуулахгүй" in gemini.last_prompt
