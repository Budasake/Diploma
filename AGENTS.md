# AGENTS.md — AI Learning Assistant (diploma project)

You are joining an existing project. Read before you change anything.

## Project
"AI Learning Assistant": a bachelor's diploma project (MUST, School of ICT, Mongolia, 2026).
A teacher-centered web system: teachers upload course materials (PDF/DOCX), and students ask questions and get
answers grounded in those materials, with real citations (file + page).

**Thesis contribution:** the LLM is NOT the default answerer. An "answer router" tries cheap steps first and calls
the LLM only for genuinely new questions:

1. **rule**: small talk ("сайн уу", "баярлалаа"), fixed reply, ~2 ms
2. **precomputed** (step 1b): teacher-approved summary / glossary term / quiz pointer (from AI drafts the teacher reviewed)
3. **faq**: teacher FAQ, embedding similarity ≥ 0.75 and the numbers in the question must match
4. **cache**: same question answered before, similarity ≥ 0.92, same materials version
5. **not_found**: retrieval gate (meaning ≥ 0.50, or ≥ 0.40 + a keyword match); otherwise "not in the materials"
6. (daily LLM limit check: when reached → `route = error` with a limit message)
7. **llm**: Gemini with the top-5 passages, streamed (SSE); the answer is then cached

Citations are built **in code** from chunk metadata: the LLM only writes [1], [2], and invalid numbers are dropped.
Every answer is logged in `messages` (route, latency_ms, tokens): this log is the data for the thesis evaluation.
The old Telegram bot prototype (repo "AI_Must", outside this folder) is the "before" baseline for evaluation.

## Read these first
- `CLAUDE.md`: working rules, stack, run commands, full code map, patterns and gotchas (source of truth)
- `docs/PLAN.md`: milestones, what was built in each, real measurements, design decisions
- `docs/architecture.md` (15 technical Mermaid diagrams) and `docs/uml.md` (thesis UML figures, Mongolian captions)
  describe the WHOLE planned system (M0–M8). Follow them when building new parts (table names, routes, endpoints).

## Stack
- **Frontend `web/`**: Next.js 16 App Router, TypeScript, Tailwind 4, lucide-react, dark "modern AI" theme.
  **This is Next.js 16.** Read `web/node_modules/next/dist/docs/` before writing Next code (`middleware` is
  `src/proxy.ts`; `params` is a Promise; reading cookies/params must happen inside `<Suspense>`).
- **Backend `backend/`**: FastAPI, Python 3.12 (uv), SQLAlchemy 2, Alembic, Pydantic v2.
- **Database**: PostgreSQL 17 (Postgres.app, local) + pgvector + pg_trgm. DBs: `diploma` (dev), `diploma_test` (pytest).
- **Auth**: Argon2 hashes, JWT in an httpOnly cookie `access_token`; roles student / teacher / admin.
- **LLM**: Gemini free tier (`gemini-3.5-flash`, fallback `-lite`), pluggable via `LLM_PROVIDER`.
- **Embeddings**: local multilingual MiniLM-L12 (fastembed, 384-dim), no API cost.
- The browser talks only to Next.js :3000; `next.config.ts` rewrites `/api/*` to FastAPI :8000 (same origin).

## Run
```bash
cd backend && uv run fastapi dev app/main.py     # API :8000 (docs /docs)
cd web && npm run dev                            # site :3000
cd backend && uv run alembic upgrade head        # migrations 001–010
```

## Status
All of these are built and tested:
- **M0** setup, landing page · **M1** auth + roles
- **M2** courses, join codes, material upload → parse → chunk → embed, FAQ import from Word (Асуулт/Хариулт),
  PDF viewer at a page, teacher test search
- **M3** answer router + Gemini streaming chat + citations · **M3b** hybrid search (meaning + pg_trgm keywords,
  IDF): hit@5 56% → 94%
- **M4** AI drafts: the teacher starts one Gemini job per material (JSON schema output) → summary, glossary, quiz
  questions as DRAFTS → the teacher approves / edits / rejects; only approved items reach students and the router
- **M5** topics, quizzes (graded on the server; `correct_index` is never sent before submit), Leitner flashcards,
  student progress, teacher view of student progress
- **M6** teacher analytics (routes, LLM share, top questions, not-found gaps, FAQ hits, tokens), admin users /
  AI usage / settings, `system_settings` table (`daily_llm_limit`, `registration_open`)
- 181 backend tests pass (pytest, fake LLM and hash-based fake embeddings: no API calls in tests)

## Next: M7 evaluation (then M8 deploy + thesis)
- ~50-question gold set from real student questions, seeded from the FAQ; reuse `backend/eval/retrieval_gold.json`
  and `app/scripts/eval_retrieval.py` (hit@k, MRR)
- Compare the old bot vs the new system: LLM-call rate, latency, citation accuracy, answer correctness
- Optionally compare embedding models (multilingual-e5, bge-m3) on Mongolian question → English text
  (a known weak spot, see `docs/languages.md`)
- M8 (planned in docs): Vercel (Next.js) + Docker FastAPI + hosted Postgres with pgvector, GitHub Actions CI

## Hard rules
- **NEVER `git commit` or `git push`.** The user commits. When done, list the changed files.
- UI text is **Mongolian** (Cyrillic); code and comments are English. The user is learning: explain what you
  built in simple words.
- Secrets live only in `backend/.env` (git-ignored). Never print or commit keys. `/materials/` holds the teacher's
  real course files (git-ignored, includes a copyrighted textbook); keep it out of git. Root-only ignore rules
  use a leading `/`.
- **Verify every change:** backend `uv run pytest` + `uv run ruff check .`; frontend `npm run lint`,
  `npm run build`, `npx tsc --noEmit`; then check the flow in a browser. Delete any test users/data you create
  in the dev DB `diploma`.
- **New table:** model in `app/models/` → import in `models/__init__.py` → alembic autogenerate → review the file
  (shared enums: create once; name foreign keys; drop enums in downgrade) → `upgrade head`.
- **New endpoint:** router in `app/api/`, include it in `main.py`, schemas in `app/schemas/`, permissions via
  `CurrentUser` / `get_managed_course` / `get_visible_course` (no access → 404, not 403), errors as short codes in
  `detail` + their Mongolian text in `web/src/lib/api-errors.ts`.
- Every new Gemini call path must check `llm_limit_reached(db)` first. Never trust LLM output: validate JSON,
  check page numbers against `page_count`.
- **SSE:** keep `Cache-Control: no-cache, no-transform` and the 5 s heartbeat (Next.js otherwise gzips/buffers
  the stream or drops silent connections).
- When a milestone changes the design, update `docs/architecture.md` and `docs/uml.md` and re-export the images
  (`docs/diagrams/tools/README.md`). Update `docs/PLAN.md` when a milestone finishes.
