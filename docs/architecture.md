# System architecture — all diagrams (whole project concept)

*Updated 11 Dec 2026. For the thesis "System design" chapter and the defense.*

These 16 technical diagrams show the **whole planned system (M0–M8)**: what is built (auth, courses, materials,
FAQ, answer router, chat, hybrid search) and what comes next (AI drafts + teacher review, topics, quizzes,
flashcards, progress, analytics, admin, cloud deployment). The thesis-style UML figures (Mongolian captions) are in
`docs/uml.md`; these technical diagrams use the same design. Parts not built yet are a **proposed design** — when a
milestone is built and differs, update the diagram.

All diagrams are **Mermaid** code. GitHub and VS Code show them as pictures. Every diagram is already exported to
`docs/diagrams/` — `NN-name.png` (high resolution, for Word) and `NN-name.svg` (sharp at any size, for LaTeX).
After changing a diagram here, export it again (or paste the code into https://mermaid.live → *Actions* → PNG/SVG).

| # | Diagram | Answers the question | Thesis section |
|---|---|---|---|
| 1 | System context | Who uses the system and what is outside it? | System overview |
| 2 | Deployment | Which programs run where (cloud + CI)? | Technology & deployment |
| 3 | Layered (backend) | How is the code organised? | Software architecture |
| 4 | Component diagram | Which module calls which? | Software architecture |
| 5 | Use-case diagram | What can each role do? | Requirements |
| 6 | ER diagram | Which tables and links are in the DB? | Database design |
| 7 | Login sequence | How does authentication work? | Security |
| 8 | Upload, ingestion & drafts | What happens to an uploaded file? | RAG — indexing |
| 9 | Answer router flowchart | How is each question answered? (**core idea**) | Answer router |
| 10 | Chat sequence (SSE) | How does the streamed answer reach the browser? | RAG — answering |
| 11 | Hybrid search | How are passages found? | Retrieval |
| 12 | Frontend page map | Which pages exist for each role? | User interface |
| 13 | Security layers | How is data protected? | Security |
| 14 | Material status states | What states can a file be in? | RAG — indexing |
| 15 | Draft review states | What states can AI-generated content be in? | Teacher review |
| 16 | Lab review sequence | How is lab work handed in, checked by AI and graded? | Lab work |

---

## 1. System context (C4 level 1)

Three kinds of users, one system, two outside things (Gemini, the old bot used only for comparison).

<!-- file: 01-system-context -->
```mermaid
flowchart LR
    S([Student]) -- "asks questions, reads topics,<br/>takes quizzes, reviews flashcards" --> SYS
    T([Teacher]) -- "uploads materials, reviews AI drafts,<br/>writes FAQ, reads analytics" --> SYS
    A([Admin]) -- "manages users,<br/>watches AI usage" --> SYS
    SYS["<b>AI Learning Assistant</b><br/>web system"]
    SYS -- "only new questions (top-5 passages)<br/>+ one-time drafts per material" --> G[(Google Gemini API<br/>gemini-3.5-flash)]
    BOT["Old Telegram bot<br/>(AI_Must prototype)"] -. "baseline for<br/>evaluation only" .-> SYS
```

**Key point:** Gemini is an *outside* service. It is called only (1) when the cheaper router steps cannot answer,
and (2) once per material, when the teacher starts it, to write draft summaries, glossary terms and quiz questions for the teacher to review.

---

## 2. Deployment diagram (production, M8)

The browser talks **only to the frontend** — `/api/*` is forwarded to FastAPI, so it stays one origin (no CORS,
first-party cookie). In development the same parts run on one laptop (ports 3000 / 8000 / 5432).

<!-- file: 02-deployment -->
```mermaid
flowchart LR
    B["Web browser<br/>(student / teacher / admin)"]

    subgraph FE["Frontend hosting (Vercel)"]
        direction TB
        PX["proxy.ts<br/>login redirect"] --> RSC["Pages<br/>(Server Components)"]
        RW["Rewrite<br/>/api/* → backend"]
    end

    subgraph BE["Backend container (Docker)"]
        direction TB
        API["FastAPI + Uvicorn<br/>REST + SSE"]
        BG["Background tasks<br/>ingestion · AI drafts"]
        EMB["Embedding model<br/>MiniLM-L12, 384-dim (local)"]
    end

    subgraph ST["Storage"]
        direction TB
        DB[("Neon PostgreSQL<br/>pgvector + pg_trgm")]
        FS[/"Neon Object Storage<br/>private bucket: materials"/]
    end

    GEM[("Google Gemini API")]
    subgraph DEV["Development"]
        direction TB
        GH["GitHub repository"] --> CI["GitHub Actions<br/>ruff · pytest · lint · build"]
    end

    B -- "HTTPS + cookie" --> PX
    B -- "fetch /api/*" --> RW
    RSC -- "apiGet() + cookie" --> API
    RW --> API
    API --> BG
    API --> EMB
    API -- "SQL (TLS)" --> DB
    API -- "S3 API (files)" --> FS
    API -- "HTTPS + API key" --> GEM
    CI -. "deploy" .-> FE
    CI -. "deploy" .-> BE
```

| Part | Technology | Why |
|---|---|---|
| Frontend | Next.js 16, TypeScript, Tailwind 4 (Vercel) | Server-side rendering, one origin for the API |
| Backend | FastAPI, SQLAlchemy 2, Pydantic v2 (Docker) | AI / RAG libraries are in Python; container runs the embedding model too |
| Database | PostgreSQL + pgvector + pg_trgm (Neon) | One DB for data, vectors and keyword search |
| File storage | Neon Object Storage (S3 API, private bucket) | Every server / computer sees the same files; the API streams them after its own permission check |
| Embeddings | fastembed MiniLM (inside the backend) | Free, multilingual, no API call per question |
| LLM | Gemini (pluggable `LLM_PROVIDER`) | Free tier, good Mongolian |
| CI/CD | GitHub Actions | Tests and checks on every push, then deploy |

Database and file storage are on Neon (`STORAGE_BACKEND=s3`); in development the same code can keep files on local
disk (`STORAGE_BACKEND=local`). The backend host (e.g. Render / Railway) is chosen in M8.

---

## 3. Layered architecture (backend)

Each layer only calls the layer below it.

<!-- file: 03-layered -->
```mermaid
flowchart TB
    L1["<b>API layer</b> — app/api/<br/>auth · courses · topics · materials · drafts · faq · search · chat<br/>learning (quiz · flashcards · progress) · calendar · analytics · admin · health<br/>(HTTP, permissions via deps.py, error codes)"]
    L2["<b>Schemas</b> — app/schemas/<br/>Pydantic: check input, shape output"]
    L3["<b>Domain / AI layer</b><br/>ai/router.py · retrieval.py · rules.py · prompt.py · llm.py · drafts.py<br/>ingest/parse.py · chunking.py · pipeline.py · faq.py<br/>learning/quiz.py · flashcards.py · analytics/stats.py"]
    L4["<b>Data layer</b> — app/models/ + core/db.py<br/>SQLAlchemy models (20 tables), Alembic migrations"]
    L5["<b>Infrastructure</b><br/>PostgreSQL · disk files · embedding model · Gemini API"]
    L1 --> L2 --> L3 --> L4 --> L5
    C["<b>core/</b><br/>config.py · security.py"] -.-> L1
    C -.-> L3
```

---

## 4. Component diagram (who calls whom)

`deps.py` (CurrentUser, require_role) is used by every router; it is left out of the arrows to keep the picture
readable. Only two components call Gemini: the answer router path (`chat.py → llm.py`) and the draft generator.

<!-- file: 04-components -->
```mermaid
flowchart LR
    subgraph API["app/api"]
        auth[auth.py]
        anal["analytics.py<br/>admin.py"]
        learn["learning.py<br/>quiz, flashcards, progress"]
        faqapi[faq.py]
        materials[materials.py]
        drafts[drafts.py]
        chat[chat.py]
        search[search.py]
    end
    subgraph AI["app/ai"]
        router[router.py<br/>route_question]
        rules[rules.py]
        retrieval[retrieval.py<br/>search_hybrid, search_faq]
        prompt[prompt.py<br/>citations]
        gen[drafts.py<br/>DraftGenerator]
        llm[llm.py<br/>Gemini client]
        emb[embeddings.py]
    end
    subgraph ING["app/ingest"]
        pipe[pipeline.py]
        parse[parse.py]
        chunk[chunking.py]
        faqparse["faq.py<br/>(FAQ DOCX parser)"]
    end
    subgraph LRN["app/learning · app/analytics"]
        quiz["quiz.py<br/>build_quiz, grade"]
        cards["flashcards.py<br/>Leitner boxes"]
        stats["stats.py<br/>routes, tokens, gaps"]
    end
    sec[core/security.py]

    search --> retrieval
    gen --> llm
    learn --> cards
    pipe --> emb
    drafts --> gen
    faqapi --> faqparse
    anal --> stats
    chat --> llm
    chat --> router
    learn --> quiz
    pipe --> chunk
    router --> prompt
    faqapi --> emb
    router --> rules
    materials --> pipe --> parse
    retrieval --> emb
    auth --> sec
    router --> retrieval
```

---

## 5. Use-case diagram (roles)

<!-- file: 05-use-cases -->
```mermaid
flowchart LR
    S(["Student"])
    T(["Teacher"])
    A(["Admin"])

    subgraph System["AI Learning Assistant"]
        direction TB
        subgraph SH["Everyone"]
            UC1(["Register (role + organization)<br/>/ log in"])
            UC3(["Ask question in chat"])
            UC4(["Open cited PDF page"])
        end
        subgraph SO["Student"]
            UC2(["Join course by code"])
            UC5(["Read topics, summaries,<br/>glossary, FAQ"])
            UC12(["Take a quiz"])
            UC13(["Review flashcards"])
            UC14(["See my progress"])
            UC20(["Hand in lab work / assignment,<br/>see grade + feedback"])
        end
        subgraph TO["Teacher"]
            UC6(["Create / edit course, topics"])
            UC7(["Upload book / lecture / lab /<br/>assignment, open by week"])
            UC21(["Optional deadline, check<br/>AI-reviewed work, grade"])
            UC15(["Review / edit / approve<br/>AI drafts"])
            UC8(["Import / edit FAQ"])
            UC9(["Test search"])
            UC10(["Manage students"])
            UC16(["Question analytics,<br/>student progress"])
        end
        subgraph AO["Admin"]
            UC11(["Manage users, roles"])
            UC19(["Manage organizations<br/>(sign-up list)"])
            UC17(["AI usage (LLM calls, tokens)"])
            UC18(["System settings"])
        end
    end

    S --> SH
    S --> SO
    T --> SH
    T --> TO
    A --> SH
    A --> AO
```

Students and teachers register themselves and pick their organization from the admin's list; admin accounts are
made by an admin (first admin: the `create_user` script).

---

## 6. ER diagram (database, 22 tables)

<!-- file: 06-er-database -->
```mermaid
erDiagram
    courses ||--o{ enrollments : "has"
    materials ||--o{ quiz_questions : "questions"
    topics |o--o{ materials : "groups"
    faq_items |o--o{ messages : "answered by"
    users ||--o{ enrollments : "student in"
    quiz_questions ||--o{ quiz_answers : "answered in"
    materials ||--o{ generation_jobs : "drafted by"
    courses ||--o{ faq_items : "has"
    conversations ||--o{ messages : "contains"
    materials ||--o| summaries : "summary"
    materials ||--o{ glossary_terms : "terms"
    users ||--o{ flashcard_reviews : "reviews"
    materials ||--o{ chunks : "split into"
    users ||--o{ conversations : "owns"
    users ||--o{ quiz_attempts : "takes"
    users ||--o{ courses : "teaches"
    courses ||--o{ materials : "has"
    glossary_terms ||--o{ flashcard_reviews : "card"
    courses ||--o{ topics : "has"
    courses ||--o{ conversations : "has"
    courses ||--o{ answer_cache : "has"
    quiz_attempts ||--o{ quiz_answers : "contains"
    courses ||--o{ course_events : "calendar"
    courses ||--o{ lab_assignments : "labs"
    materials |o--o{ lab_assignments : "task file"
    lab_assignments ||--o{ lab_submissions : "hand-ins"
    users ||--o{ lab_submissions : "hands in"
    organizations |o--o{ users : "members"

    users {
        int id PK
        string email UK
        string full_name
        string password_hash "Argon2"
        enum role "student|teacher|admin"
        bool is_active
        int organization_id FK "nullable"
    }
    organizations {
        int id PK
        string name UK
        enum kind "university|school|company|other"
        bool is_active "offered at sign-up"
    }
    courses {
        int id PK
        string title
        string code "e.g. F.CSM101"
        string join_code UK
        int teacher_id FK
        date starts_on "Monday of week 1"
    }
    enrollments {
        int id PK
        int course_id FK
        int student_id FK
    }
    topics {
        int id PK
        int course_id FK
        string title
        int position
    }
    materials {
        int id PK
        int course_id FK
        int topic_id FK
        string filename
        string content_hash "SHA-256"
        enum status "processing|ready|no_text|failed"
        int page_count
        timestamp published_at "NULL = hidden, future = scheduled"
        enum kind "book|lecture|lab|assignment"
        int week "1-16, NULL for books"
    }
    lab_assignments {
        int id PK
        int course_id FK
        int material_id FK "task file"
        enum kind "lab|assignment"
        string title
        int week
        int max_score
        timestamp opens_at "NULL = opens with its file"
        timestamp due_at "NULL = no deadline"
        bool allow_late
    }
    lab_submissions {
        int id PK
        int assignment_id FK
        int student_id FK "UK with assignment_id"
        string stored_name "file in bucket"
        bool is_late
        int attempt
        enum status "submitted|ai_reviewed|ai_failed|returned"
        float ai_score
        json ai_review "teacher only"
        float score
        text feedback
    }
    course_events {
        int id PK
        int course_id FK
        string title
        enum kind "lesson|lab|exam|deadline|other"
        timestamp starts_at
        timestamp ends_at
    }
    chunks {
        int id PK
        int material_id FK
        int course_id FK
        int page "for citations"
        text text "GIN trigram index"
        vector embedding "384, HNSW index"
    }
    generation_jobs {
        int id PK
        int material_id FK
        int created_by_id FK
        enum status "running|done|failed"
        string llm_model
        int prompt_tokens
        int output_tokens
    }
    summaries {
        int id PK
        int material_id FK
        int course_id FK
        text content
        enum review_status "draft|approved|rejected"
        int reviewed_by_id FK
    }
    glossary_terms {
        int id PK
        int material_id FK
        int course_id FK
        string term
        text definition
        int page
        vector embedding
        enum review_status
    }
    quiz_questions {
        int id PK
        int material_id FK
        int course_id FK
        text question
        json options
        int correct_index
        text explanation
        int page
        enum review_status
    }
    quiz_attempts {
        int id PK
        int student_id FK
        int course_id FK
        int topic_id FK
        int score
        int total
    }
    quiz_answers {
        int id PK
        int attempt_id FK
        int question_id FK
        int chosen_index
        bool is_correct
    }
    flashcard_reviews {
        int id PK
        int student_id FK
        int term_id FK
        int box "Leitner 1-5"
        datetime next_review_at
    }
    faq_items {
        int id PK
        int course_id FK
        string category
        text question
        text answer
        vector embedding "of the question"
    }
    conversations {
        int id PK
        int course_id FK
        int user_id FK
        string title
    }
    messages {
        int id PK
        int conversation_id FK
        text content
        int faq_item_id FK
        enum route "rule|precomputed|faq|cache|not_found|llm|error"
        json citations
        int latency_ms
        int prompt_tokens
        int output_tokens
    }
    answer_cache {
        int id PK
        int course_id FK
        string materials_version "fingerprint"
        text question
        vector embedding
        text answer
        int hit_count
    }
```

The 22nd table, `system_settings` (key → value, e.g. the daily LLM limit), has no links and is left out of the
picture. `materials.published_at` decides what students and the AI may use: new uploads are hidden (NULL), the
teacher publishes them now or schedules a later time, and only `ready` files with `published_at ≤ now` are searched.
`materials.kind`: a **book** is open at once (published at upload); **lectures** and **labs** sit in a semester
week (1–16) and open when the teacher publishes them or at their week's start (`courses.starts_on` + 7·(week−1)).
Uploading a **lab** or **assignment** (бие даалт) file also creates its `lab_assignments` row (`kind` lab /
assignment, title from the file name, `opens_at` NULL = opens with the file, `due_at` NULL = no deadline); the
teacher may add a deadline and points later. `lab_submissions` holds one hand-in per student per work item;
`ai_review` is shown only to the teacher.
`organizations` is the admin's list of schools / universities / companies; every sign-up picks one (students and
teachers sign up themselves, admins are created by an admin).

**Design choices worth saying at the defense:**
- `messages.route` + `latency_ms` + tokens, and the tokens in `generation_jobs` = the **measurement log** for the
  thesis evaluation and the analytics dashboard.
- AI-written content (`summaries`, `glossary_terms`, `quiz_questions`) has `review_status`; students only ever see
  `approved` rows.
- `chunks.course_id` is copied from the material so search filters by course without a join.
- `answer_cache.materials_version` changes when any file changes → old cached answers stop matching automatically.
- Deleting a course cascades to everything below it (`ON DELETE CASCADE`).

---

## 7. Login sequence (authentication)

<!-- file: 07-login-sequence -->
```mermaid
sequenceDiagram
    actor U as User
    participant B as Browser
    participant N as Next.js
    participant F as FastAPI /api/auth
    participant D as PostgreSQL

    U->>B: email + password
    B->>N: POST /api/auth/login
    N->>F: (rewrite) POST /api/auth/login
    F->>D: SELECT user by email
    D-->>F: user + password_hash
    F->>F: verify Argon2 hash
    alt wrong password or account deactivated by admin
        F-->>B: 401 "invalid_credentials" / 403 "inactive_user"
    else correct
        F->>F: create JWT (sub=user id, role, 7 days)
        F-->>B: 200 user + Set-Cookie access_token<br/>(httpOnly, SameSite=Lax, Secure in production)
        B->>N: GET /teacher (cookie sent automatically)
        N->>N: proxy.ts: cookie exists → continue
        N->>F: GET /api/auth/me (cookie forwarded)
        F-->>N: user, role=teacher
        N-->>B: teacher dashboard HTML
    end
```

---

## 8. Upload, ingestion & AI drafts (RAG indexing)

<!-- file: 08-upload-pipeline -->
```mermaid
flowchart TD
    A["Teacher drops PDF/DOCX<br/>(optionally picks a topic)"] --> B["POST /courses/{id}/materials"]
    B --> C{"Checks:<br/>size ≤ 50 MB?<br/>signature %PDF- / PK?<br/>same SHA-256 already?"}
    C -- fail --> X["400 / 409 error code"]
    C -- ok --> D["Save file to storage (bucket or disk)<br/>row: status = processing"]
    D --> E["202 Accepted (instantly)"]
    D --> F["Background task: process_material()"]
    F --> G["parse.py on a temp copy: text per page<br/>(pypdf / python-docx)"]
    G --> O{"PDF page without text?<br/>(scanned image)"}
    O -- "yes + Tesseract installed" --> OC["ocr.py: draw page at 300 dpi (pypdfium2)<br/>→ Tesseract mon+eng → page marked OCR"]
    O -- no --> H
    OC --> H
    H{"Legacy Mongolian font?<br/>(Çîðèëãî)"}
    H -- yes --> I["cp1251 fix + ³→ү, °→ө …"]
    H -- no --> J
    I --> J["chunking.py: ~600 chars,<br/>100 overlap, keep page number"]
    J --> K{"Any text?"}
    K -- no --> N1["status = no_text<br/>(error ocr_unavailable if no Tesseract)"]
    K -- yes --> L["embeddings.py: 384-dim vector<br/>per chunk (local model)"]
    L --> M["INSERT chunks<br/>status = ready"]
    M --> TQ["Teacher clicks «AI ноорог үүсгэх»<br/>(drafts.py → background job)"]
    TQ --> DG["DraftGenerator (one Gemini job):<br/>summary · glossary terms · quiz questions<br/>as JSON, each with a page number"]
    DG --> RQ["Saved as review_status = draft<br/>→ teacher review queue"]
    F -. exception .-> N2["status = failed + error"]
    E --> P["UI polls every few seconds<br/>until status ≠ processing"]

    style DG fill:#5b2a86,color:#fff
```

Purple = the one-time LLM call per material, started by the teacher (so the free Gemini quota is not spent on files nobody needs drafts for). Its cost is shared by every student who later reads the summary,
takes the quiz or reviews the flashcards.

---

## 9. The answer router (core of the thesis)

Cheap steps first; the LLM is the **last** step. Latencies measured in M3.

<!-- file: 09-answer-router -->
```mermaid
flowchart TD
    Q["Student question"] --> R1{"Step 1a · Rules<br/>whole message is small talk?"}
    R1 -- yes --> A1["Fixed reply<br/><b>route=rule</b> · ~2 ms"]
    R1 -- no --> R1b{"Step 1b · Intent<br/>«summary of lecture N», «quiz me»,<br/>«what is TERM»?"}
    R1b -- yes --> A1b["Teacher-approved summary,<br/>glossary or quiz link<br/><b>route=precomputed</b>"]
    R1b -- no --> E["Embed question (local model)"]
    E --> FU{"Follow-up?<br/>(«дэлгэрэнгүй», «үүнийг», ≤3 words)"}
    FU -- yes --> R4
    FU -- no --> R2{"Step 2 · Teacher FAQ<br/>similarity ≥ 0.75<br/>and same numbers?"}
    R2 -- yes --> A2["Teacher's answer<br/>(+2nd if near-tie)<br/><b>route=faq</b> · ~48 ms"]
    R2 -- no --> R3{"Step 3 · Answer cache<br/>similarity ≥ 0.92,<br/>same materials version,<br/>same numbers?"}
    R3 -- yes --> A3["Saved answer + citations<br/><b>route=cache</b> · ~17 ms"]
    R3 -- no --> R4["Hybrid search (meaning + keywords)"]
    R4 --> G{"Step 4 · Gate<br/>meaning ≥ 0.50<br/>or ≥ 0.40 + keyword?"}
    G -- no --> A4["«Материалд олдсонгүй»<br/><b>route=not_found</b> · ~59 ms<br/>(shown to teacher as a gap)"]
    G -- yes --> LIM{"Daily LLM limit reached?<br/>(admin setting, system_settings)"}
    LIM -- yes --> A5["«Today's AI limit is used up»<br/><b>route=error</b> · FAQ etc. still work"]
    LIM -- no --> L["Step 5 · Gemini with top-5 passages<br/>[n] markers → citations in code<br/><b>route=llm</b> · 4–25 s"]
    L --> C["Save to answer cache<br/>(not for follow-ups)"]

    style A1 fill:#1f6f4a,color:#fff
    style A1b fill:#1f6f4a,color:#fff
    style A2 fill:#1f6f4a,color:#fff
    style A3 fill:#1f6f4a,color:#fff
    style A4 fill:#7a5a14,color:#fff
    style A5 fill:#7a2a2a,color:#fff
    style L fill:#5b2a86,color:#fff
```

Green = no AI cost. Purple = the only step that costs an LLM call. `not_found` questions appear in the teacher's
analytics as "missing in the materials" — a hint to add a file or an FAQ entry.

---

## 10. Chat sequence with streaming (SSE)

<!-- file: 10-chat-sequence -->
```mermaid
sequenceDiagram
    actor S as Student
    participant B as Browser (Chat.tsx)
    participant N as Next.js proxy
    participant C as FastAPI chat.py
    participant R as router.py
    participant D as PostgreSQL
    participant G as Gemini

    S->>B: types a question
    B->>N: POST /api/courses/2/chat {message}
    N->>C: forward (no gzip: Cache-Control no-transform)
    C->>D: save user message
    C-->>B: event: meta (conversation id)
    C->>R: route_question()
    R->>D: approved content / FAQ / cache / hybrid search
    alt answered without the LLM (rule, precomputed, faq, cache, not_found)
        R-->>C: RoutedAnswer
        C-->>B: event: route + full answer
    else new question
        R-->>C: LLMPlan (prompt + 5 sources)
        C-->>B: event: route = llm
        C->>G: stream_chat(prompt)
        loop every 5 s while waiting
            C-->>B: ": still thinking" (heartbeat)
        end
        loop text pieces
            G-->>C: text chunk
            C-->>B: event: delta (text)
        end
        C->>C: [n] → citations (file + page), drop invalid [n]
    end
    C->>D: save answer, route, latency, tokens (+ cache entry)
    C->>D: follow-ups (approved terms / summary) + a practice quiz item of the cited pages
    C-->>B: event: done (citations + follow-ups + practice, no correct answer)
    B->>S: Markdown answer (lists, tables, code, diagram), citation chips, follow-up buttons, practice card
    Note over G,C: 429 / 503 / timeout → fallback gemini-3.5-flash-lite
```

---

## 11. Hybrid search

<!-- file: 11-hybrid-search -->
```mermaid
flowchart LR
    Q["Question"] --> V["Embed → vector"]
    Q --> K["Keywords<br/>(drop stopwords like «гэж юу вэ»)"]
    V --> VS["pgvector HNSW<br/>cosine similarity<br/>(meaning)"]
    K --> KS["pg_trgm GIN index<br/>word_similarity ≥ 0.6<br/>IDF weight (rare words count more)"]
    VS --> F["Score fusion<br/>0.5 · meaning + 0.5 · keyword / max"]
    KS --> F
    F --> TOP["Top 5 passages<br/>+ best meaning score for the gate"]
```

Measured on 18 gold questions: **hit@5 56% (vector only) → 94% (hybrid)**, MRR 0.40 → 0.75. The same search also
finds glossary terms for the `precomputed` step and is re-measured in M7 on ~50 real student questions.

---

## 12. Frontend page map

<!-- file: 12-page-map -->
```mermaid
flowchart TD
    Home["/ landing page"] --> Login["/login"]
    Home --> Register["/register"]
    Login --> Role{"role?"}
    Role -- teacher --> TDash["/teacher<br/>my courses, create course"]
    Role -- student --> SDash["/student<br/>my courses, join by code"]
    Role -- admin --> ADash["/admin<br/>overview"]
    Register -- "student + organization" --> SDash
    Register -- "teacher + organization" --> TDash

    SDash --> SCal["/student/calendar<br/>events, unlocks, lab deadlines, card reviews"]
    SDash --> SC["/student/courses/[id]<br/>published materials, FAQ"]
    SC --> STopic["…/study<br/>summaries + glossary"]
    SC --> SChat["…/chat"]
    SC --> SQuiz["…/quiz"]
    SC --> SCards["…/flashcards"]
    SC --> SProg["…/progress"]
    SC --> SLabs["…/labs<br/>hand in, deadline, grade"]
    SC --> SAsg["…/assignments<br/>бие даалт: hand in, grade"]
    SC --> SMat["…/materials/[mid]<br/>PDF viewer ?page=N"]
    SChat -- "citation click" --> SMat

    TDash --> TCal["/teacher/calendar<br/>add classes, exams, deadlines"]
    TDash --> TC["/teacher/courses/[id]<br/>overview"]
    TC --> TMats["…/materials<br/>book, weeks 1-16 (lecture | lab), assignments"]
    TC --> TLabs["…/labs<br/>from uploaded lab files"]
    TLabs --> TLab["…/labs/[labId]<br/>hand-ins, AI review, grade"]
    TC --> TAsg["…/assignments<br/>from uploaded бие даалт files"]
    TAsg --> TAsgOne["…/assignments/[labId]<br/>hand-ins, AI review, grade"]
    TC --> TDrafts["…/drafts<br/>review queue"]
    TC --> TFaq["…/faq"]
    TC --> TSearch["…/search (test search)"]
    TC --> TChat["…/chat"]
    TC --> TProg["…/progress<br/>student progress"]
    TC --> TAnal["…/analytics<br/>routes, gaps"]
    TC --> TMat["…/materials/[mid]<br/>PDF + extracted text"]

    ADash --> AUsers["/admin/users<br/>role, organization, active"]
    ADash --> AOrgs["/admin/organizations<br/>sign-up list"]
    ADash --> AUsage["/admin/usage<br/>LLM calls, tokens"]
    ADash --> ASet["/admin/settings"]
```

---

## 13. Security layers

<!-- file: 13-security-layers -->
```mermaid
flowchart TB
    L1["<b>Layer 1 · Browser → Next.js</b><br/>HTTPS in production · proxy.ts: no cookie → redirect /login (fast, optimistic)"]
    L2["<b>Layer 2 · Cookie</b><br/>JWT in httpOnly cookie (JS can't read it), SameSite=Lax (blocks CSRF), Secure"]
    L3["<b>Layer 3 · FastAPI dependencies</b><br/>CurrentUser decodes JWT · is_active · require_role(teacher / admin)"]
    L4["<b>Layer 4 · Ownership checks</b><br/>get_visible_course / get_managed_course — no access → 404 (hide that it exists)"]
    L5["<b>Layer 5 · Content checks</b><br/>students see only approved drafts · quiz answers graded on the server · own conversations only"]
    L6["<b>Layer 6 · Input checks</b><br/>Pydantic schemas · file size + signature · daily LLM limit (system_settings)"]
    L7["<b>Layer 7 · Secrets & data</b><br/>Argon2 password hashes · keys only in .env / host secrets · no personal data sent to Gemini"]
    L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7
```

---

## 14. Material status (state diagram)

<!-- file: 14-material-states -->
```mermaid
stateDiagram-v2
    [*] --> processing : upload (202)
    processing --> ready : text found, chunks saved
    processing --> no_text : no text, OCR missing or found nothing
    processing --> failed : error while reading
    failed --> processing : teacher clicks "reprocess"
    no_text --> processing : reprocess
    ready --> processing : reprocess
    ready --> [*] : delete (file, chunks, drafts removed)
    note right of ready
        Scanned pages are read with OCR (Tesseract);
        materials.ocr_pages lists them for the teacher to check.
        Separately, published_at decides who sees it:
        a book is published at upload; a lecture, lab
        or assignment is hidden, then published now, scheduled, or
        opened at its week start. Students and the AI
        use only ready files with published_at before now.
    end note
```

When a material is `ready`, the teacher can start its AI draft job (diagram 15).

---

## 15. Draft review status (state diagram)

Every AI-written summary, glossary term and quiz question goes through the teacher before a student sees it.

<!-- file: 15-draft-states -->
```mermaid
stateDiagram-v2
    [*] --> draft : DraftGenerator saves it (Gemini, once per material)
    draft --> approved : teacher approves (may edit first)
    draft --> rejected : teacher rejects
    approved --> draft : teacher edits again
    approved --> [*] : material deleted
    rejected --> [*] : material deleted
    note right of approved
        Only approved content is shown to students
        and used by the router (route = precomputed),
        quizzes and flashcards.
    end note
    note left of rejected
        Generating again only adds new items:
        no 2nd summary, duplicates skipped.
        Rejected items stay so they are not proposed again.
    end note
```

---

## 16. Lab work: hand-in, AI review, teacher grade (sequence)

<!-- file: 16-lab-review-sequence -->
```mermaid
sequenceDiagram
    actor S as Student
    actor T as Teacher
    participant API as FastAPI /labs
    participant St as Storage (bucket)
    participant BG as Background task
    participant G as Gemini
    participant DB as PostgreSQL

    T->>API: POST /courses/{id}/materials (lab or assignment file, week)
    API->>DB: materials row + lab_assignments row (opens with the file, no deadline)
    T->>API: POST /materials/publish, optional PATCH /labs/{lab} (due_at, max_score)
    S->>API: POST /labs/{lab}/submission (PDF or DOCX)
    API->>API: size + file signature, late? allow_late?
    API->>St: put file
    API->>DB: lab_submissions status = submitted
    API-->>S: 202 "Илгээсэн, багш шалгаж байна"
    API->>BG: review_submission(id)
    BG->>DB: daily LLM limit reached?
    BG->>St: local_copy of the hand-in, lab task file
    BG->>G: task + student text (as data) + JSON schema
    G-->>BG: score, summary, strengths, issues, suggestions
    BG->>DB: ai_review, status = ai_reviewed (or ai_failed + code)
    T->>API: GET /labs/{lab}/submissions
    API-->>T: roster with AI review (teacher only)
    T->>API: PATCH submission (score, feedback, return_to_student)
    API->>DB: status = returned
    S->>API: GET /labs
    API-->>S: score + feedback (never the AI review)
```

The AI only prepares a review; the grade the student sees is always the teacher's. A failed review
(limit reached, scanned file without text, Gemini error) leaves the work for the teacher to grade by hand.

