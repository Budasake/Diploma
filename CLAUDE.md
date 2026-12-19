# AI Learning Assistant — Diploma project

Bachelor's diploma project (MUST, School of ICT, 2026): a **teacher-centered AI learning assistant** web system.
Teachers upload course materials; students ask questions and get answers **grounded in those materials, with real citations**.

**Core idea (thesis contribution):** the LLM is *not* the default answerer. An **answer router** tries cheap steps first
(intent rules → teacher FAQ → semantic answer cache → retrieval gate "not in materials") and calls the LLM only for
genuinely new questions, then caches the answer. Citations are built in code from chunk metadata, never by the LLM.
The old Telegram bot prototype (`AI_Must`, separate repo, outside this folder) is the "before" baseline for evaluation.

Roadmap and progress: **`docs/PLAN.md`** (keep it updated when a milestone finishes).
Design: **`docs/architecture.md`** (16 technical diagrams) and **`docs/uml.md`** (thesis UML figures, Mongolian captions)
describe the **whole planned system M0–M8** — follow them when building M4–M8 (table names, routes, endpoints).

## Working rules
- **Never `git commit` or `git push`.** The user commits and pushes themself. Finish work, then list changed files.
- Explain what was built in simple terms (the user is learning); UI text is **Mongolian**, code/comments English.
- Before writing Next.js code, read the bundled docs in `web/node_modules/next/dist/docs/` — this is **Next.js 16**
  (e.g. `middleware` is now `src/proxy.ts`; `params` is a Promise; with Cache Components, reading cookies/params must
  happen inside `<Suspense>`).
- Verify changes: backend `uv run pytest` + `uv run ruff check .`; frontend `npx tsc --noEmit` (after a build),
  `npm run lint`, `npm run build`; then check the flow in the browser. Delete any test users/data you create in `diploma`.
- Secrets live only in `backend/.env` (git-ignored). Never print or commit keys.
- When a milestone changes the design (new table, route, endpoint, page), update the matching diagrams in
  `docs/architecture.md` / `docs/uml.md` and re-export their images in `docs/diagrams/` (keep the two docs consistent).

## Stack
| Part | Tech |
|---|---|
| Frontend `web/` | Next.js 16 App Router, TypeScript, Tailwind 4, lucide-react. Light-blue "Bright study" theme (tokens in `globals.css`; Inter + Manrope) |
| Mobile `mobile/` | Flutter student app (web + Android/iOS): provider, go_router, pdfrx; talks to FastAPI directly (cookie, SSE). See `mobile/README.md` |
| Backend `backend/` | FastAPI, Python 3.12 (uv), SQLAlchemy 2, Alembic, Pydantic v2 |
| Database | PostgreSQL + pgvector. Dev now on **Neon** (project `icy-thunder-35516933`, URL in `backend/.env`);
  local Postgres.app `diploma` kept as backup, `diploma_test` (pytest, always local) |
| Files | Uploads in Neon Object Storage, private bucket `materials` (`STORAGE_BACKEND=s3`); `local` = disk |
| Auth | Argon2 password hashes, JWT in httpOnly cookie `access_token` (SameSite=Lax; `AUTH_COOKIE_SAMESITE=none` + origin CSRF check for cross-domain), roles student/teacher/admin;
  students + teachers self-register with an organization from the admin's list, admins only via admin |
| LLM | **Gemini free tier** `gemini-3.5-flash` (fallback `-lite`), pluggable via `LLM_PROVIDER` in `.env` |
| Embeddings | local multilingual model `paraphrase-multilingual-MiniLM-L12-v2` (fastembed), no API cost |

Browser only talks to Next.js (:3000); `next.config.ts` rewrites `/api/*` → FastAPI (:8000). Same origin = no CORS, first-party cookies.

## Run (dev)
```bash
cd backend && uv run fastapi dev app/main.py      # API  http://localhost:8000  (docs: /docs)
cd web && npm run dev                             # site http://localhost:3000
cd mobile && flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5555 --dart-define=API_URL=http://127.0.0.1:8000   # app (API needs EXTRA_ORIGINS=http://127.0.0.1:5555)
cd backend && uv run alembic upgrade head         # apply DB migrations
cd backend && uv run python -m app.scripts.create_user --role teacher --email x@y.mn --name "Name"   # asks for password
```
`psql` is at `/Applications/Postgres.app/Contents/Versions/latest/bin/psql` if not on PATH.

## Code map
```
backend/app/
  main.py               app, CORS, routers under /api
  core/config.py        settings from .env (DATABASE_URL, SECRET_KEY ≥32 chars, GEMINI_*, LLM_PROVIDER, UPLOAD_DIR, MAX_UPLOAD_MB)
  core/db.py            engine, get_db(), Base
  core/security.py      hash_password/verify_password (Argon2), create/decode_access_token (JWT)
  core/storage.py       get_storage(): LocalStorage (UPLOAD_DIR) or S3Storage (Neon Object Storage, STORAGE_BACKEND=s3):
                        put / local_copy (temp file to parse) / response (stream after permission check) / delete
  core/system_settings.py  admin settings (SPECS: daily_llm_limit, registration_open), get_setting(),
                        llm_calls_today() / llm_limit_reached() (Ulaanbaatar day; chat llm answers + draft jobs)
  models/               user.py (User, UserRole), course.py (Course, Enrollment), material.py (Material, MaterialStatus,
                        Chunk with vector(384) + HNSW index), faq.py (FaqItem with question embedding),
                        chat.py (Conversation, Message with route/citations/latency/tokens, CachedAnswer, Route),
                        draft.py (GenerationJob, Summary, GlossaryTerm, QuizQuestion, ReviewStatus, JobStatus),
                        learning.py (Topic, QuizAttempt, QuizAnswer, FlashcardReview); Material.topic_id,
                        setting.py (SystemSetting key → JSON value), calendar.py (CourseEvent, EventKind),
                        organization.py (Organization, OrganizationKind; User.organization_id)
                        lab.py (LabAssignment with kind WorkKind lab|assignment, open_at()/is_open()/open_filter(), LabSubmission,
                        LabSubmissionFile (1–3 files per hand-in, MAX_SUBMISSION_FILES),
                        SubmissionStatus); MaterialKind (book|lecture|lab|assignment) + Material.week, Course.starts_on
                        — import new models in models/__init__.py
  schemas/              Pydantic request/response models (auth.py, course.py, material.py, faq.py incl. search, chat.py)
  api/deps.py           DbSession, CurrentUser, require_role(...)
  api/health.py         GET /api/health
  api/auth.py           POST register (role student|teacher + organization_id)/login/logout, GET me
  api/organizations.py  GET /organizations (public sign-up list, active only)  (errors are short codes, e.g. "email_taken")
  api/courses.py        courses CRUD, join by code, students list/remove (no access → 404, not 403);
                        can_manage / get_visible_course / get_managed_course are reused by other routers
  api/materials.py      /courses/{id}/materials: upload (202 + BackgroundTasks), list, one, /chunks?page=, /file,
                        delete, reprocess, POST /publish {material_ids, published_at|null} (publish / schedule / hide)
  api/faq.py            /courses/{id}/faq: list (students too), create/patch/delete, delete all, POST /import (DOCX)
  api/search.py         GET /courses/{id}/search?q= (teacher test search: FAQ + chunks with similarity)
  api/chat.py           POST /courses/{id}/chat → SSE stream (meta, route, delta…, done; heartbeat comments);
                        body `scope` book|lecture|lab saved on the new Conversation (a chat keeps its category; None = all files):
                        1b, cache, search use only those kinds; the FAQ answers only in «Ном» (book) or with no scope;
                        GET chat/starters (empty-chat examples per category: FAQ / approved lecture content / lab files);
                        conversations list/detail/delete (own only)
  api/drafts.py         M4: POST materials/{mid}/drafts (202 job), GET drafts, PATCH summaries|glossary|quiz/{id}
                        (edit, approve/reject), POST …/drafts/approve-all, GET /study (students: approved only)
  api/topics.py         M5: topics CRUD, PATCH materials/{mid}/topic
  api/learning.py       M5: POST practice/{qid} (check the «Өөрийгөө шалгах» question under a chat answer, not saved),
                        POST quiz (start), POST quiz/{id}/submit, GET quiz/attempts, GET flashcards,
                        POST flashcards/{term_id}/review, GET progress (own), GET progress/students (teacher)
  learning/             quiz.py (build_quiz, grade — server-side, practice_question for chat), flashcards.py (Leitner boxes, due_cards → also per-box counts)
  api/calendar.py       /courses/{id}/events CRUD (teacher), GET /calendar?start&end&course_id (events + unlocks + lab deadlines + reviews)
  api/labs.py           M6g: /courses/{id}/labs?kind=lab|assignment (Лаборатори + Бие даалт), PATCH (deadline, points), POST /{lab}/submission (student hand-in: field `files`, 1–3 PDF/DOCX/code files, replaces until graded),
                        GET /{lab}/submissions (teacher roster), …/{sid}/files/{fid} (code shown as text/plain + nosniff), POST …/{sid}/review (re-run AI),
                        PATCH …/{sid} (grade, return_to_student), POST …/{sid}/reopen
  ai/lab_review.py      background Gemini review of a hand-in (JSON schema, parse_review clamps score) — teacher-only
  core/work.py          sync_work(material) / release_work(material): a lab / assignment file becomes graded work
                        (opens with the file, opens_at NULL; due_at NULL = no deadline) — call on upload, kind/week change, delete
  core/semester.py      week_start(starts_on, week) (Ulaanbaatar midnight), current_week(); SEMESTER_WEEKS = 16
  core/uploads.py       stage_upload(): stream + size/magic checks to <name>.part (materials and lab hand-ins);
                        allow_code=True (hand-ins) also takes CODE_TYPES as UTF-8 text without NUL bytes
  api/analytics.py      M6: GET /courses/{id}/analytics?days=&students_only= (teacher)
  api/admin.py          M6: /admin/users (list ?organization_id, create, patch role/active/organization), /admin/organizations CRUD, /admin/usage, /admin/settings (admin only)
  analytics/stats.py    load_pairs (question ↔ answer), summarize, per_day, top_questions, not_found_questions, faq_hits
  ingest/               faq.py (Асуулт/Хариулт DOCX → FaqEntry list); parse.py (pypdf/python-docx → pages,
                        legacy Mongolian font fix; empty PDF pages → ocr.py: pypdfium2 300 dpi → Tesseract mon+eng,
                        Page.ocr, Material.ocr_pages; off when Tesseract is missing → no_text + error ocr_unavailable) → chunking.py (~600 chars, 100 overlap, per page)
                        → pipeline.py process_material() (embed + store, sets status); files in backend/data/uploads
  ai/embeddings.py      embed_texts() — local fastembed multilingual MiniLM (384-dim), model cached in backend/data/models.
                        Call it as `embeddings.embed_texts(...)` (module attribute) so tests can replace it.
  ai/retrieval.py       embed_query(), search_faq(), search_chunks() (meaning), search_keywords() (pg_trgm, IDF),
                        search_hybrid() → HybridResult(hits, best_similarity); 0.5·meaning + 0.5·keyword
  ai/rules.py           step 1: small-talk replies (whole message must be greeting/thanks/bye/help)
  ai/router.py          THE ANSWER ROUTER: route_question() → RoutedAnswer (steps 1, 1b, 2–4) or LLMPlan (step 5);
                        passes_gate(): meaning ≥ 0.50, or ≥ 0.40 + a keyword match
  ai/prompt.py          system prompt (Markdown + optional ```mermaid allowed), numbered passages, [n] → citations built in code
                        rule 8: a short «Жишээ:» code / diagram is allowed when the material covers the topic (never a full lab solution)
  ai/suggestions.py     follow_ups(): «X гэж юу вэ?» / «file хураангуй» buttons from approved content, each checked
                        with step 1b (click = no LLM); sent in the SSE `done` event as `suggestions`
  ai/precomputed.py     step 1b: «…хураангуй» / «X гэж юу вэ?» / «сорил өгөөч» → approved content (no LLM)
  ai/drafts.py          M4 DraftGenerator: run_job() (background), material_text() (sampling), parse_drafts() (checks),
                        SCHEMA (Gemini structured output), load_existing() + existing_prompt()
                        (tell Gemini what exists), save_drafts() (adds only new: one summary, duplicate terms/questions skipped → job.stats)
  ai/llm.py             stream_chat(), generate_json() (drafts, JSON schema) — Gemini (thinking off, fallback model on 429/503/timeout, retry without
                        "thinking off" on 400); pluggable
  scripts/create_user.py
  scripts/eval_retrieval.py   hit@k / MRR on backend/eval/retrieval_gold.json (--mode vector|hybrid)
backend/alembic/versions/   001 pgvector, 002 users, 003 courses+enrollments, 004 materials+chunks, 005 faq_items, 006 chat tables,
                            007 pg_trgm + GIN trigram index on lower(chunks.text), 008 AI drafts + generation_jobs
                            + `precomputed` route value, 009 topics + quizzes + flashcards,
                            010 system_settings, 011 (880f40a9d998) materials.published_at + course_events,
                            012 (4b8fe7e91091) organizations + users.organization_id (seeds ШУТИС),
                            013 (99f98535d8bd) generation_jobs.stats,
                            014 (df32a9e5c8b2) materials.kind/week, courses.starts_on, lab_assignments + lab_submissions,
                            015 (cdff6c518f16) materials.ocr_pages,
                            016 (b8873799ea4e) material_kind 'assignment', lab_assignments.kind, opens_at / due_at nullable,
                            017 (5e1d7c3a9b20) lab_submission_files (hand-in files moved out of lab_submissions),
                            018 (0e4e2ef38f4b) conversations.scope (chat category)
backend/tests/              conftest.py (diploma_test DB, temp UPLOAD_DIR, fake embeddings unless @pytest.mark.real_embeddings,
                            fixtures make_user/teacher/other_teacher/student/admin, login_as; fake embeddings are hash-based), sample_files.py (make_pdf/make_docx),
                            test_health/auth/courses/materials/ingest/faq/chat/hybrid_search/llm/drafts/learning/admin/publishing/calendar/labs/material_weeks/ocr/work_from_files.py
                            (FakeLLM, fake Gemini client); `publish(client, course_id, material_id)`,
                            `make_organization()` / `organization` fixture in conftest
web/src/
  app/page.tsx              landing page (components/landing/*, animated ChatPreview)
  app/(auth)/login|register login/register pages (components/auth/*)
  app/student|teacher|admin dashboards; student|teacher/courses/[id] course pages;
                            teacher/courses/[id]/drafts (review), …/progress (students); student/courses/[id]/study,
                            …/quiz, …/flashcards, …/progress; student|teacher/courses/[id]/labs and …/assignments (+ teacher …/[labId]);
                            teacher/courses/[id]/analytics; student|teacher/calendar; admin, admin/users|usage|settings|organizations
  components/dashboard/     DashboardShell (top bar + logout)
  components/courses/       CourseCard, CreateCourseForm, JoinCourseForm, StudentsTable, DeleteCourseButton
  components/materials/     MaterialsManager (teacher: drag-drop, XHR upload progress, polls while processing),
                            (book / week 1–16 groups, type + week per file, «7 хоногоор товлох»),
                            StudentMaterialList (Ном / weeks / Бусад), MaterialStatusBadge, MaterialViewer (PDF at ?page=N + teacher text panel)
  components/faq/           FaqManager (teacher: import/add/edit/delete), FaqList (student, grouped + filter)
  components/search/        SearchTester (teacher test search)
  components/chat/          Chat (SSE reader, conversation list, follow-up buttons), MessageBubble (route badge, citation chips),
                            Markdown (react-markdown + gfm + breaks, [n] → citation links, code copy), MermaidDiagram (lazy mermaid),
                            PracticeCard («Өөрийгөө шалгах», opens from a button under the newest answer)
  components/drafts/        DraftReview (teacher: generate, poll while running, approve / edit / reject, approve all)
  components/study/         StudyView (student: approved summaries + glossary with filter)
  components/learning/      QuizRunner, FlashcardDeck, ProgressView (student),
                            StudentsProgressTable (teacher)
  components/analytics/     charts.tsx (ROUTE_STYLE colours, Stat, RouteBreakdown, DayBars — plain CSS bars), AnalyticsView
  components/labs/          WorkPages (page bodies shared by labs + assignments), TeacherLabList (upload task file → work, publish,
                            optional settings via LabForm), LabReview (roster + AI review + grade; polls while AI runs), StudentLabs
  components/calendar/     CalendarView (month grid, agenda, legend, ?month=&course=), EventForm
  components/dashboard/NavLinks.tsx  top-bar «Хичээлүүд / Хуанли»
  components/admin/OrganizationsManager.tsx  admin organization list (add, rename, hide, delete if empty)
  components/admin/         UsersManager, UsageView, SettingsForm
  components/courses/CourseTabs.tsx  course header + tab bar on every course page (student / teacher tab sets)
  components/courses/BackLink.tsx  "← back" link (only the PDF viewer pages still use it)
  lib/api-server.ts         apiGet() for Server Components (forwards cookie to FastAPI)
  lib/auth.ts               getCurrentUser(), requireRole(role) — call inside <Suspense>
  lib/api-errors.ts         backend error code → Mongolian message; safeNextPath()
  lib/types.ts              User, Course, Student, Material, Chunk, FaqItem, SearchResult, groupFaq(), materialFileUrl(), …
  proxy.ts                  optimistic redirect to /login for /student|/teacher|/admin without cookie
```

## Docs & diagrams
```
docs/PLAN.md            milestones, what was built + measurements per milestone, design decisions for M4–M8
docs/architecture.md    16 Mermaid technical diagrams (English); each block has <!-- file: NN-name --> = image name
docs/uml.md             thesis figures 2.1–2.7, 3.1–3.22 (Mermaid + hand-drawn); <!-- file: X.Y-name --> markers
docs/diagrams/          NN-name.png|svg (technical), uml/ (thesis figures + src/usecase.py, src/architecture.py), ui/ (screenshots)
docs/file-reading.md, languages.md, m2-summary.md   explanations for the thesis/defense
docs/presentation-plan.md   defense talk plan on the teacher's 19-slide template (why → results → what was built)
docs/defense-guide.md   Mongolian defense guide: every big concept explained simply, real counts (82 API, 22 tables…)
```
Mermaid gotchas: a label starting with "1. " becomes a markdown list (use "Step 1 ·" / "Алхам 1:"); a `;` ends a
sequence-diagram message; avoid emoji (break text width in PNG export). Export: render with mermaid@11.4.1 in a
browser → SVG → canvas at 3× → PNG — scripts in `docs/diagrams/tools/` (README there), or mermaid.live → Actions.

## Patterns to follow
- **New table:** model in `app/models/` → import in `models/__init__.py` → `uv run alembic revision --autogenerate -m "..."`
  → review file (enum types need manual drop in downgrade) → `uv run alembic upgrade head`.
- **New endpoint:** router in `app/api/`, include in `main.py`, Pydantic schemas in `app/schemas/`, permission via
  `CurrentUser` / `require_role`, error `detail` as a short code + add its Mongolian text in `web/src/lib/api-errors.ts`.
- **Protected page:** `page.tsx` renders `<Suspense fallback={<DashboardSkeleton/>}>` around an async component that calls
  `requireRole(...)` and `apiGet(...)`, then wraps content in `DashboardShell`.
- **Mutations from the UI:** client component `fetch("/api/...")` then `router.refresh()` (or `router.push`).
- **Uploaded files:** never touch `upload_dir` / paths directly — use `get_storage()` (`core/storage.py`) and
  `pipeline.read_pages(material)`. Tests force `STORAGE_BACKEND=local`; S3 code is tested with moto.
- **Uploads through Next.js:** `next.config.ts` sets `experimental.proxyClientMaxBodySize: "60mb"` — without it the
  proxy cuts request bodies at 10 MB. FastAPI enforces the real 50 MB limit.
- **Streaming (SSE) gotchas:** keep `Cache-Control: no-cache, no-transform` (else Next.js gzips and buffers the
  whole stream) and the 5 s heartbeat (Next.js proxy drops silent connections; `proxyTimeout` in next.config.ts).
  Test streaming with `curl --compressed` — plain curl hides the gzip problem.
- **Router thresholds** live in `core/config.py` (faq 0.75, cache 0.92, gate 0.50 / 0.40+keyword, glossary 0.85) — measured, see
  docs/PLAN.md. Re-run `app.scripts.eval_retrieval` after changing search.
- **AI drafts:** only `review_status = approved` rows may reach students or the router. Gemini output is never trusted:
  pages are checked against `page_count`, items validated in `parse_drafts()`. Give Gemini a JSON schema for JSON
  answers (without one it once returned `[{...}]`).
- **Chat answers are Markdown** (rendered by `components/chat/Markdown.tsx`, raw HTML off, mermaid lazy-loaded). Plain
  FAQ / summary text still works (single newlines kept by remark-breaks). Follow-ups must stay LLM-free (checked by step 1b);
  the practice question never carries `correct_index` before the student chooses.
- **OCR (scanned PDFs):** needs the `tesseract` program + `mon` data (`brew install tesseract tesseract-lang` /
  `apt install tesseract-ocr tesseract-ocr-mon`); settings `OCR_ENABLED`, `OCR_LANGUAGES` (mon+eng), `OCR_DPI`,
  `OCR_MAX_PAGES`, `TESSERACT_CMD`. Tests set `OCR_ENABLED=false` and fake `ocr.available` / `ocr.ocr_image`;
  `ocr.available()` is cached — call `cache_clear()` after changing settings. Old no_text files: press reprocess.
- **Material types:** `book` is always visible (published_at = upload time; publish / hide skip it); `lecture` / `lab` /
  `assignment` start hidden and carry a `week` (1–16). Week dates come from `courses.starts_on` via `core/semester.py`.
  Materials pages show each week as two columns «Лекц | Лаборатори»; assignments (бие даалт) are their own group.
- **Graded work comes from files:** uploading a `lab` / `assignment` material creates its `LabAssignment` (no extra form);
  it opens with the file (`opens_at` NULL); the upload form may send `due_at` (else NULL — never late, not on the calendar).
  Anything that changes a material's kind / week or deletes it must call `sync_work` / `release_work`.
- **Lab reviews:** the AI review (`ai_*` fields) is for the teacher only — never put it in `MySubmission`; students see
  score / feedback only after `status = returned`. Lab reviews count toward the daily LLM limit.
- **Material visibility:** new uploads are hidden (`published_at` NULL). Anything students or the AI read must filter
  with `Material.visible()` (ready AND published_at <= now); only the teacher's test search uses `include_hidden=True`.
- **Quizzes:** never send `correct_index` to a student before submit; grade in `learning/quiz.py`. Quiz questions and
  flashcards come only from approved M4 items of `ready` materials (`approved_questions_query`, `approved_terms_query`).
- **LLM cost guard:** every new Gemini call path must check `llm_limit_reached(db)` first (chat, drafts and lab reviews do).
  Analytics count only students' questions by default; admin usage counts everyone.
- **Trigram index needs fresh statistics:** after loading lots of chunks run `ANALYZE chunks;` or PostgreSQL may
  scan instead of using the index (~700 ms instead of ~15 ms).
- **Git ignore gotcha:** the teacher's real course files live in `/materials/` (root, git-ignored). Always write
  root-only ignore rules with a leading `/` — a plain `materials/` also hid `web/src/components/materials/`.
- **Tailwind gotcha:** arbitrary `vh` classes like `h-[75vh]` were not generated (px ones are) — use an inline
  `style={{ height: "75vh" }}`. Grid columns with long words (URLs, emails) need `min-w-0` or they overflow on phones.
- **UI:** use the theme tokens (`bg-surface`, `text-muted`, `bg-primary`, `bg-primary-soft`…), not raw colours; keep text
  ≥ 4.5:1 contrast (on light backgrounds use `*-700/800` shades, never `*-300`). Course pages start with `<CourseTabs>`.
  Students never see router route labels (only the teacher's test chat, `showRoutes`).
- Tests: one behavior per test; use fixtures `client`, `make_user`; separate `TestClient` per logged-in user.
- **Skill `ui-ux-pro-max`** (installed as a plugin, third-party, MIT): its scripts need Python ≥3.10 — the Mac's `python3` is 3.9,
  so run them as `uv run --no-project --python 3.12 python <skill dir>/scripts/search.py "<query>"`. Use it for ideas; the
  project's own theme tokens and contrast rules above still win.
