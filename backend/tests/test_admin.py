"""
M6: teacher analytics, admin users / AI usage / settings, daily LLM limit.

The chat fixtures (a lecture + an FAQ, fake LLM) come from test_chat.py.
"""

import pytest

from app.analytics.stats import normalize
from app.api.chat import LLM_LIMIT_REPLY
from app.models import UserRole
from tests.conftest import PASSWORD, login_as
from tests.test_chat import ON_TOPIC, ask, course, enrolled_student, llm  # noqa: F401
from tests.test_drafts import gemini  # noqa: F401


def set_settings(admin, **values):
    response = admin.patch("/api/admin/settings", json=values)
    assert response.status_code == 200, response.text
    return response.json()


# ---------- who may open the admin pages ----------


@pytest.mark.parametrize("path", ["/api/admin/users", "/api/admin/usage", "/api/admin/settings"])
def test_admin_pages_are_for_admins_only(teacher, student, path):
    assert teacher.get(path).status_code == 403
    assert student.get(path).status_code == 403


# ---------- users ----------


def test_admin_creates_a_teacher_who_can_log_in(admin):
    response = admin.post(
        "/api/admin/users",
        json={
            "email": "New.Teacher@Example.com",
            "full_name": " Шинэ Багш ",
            "role": "teacher",
            "password": PASSWORD,
        },
    )

    assert response.status_code == 201, response.text
    assert (response.json()["email"], response.json()["full_name"]) == (
        "new.teacher@example.com",
        "Шинэ Багш",
    )
    me = login_as("new.teacher@example.com").get("/api/auth/me").json()
    assert me["role"] == "teacher"


def test_duplicate_email_is_refused(admin, make_user):
    make_user(email="taken@example.com")
    response = admin.post(
        "/api/admin/users",
        json={
            "email": "taken@example.com",
            "full_name": "X Y",
            "role": "student",
            "password": PASSWORD,
        },
    )
    assert response.json()["detail"] == "email_taken"


def test_users_can_be_searched_and_filtered(admin, make_user):
    make_user(email="bat@example.com", role=UserRole.teacher)
    make_user(email="dorj@example.com")

    by_text = admin.get("/api/admin/users", params={"q": "bat"}).json()
    teachers = admin.get("/api/admin/users", params={"role": "teacher"}).json()

    assert [u["email"] for u in by_text] == ["bat@example.com"]
    assert [u["email"] for u in teachers] == ["bat@example.com"]


def test_deactivated_user_is_logged_out_and_cannot_log_in(admin, make_user):
    user = make_user(email="leaving@example.com")
    session = login_as("leaving@example.com")

    admin.patch(f"/api/admin/users/{user.id}", json={"is_active": False})

    assert session.get("/api/auth/me").status_code == 401
    from fastapi.testclient import TestClient

    from app.main import app

    login = TestClient(app).post(
        "/api/auth/login", json={"email": "leaving@example.com", "password": PASSWORD}
    )
    assert login.json()["detail"] == "inactive_user"


def test_role_can_be_changed(admin, make_user):
    user = make_user(email="promote@example.com")

    response = admin.patch(f"/api/admin/users/{user.id}", json={"role": "teacher"})

    assert response.json()["role"] == "teacher"


def test_admin_cannot_demote_or_deactivate_themself(admin):
    me = admin.get("/api/auth/me").json()

    demote = admin.patch(f"/api/admin/users/{me['id']}", json={"role": "teacher"})
    deactivate = admin.patch(f"/api/admin/users/{me['id']}", json={"is_active": False})

    assert demote.json()["detail"] == deactivate.json()["detail"] == "cannot_change_self"


# ---------- settings ----------


def test_settings_have_defaults_and_can_be_changed(admin):
    assert admin.get("/api/admin/settings").json() == {
        "daily_llm_limit": 500,
        "registration_open": True,
    }

    changed = set_settings(admin, daily_llm_limit=50)

    assert changed["daily_llm_limit"] == 50 and changed["registration_open"] is True


def test_invalid_setting_is_refused(admin):
    response = admin.patch("/api/admin/settings", json={"daily_llm_limit": -1})

    assert response.status_code == 422
    assert response.json()["detail"] == "invalid_setting"


def test_closed_registration_refuses_new_students(admin, client, organization):
    set_settings(admin, registration_open=False)

    response = client.post(
        "/api/auth/register",
        json={
            "email": "late@example.com",
            "full_name": "Хоцорсон",
            "password": PASSWORD,
            "organization_id": organization,
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "registration_closed"


# ---------- daily LLM limit ----------


def test_daily_llm_limit_stops_new_llm_answers(admin, enrolled_student, course, llm):  # noqa: F811
    set_settings(admin, daily_llm_limit=1)

    first = ask(enrolled_student, course["id"], ON_TOPIC)
    second = ask(enrolled_student, course["id"], "Variables store values in memory")
    faq = ask(enrolled_student, course["id"], "Ирц хэдэн оноотой вэ?")

    assert first["route"] == "llm"
    assert (second["route"], second["text"]) == ("error", LLM_LIMIT_REPLY)
    assert faq["route"] == "faq"  # cheap steps still work
    assert llm.calls == 1


def test_zero_means_no_limit(admin, enrolled_student, course, llm):  # noqa: F811
    set_settings(admin, daily_llm_limit=0)

    ask(enrolled_student, course["id"], ON_TOPIC)
    again = ask(enrolled_student, course["id"], "Variables store values in memory")

    assert again["route"] == "llm"


def test_daily_limit_also_stops_draft_jobs(admin, teacher, course, gemini):  # noqa: F811
    set_settings(admin, daily_llm_limit=1)
    material = teacher.get(f"/api/courses/{course['id']}/materials").json()[0]
    assert teacher.post(f"/api/courses/{course['id']}/materials/{material['id']}/drafts").is_success

    second = teacher.post(f"/api/courses/{course['id']}/materials/{material['id']}/drafts")

    assert second.status_code == 429
    assert second.json()["detail"] == "llm_limit_reached"


# ---------- teacher analytics ----------


def test_normalize_ignores_case_and_punctuation():
    assert normalize("  Ирц хэдэн оноотой вэ? ") == normalize("ирц хэдэн   оноотой вэ")


@pytest.fixture
def asked(teacher, enrolled_student, course, llm):  # noqa: F811
    """3× the attendance question (once in lower case — with the hash-based test embeddings it
    no longer matches the FAQ, like a badly worded real question), 1 LLM question,
    2 off-topic, 1 greeting; + the teacher's own test question."""
    cid = course["id"]
    for q in ("Ирц хэдэн оноотой вэ?", "ирц хэдэн оноотой вэ", "Ирц хэдэн оноотой вэ?"):
        ask(enrolled_student, cid, q)
    ask(enrolled_student, cid, ON_TOPIC)
    ask(enrolled_student, cid, "Монголын нийслэл хаана вэ?")
    ask(enrolled_student, cid, "Монголын нийслэл хаана вэ")
    ask(enrolled_student, cid, "Сайн байна уу")
    ask(teacher, cid, "Ирц хэдэн оноотой вэ?")  # the teacher trying the chat
    return cid


def test_analytics_counts_routes_and_llm_share(teacher, asked):
    data = teacher.get(f"/api/courses/{asked}/analytics").json()

    s = data["summary"]
    assert s["total"] == 7  # the teacher's own question is not counted
    assert {k: v for k, v in s["by_route"].items() if v} == {
        "faq": 2,
        "llm": 1,
        "not_found": 3,
        "rule": 1,
    }
    assert (s["llm_calls"], s["without_llm"], s["llm_share"]) == (1, 6, 14)
    assert s["prompt_tokens"] > 0
    assert sum(d["total"] for d in data["per_day"]) == 7 and len(data["per_day"]) == 30


def test_analytics_shows_top_questions_gaps_and_faq_hits(teacher, asked):
    data = teacher.get(f"/api/courses/{asked}/analytics").json()

    top = data["top_questions"][0]
    # The three spellings count as one question; one of them was not answered.
    assert (top["count"], top["routes"]) == (3, {"faq": 2, "not_found": 1})
    assert [(g["question"], g["count"]) for g in data["not_found"]] == [
        ("Монголын нийслэл хаана вэ", 2),
        ("ирц хэдэн оноотой вэ", 1),
    ]
    assert data["faq_hits"][0]["question"] == "Ирц хэдэн оноотой вэ?"
    assert data["faq_hits"][0]["count"] == 2


def test_analytics_can_include_the_teachers_questions(teacher, asked):
    data = teacher.get(f"/api/courses/{asked}/analytics", params={"students_only": False}).json()

    assert data["summary"]["total"] == 8


def test_only_the_course_teacher_sees_analytics(other_teacher, enrolled_student, course):  # noqa: F811
    assert other_teacher.get(f"/api/courses/{course['id']}/analytics").status_code == 404
    assert enrolled_student.get(f"/api/courses/{course['id']}/analytics").status_code == 404


# ---------- admin AI usage ----------


def test_admin_usage_per_course_and_today(admin, asked):
    set_settings(admin, daily_llm_limit=100)

    data = admin.get("/api/admin/usage").json()

    assert data["summary"]["total"] == 8  # everyone counts here, the teacher too
    [row] = data["courses"]
    assert (row["questions"], row["llm_calls"], row["llm_share"]) == (8, 1, 12)
    assert row["tokens"] > 0
    assert data["today"] == {"llm_calls": 1, "limit": 100}
    assert data["users"]["student"] == 1 and data["users"]["admin"] == 1


# ---------- organizations ----------


def test_organizations_are_admin_only(teacher, student):
    for c in (teacher, student):
        assert c.get("/api/admin/organizations").status_code == 403
        assert c.post("/api/admin/organizations", json={"name": "X сургууль"}).status_code == 403


def test_admin_adds_organization_and_it_appears_at_signup(admin, client):
    response = admin.post(
        "/api/admin/organizations",
        json={"name": "  Монгол   Улсын Их Сургууль ", "kind": "university"},
    )

    assert response.status_code == 201, response.text
    assert response.json()["name"] == "Монгол Улсын Их Сургууль"  # spaces tidied
    assert response.json()["user_count"] == 0
    assert [o["name"] for o in client.get("/api/organizations").json()] == [
        "Монгол Улсын Их Сургууль"
    ]


def test_duplicate_organization_name_is_refused(admin):
    admin.post("/api/admin/organizations", json={"name": "Ай Ти Компани", "kind": "company"})

    response = admin.post("/api/admin/organizations", json={"name": "Ай Ти Компани"})

    assert response.status_code == 409
    assert response.json()["detail"] == "organization_exists"


def test_hidden_organization_leaves_signup_list(admin, client, organization):
    response = admin.patch(f"/api/admin/organizations/{organization}", json={"is_active": False})

    assert response.json()["is_active"] is False
    assert client.get("/api/organizations").json() == []


def test_organization_with_users_cannot_be_deleted(admin, client, organization):
    client.post(
        "/api/auth/register",
        json={
            "email": "member@example.com",
            "full_name": "Гишүүн",
            "password": PASSWORD,
            "organization_id": organization,
        },
    )

    response = admin.delete(f"/api/admin/organizations/{organization}")

    assert response.status_code == 409
    assert response.json()["detail"] == "organization_in_use"
    assert admin.get("/api/admin/organizations").json()[0]["user_count"] == 1


def test_empty_organization_can_be_deleted(admin, organization):
    assert admin.delete(f"/api/admin/organizations/{organization}").status_code == 204
    assert admin.get("/api/admin/organizations").json() == []


def test_admin_sets_and_clears_a_users_organization(admin, make_user, organization):
    user = make_user(email="someone@example.com")

    set_org = admin.patch(f"/api/admin/users/{user.id}", json={"organization_id": organization})
    by_org = admin.get(f"/api/admin/users?organization_id={organization}").json()
    cleared = admin.patch(f"/api/admin/users/{user.id}", json={"organization_id": None})

    assert set_org.json()["organization"]["id"] == organization
    assert [u["email"] for u in by_org] == ["someone@example.com"]
    assert cleared.json()["organization"] is None


def test_admin_cannot_set_unknown_organization(admin, make_user):
    user = make_user(email="someone@example.com")

    response = admin.patch(f"/api/admin/users/{user.id}", json={"organization_id": 999_999})

    assert response.status_code == 404
    assert response.json()["detail"] == "organization_not_found"
