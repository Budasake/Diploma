# UML diagrams for the thesis (chapters 2 and 3)

*Updated 11 Dec 2026.* The diagrams show the **whole project concept (M0–M8)**, not only what is built so far.
Same diagram set and numbering style as the two example MUST theses (B210910871, B222270821):
chapter 2 = **analysis** (шинжилгээ), chapter 3 = **design** (зохиомж). Labels are in Mongolian like theirs;
class/method names stay in English, as they will be in the code.

**Ready images:** `docs/diagrams/uml/` — a `.png` (for Word) and an `.svg` (for LaTeX) for every figure.
Figures 2.1–2.3 and 3.1 are drawn by small Python scripts in `docs/diagrams/uml/src/` (`python3 usecase.py`,
`python3 architecture.py` write the `.svg`); all others are Mermaid code below — paste into mermaid.live to edit.
Each figure has a short Mongolian description you can adapt for the text under the figure.

## Built vs planned (for you — not for the thesis text)

| Part | Milestone | Status |
|---|---|---|
| Auth, courses, join code, materials + ingestion, FAQ, PDF viewer, test search | M1–M2c | ✅ built |
| Answer router (rule → FAQ → cache → gate → LLM), streaming chat, citations, hybrid search | M3–M3b | ✅ built |
| AI drafts (summary, glossary, quiz questions) + teacher review queue; router step 1b answers from approved content (`route = precomputed`) | M4 | ✅ built |
| Topics, quizzes + attempts, flashcards (Leitner boxes), student progress | M5 | ✅ built |
| Teacher analytics (top questions, not-found gaps, LLM share), admin users / AI usage / settings | M6 | ✅ built |
| Hosted deployment + CI | M8 | ⬜ planned |

When a milestone is built, check that the code matches these diagrams (names of tables, endpoints, pages) and
adjust whichever differs. The planned designs below are a proposal — change them freely while building.

| Зураг | Нэр | File |
|---|---|---|
| 2.1 | Оюутны юзкейс диаграмм | `2.1-usecase-student` |
| 2.2 | Багшийн юзкейс диаграмм | `2.2-usecase-teacher` |
| 2.3 | Админы юзкейс диаграмм | `2.3-usecase-admin` |
| 2.4 | Шинжилгээний класс диаграмм | `2.4-analysis-class` |
| 2.5 | Нэвтрэх, бүртгүүлэх дарааллын диаграмм | `2.5-login-sequence` |
| 2.6 | Асуулт асуух дарааллын диаграмм | `2.6-ask-sequence` |
| 2.7 | Үйл ажиллагааны диаграмм | `2.7-activity` |
| 3.1 | Системийн архитектур | `3.1-architecture` |
| 3.2 | Зохиомжийн шатны класс диаграмм | `3.2-design-class` |
| 3.3 | Материал оруулах зохиомжийн дарааллын диаграмм | `3.3-upload-sequence` |
| 3.4 | Асуултад хариулах зохиомжийн дарааллын диаграмм | `3.4-answer-sequence` |
| 3.5 | FAQ импортлох зохиомжийн дарааллын диаграмм | `3.5-faq-import-sequence` |
| 3.6 | AI ноорог үүсгэж хянах дарааллын диаграмм | `3.6-draft-review-sequence` |
| 3.7 | Сорил өгөх дарааллын диаграмм | `3.7-quiz-sequence` |
| 3.8 | Хариулт чиглүүлэгчийн үйл ажиллагааны диаграмм | `3.8-router-activity` |
| 3.9 | Өгөгдлийн сангийн ерөнхий схем | `3.9-database-schema` |
| 3.10 | Байршуулалтын диаграмм | `3.10-deployment` |
| 3.11 | Лабораторийн ажил, бие даалт шалгах дарааллын диаграмм | `3.11-lab-review-sequence` |
| 3.12–3.23 | Интерфейсийн зургууд | `docs/diagrams/ui/*.png` (built pages; add M4–M6 pages after they exist) |

---

## Зураг 2.1: Оюутны юзкейс диаграмм

![Оюутны юзкейс диаграмм](diagrams/uml/2.1-usecase-student.png)

> Оюутан бүртгүүлж нэвтэрсний дараа нэгдэх кодоор хичээлд элсэнэ. Хичээлийн сэдэв, материал, багшийн баталсан
> хураангуй ба нэр томьёо, FAQ-г үзэж, AI туслахаас асуулт асууна. «Асуулт асуух» нь «Хариултыг чиглүүлэх»-ийг
> заавал агуулна (include), «Ишлэлийн PDF хуудас нээх» нь нэмэлт үйлдэл (extend). Мөн сорил өгч оноо авах,
> флэшкартаар давтах, өөрийн ахицаа харах боломжтой.

## Зураг 2.2: Багшийн юзкейс диаграмм

![Багшийн юзкейс диаграмм](diagrams/uml/2.2-usecase-teacher.png)

> Багш хичээл, сэдэв үүсгэж материал оруулна. Материал оруулсны дараа AI-аар нэг удаа хураангуй, нэр томьёо,
> сорилын асуултын ноорог үүсгэж болно (extend). Ноорог бүрийг багш хянаж, засаж, баталсны дараа л оюутанд
> харагдана. Мөн FAQ импортлох, AI туслахыг оюутан шиг турших, туршилтын хайлт хийх, оюутнуудаа удирдах,
> оюутнуудын асуултын анализ болон ахицыг харна.

## Зураг 2.3: Админы юзкейс диаграмм

![Админы юзкейс диаграмм](diagrams/uml/2.3-usecase-admin.png)

> Админ хэрэглэгчдийг удирдаж (багшийн эрх олгох, идэвхгүй болгох), бүх хичээлийг удирдах эрхтэй. Мөн AI-ийн
> ашиглалт буюу LLM дуудлагын тоо, токены хэрэглээг хянаж, системийн тохиргоог өөрчилнө.

---

## Зураг 2.4: Шинжилгээний класс диаграмм

<!-- file: 2.4-analysis-class -->
```mermaid
classDiagram
    direction TB
    class User {
        -id : int
        -email : String
        -full_name : String
        -password_hash : String
        -role : UserRole
        -is_active : bool
        -organization : Organization
        +register() void
        +login() void
        +logout() void
    }
    class Course {
        -id : int
        -title : String
        -code : String
        -join_code : String
        +create() void
        +update() void
        +regenerateJoinCode() void
    }
    class Enrollment {
        -id : int
        -created_at : DateTime
        +join(code) void
        +remove() void
    }
    class Topic {
        -id : int
        -title : String
        -position : int
        +create() void
        +reorder() void
    }
    class Material {
        -id : int
        -filename : String
        -content_hash : String
        -status : MaterialStatus
        -page_count : int
        +upload() void
        +process() void
        +generateDrafts() void
    }
    class Chunk {
        -id : int
        -page : int
        -text : String
        -embedding : vector384
        +search(question) Chunk[]
    }
    class FaqItem {
        -id : int
        -category : String
        -question : String
        -answer : String
        +importDocx(file) void
    }
    class Summary {
        -id : int
        -content : String
        -status : ReviewStatus
        +approve() void
        +reject() void
    }
    class GlossaryTerm {
        -id : int
        -term : String
        -definition : String
        -page : int
        -status : ReviewStatus
        +approve() void
    }
    class QuizQuestion {
        -id : int
        -question : String
        -options : String[]
        -correct_index : int
        -explanation : String
        -status : ReviewStatus
        +approve() void
    }
    class QuizAttempt {
        -id : int
        -score : int
        -total : int
        -finished_at : DateTime
        +start() void
        +submit(answers) void
    }
    class FlashcardReview {
        -id : int
        -box : int
        -next_review_at : DateTime
        +review(known) void
    }
    class Conversation {
        -id : int
        -title : String
        +delete() void
    }
    class Message {
        -id : int
        -content : String
        -route : Route
        -citations : JSON
        -latency_ms : int
        -prompt_tokens : int
    }
    class CachedAnswer {
        -id : int
        -question : String
        -answer : String
        -hit_count : int
        +lookup(question) CachedAnswer
    }
    class UserRole {
        <<enumeration>>
        student
        teacher
        admin
    }
    class ReviewStatus {
        <<enumeration>>
        draft
        approved
        rejected
    }
    class Route {
        <<enumeration>>
        rule
        precomputed
        faq
        cache
        not_found
        llm
        error
    }

    User "1" --> "0..*" Course : заадаг
    User "1" --> "0..*" Enrollment : элсдэг
    Course "1" --> "0..*" Enrollment
    Course "1" *-- "0..*" Topic
    Topic "0..1" --> "0..*" Material
    Course "1" --> "0..*" Material
    Material "1" *-- "0..*" Chunk : хуваагдана
    Material "1" --> "0..1" Summary
    Material "1" --> "0..*" GlossaryTerm
    Material "1" --> "0..*" QuizQuestion
    Course "1" --> "0..*" FaqItem
    User "1" --> "0..*" QuizAttempt : өгдөг
    QuizAttempt "0..*" --> "1..*" QuizQuestion
    User "1" --> "0..*" FlashcardReview
    FlashcardReview "0..*" --> "1" GlossaryTerm
    User "1" --> "0..*" Conversation
    Conversation "1" *-- "1..*" Message
    Course "1" --> "0..*" CachedAnswer
    User ..> UserRole
    Summary ..> ReviewStatus
    Message ..> Route
```

> Шинжилгээний класс диаграмм нь системийн үндсэн классууд болон тэдгээрийн хамаарлыг харуулна. Багш олон
> хичээл заах ба хичээл нь сэдвүүдэд хуваагдсан материалтай. Материал бүр утгын вектортой хэсгүүдэд (Chunk)
> хуваагдаж, AI-аар үүсгэсэн хураангуй (Summary), нэр томьёо (GlossaryTerm), сорилын асуулт (QuizQuestion)-тай
> байна. Эдгээр нь ReviewStatus төлөвтэй бөгөөд багш баталсны (approved) дараа л оюутанд харагдана. Оюутан
> сорил өгч (QuizAttempt), нэр томьёог флэшкартаар давтана (FlashcardReview). Мессеж бүрт ямар алхмаар
> хариулсныг (Route) хадгалдаг нь системийн үнэлгээнд ашиглагдана.

---

## Зураг 2.5: Нэвтрэх, бүртгүүлэх дарааллын диаграмм

<!-- file: 2.5-login-sequence -->
```mermaid
sequenceDiagram
    actor U as Хэрэглэгч
    participant UI as Нэвтрэх UI
    participant A as AuthController
    participant D as Database

    alt Бүртгэлгүй бол
        U->>UI: 1: Бүртгүүлэх(эрх, байгууллага, нэр, и-мэйл, нууц үг)
        UI->>A: 1.1: register(data)
        A->>D: 1.1.1: И-мэйл давхардал, байгууллагыг шалгах
        D-->>A: 1.1.2: boolean
        alt И-мэйл бүртгэлтэй бол
            A-->>UI: 1.1.3: 409 email_taken
            UI-->>U: 1.1.4: «И-мэйл бүртгэлтэй байна»
        else Шинэ и-мэйл бол
            A->>D: 1.1.5: hash_password() → хэрэглэгч хадгалах
            A-->>UI: 1.1.6: JWT cookie + хэрэглэгч
            UI-->>U: 1.1.7: Оюутан эсвэл багшийн самбар руу шилжих
        end
    else Бүртгэлтэй бол
        U->>UI: 2: Нэвтрэх(и-мэйл, нууц үг)
        UI->>A: 2.1: login(email, password)
        A->>D: 2.1.1: Хэрэглэгчийг и-мэйлээр хайх
        D-->>A: 2.1.2: password_hash, role
        A->>A: 2.1.3: verify_password() (Argon2)
        alt Нууц үг зөв бол
            A->>A: 2.1.4: create_access_token() (JWT)
            A-->>UI: 2.1.5: httpOnly cookie + хэрэглэгч
            UI-->>U: 2.1.6: Эрхийн дагуу самбар руу шилжих
        else Нууц үг буруу бол
            A-->>UI: 2.1.7: 401 invalid_credentials
            UI-->>U: 2.1.8: «И-мэйл эсвэл нууц үг буруу»
        end
    end
```

> Хэрэглэгч бүртгүүлэхдээ оюутан эсвэл багш эсэхээ болон байгууллагаа (админы жагсаалтаас) сонгоно. Систем
> и-мэйл давхардаж буй эсэх, байгууллага идэвхтэй эсэхийг шалгаж, нууц үгийг Argon2 алгоритмаар хэшлэн
> хадгална. Нэвтрэх үед нууц үгийг хэштэй харьцуулж, зөв бол JWT токеныг httpOnly cookie-д хийж буцаана.
> Ингэснээр JavaScript токеныг уншиж чадахгүй тул аюулгүй байдал хангагдана.

---

## Зураг 2.6: Асуулт асуух дарааллын диаграмм

<!-- file: 2.6-ask-sequence -->
```mermaid
sequenceDiagram
    actor S as Оюутан
    participant UI as Чат UI
    participant C as ChatController
    participant R as AnswerRouter
    participant D as Database
    participant G as Gemini API

    S->>UI: 1: Асуулт бичих
    UI->>C: 1.1: Асуулт илгээх
    C->>R: 1.2: route_question(асуулт)
    alt Мэндчилгээ, талархал бол
        R-->>C: 1.3: Бэлэн хариулт (rule)
    else Хураангуй, нэр томьёо, сорил хүссэн бол
        R->>D: 1.4: Батлагдсан агуулга хайх
        R-->>C: 1.5: Багшийн баталсан хариулт (precomputed)
    else FAQ-д утгаараа ижил асуулт байвал
        R->>D: 1.6: FAQ хайх
        R-->>C: 1.7: Багшийн хариулт (faq)
    else Өмнө нь хариулсан бол
        R->>D: 1.8: Хариултын кэш хайх
        R-->>C: 1.9: Хадгалсан хариулт (cache)
    else Материалд хамааралгүй бол
        R->>D: 1.10: Материалаас хайх
        R-->>C: 1.11: «Материалд олдсонгүй» (not_found)
    else Шинэ асуулт бол
        R->>D: 1.12: Материалаас хамгийн тохирох 5 хэсэг авах
        R-->>C: 1.13: Prompt + эх сурвалжууд
        C->>G: 1.14: Хариулт үүсгэх хүсэлт
        G-->>C: 1.15: Хариултын текст (хэсэгчлэн)
        C->>D: 1.16: Кэшэд хадгалах (llm)
    end
    C->>D: 1.17: Мессеж, route, хугацааг хадгалах
    C-->>UI: 1.18: Хариулт + ишлэл
    UI-->>S: 1.19: Хариулт, эх сурвалжийн хуудсыг харуулах
```

> Энэ диаграмм нь ажлын гол санаа болох хариулт чиглүүлэгчийг харуулна. Асуулт бүрт систем эхлээд хямд
> алхмуудыг (дүрэм, багшийн баталсан агуулга, FAQ, кэш, хамааралгүй эсэх) шалгаж, зөвхөн шинэ асуултад Gemini
> загварыг дуудна.

---

## Зураг 2.7: Үйл ажиллагааны диаграмм

<!-- file: 2.7-activity -->
```mermaid
flowchart TD
    start((" ")) --> home(Нүүр хуудас)
    home --> d1{Бүртгэлтэй эсэх}
    d1 -- Үгүй --> reg(Бүртгүүлэх: оюутан/багш,<br/>байгууллага, нэр, и-мэйл, нууц үг)
    reg --> d2{И-мэйл<br/>давхардсан эсэх}
    d2 -- Тийм --> reg
    d2 -- Үгүй --> role
    d1 -- Тийм --> login(И-мэйл, нууц үг оруулах)
    login --> d3{Нууц үг<br/>зөв эсэх}
    d3 -- Үгүй --> login
    d3 -- Тийм --> role{Хэрэглэгчийн эрх}

    role -- Оюутан --> s1(Хичээлд кодоор нэгдэх)
    s1 --> s2(Хичээл, сэдэв сонгох)
    s2 --> sd{Юу хийх вэ}
    sd -- Асуух --> s3(Асуулт бичиж<br/>ишлэлтэй хариулт авах)
    sd -- Сорил --> s4(Сорил өгч<br/>оноо, тайлбар харах)
    sd -- Давтах --> s5(Флэшкартаар<br/>нэр томьёо давтах)
    s3 --> s6(Ахицаа харах)
    s4 --> s6
    s5 --> s6
    s6 --> e1(((" ")))

    role -- Багш --> t1(Хичээл, сэдэв үүсгэх)
    t1 --> t2(Материал оруулах)
    t2 --> d5{Боловсруулалт<br/>амжилттай эсэх}
    d5 -- Үгүй --> t3(Дахин боловсруулах)
    t3 --> d5
    d5 -- Тийм --> t4(AI ноорог үүсгэх)
    t4 --> t5(Ноорог хянаж<br/>батлах, засах)
    t5 --> t6(FAQ импортлох)
    t6 --> t7(Нэгдэх кодыг<br/>оюутнуудад өгөх)
    t7 --> t8(Асуултын анализ,<br/>оюутны ахиц харах)
    t8 --> e2(((" ")))

    role -- Админ --> a1(Хэрэглэгч удирдах)
    a1 --> a2(AI ашиглалт харах)
    a2 --> a3(Системийн тохиргоо)
    a3 --> e3(((" ")))

    classDef act fill:#BFE3F7,stroke:#1F5F8B,color:#000
    classDef node0 fill:#000,stroke:#000,color:#000
    class home,reg,login,s1,s2,s3,s4,s5,s6,t1,t2,t3,t4,t5,t6,t7,t8,a1,a2,a3,d1,d2,d3,d5,role,sd act
    class start,e1,e2,e3 node0
```

> Үйл ажиллагааны диаграмм нь хэрэглэгч системд нэвтэрснээс хойш эрхийн дагуу хийх үндсэн үйлдлүүдийг
> харуулна. Оюутан асуулт асуух, сорил өгөх, флэшкартаар давтах замаар суралцаж, ахицаа хянана. Багш материал
> оруулж, AI-ийн ноорог хянан баталж, оюутнуудын асуулт ба ахицыг шинжилнэ.

---

## Зураг 3.1: Системийн архитектур

![Системийн архитектур](diagrams/uml/3.1-architecture.png)

> Систем гурван давхаргат архитектуртай: Next.js дээрх фронтенд, FastAPI дээрх бекэнд, PostgreSQL өгөгдлийн
> сан. Хөтөч зөвхөн Next.js-тэй харилцах ба `/api/*` хүсэлтийг Next.js бекэнд рүү дамжуулдаг тул cookie
> аюулгүй, CORS тохиргоо шаардлагагүй. Router бүр өөрийн сервистэй: AnswerRouter асуултад хариулт чиглүүлж,
> DraftGenerator материал бүрт нэг удаа ноорог үүсгэнэ — Gemini API-г зөвхөн эдгээр хоёр дуудна. Утгын
> векторыг локал загвараар (MiniLM) тооцдог тул API зардалгүй.

---

## Зураг 3.2: Зохиомжийн шатны класс диаграмм

<!-- file: 3.2-design-class -->
```mermaid
classDiagram
    direction TB
    class AuthForms {
        <<boundary>>
        +submitLogin(email, password) void
        +submitRegister(data) void
    }
    class MaterialsManager {
        <<boundary>>
        +uploadFile(file, kind, week) void
        +publishByWeek(ids) void
        +pollStatus() void
    }
    class LabPages {
        <<boundary>>
        +uploadTaskFile(file, kind, week) void
        +submitWork(file, note) void
        +gradeSubmission(score, feedback) void
    }
    class DraftReviewPage {
        <<boundary>>
        +generate(materialId) void
        +approve(id, edits) void
        +reject(id) void
    }
    class FaqManager {
        <<boundary>>
        +importDocx(file) void
    }
    class Chat {
        <<boundary>>
        +send(message) void
        +openCitation(n) void
    }
    class QuizPage {
        <<boundary>>
        +start(topicId) void
        +submit(answers) void
    }
    class FlashcardsPage {
        <<boundary>>
        +flip() void
        +mark(known) void
    }
    class AnalyticsDashboard {
        <<boundary>>
        +showTopQuestions() void
        +showNotFoundGaps() void
    }
    class AdminPages {
        <<boundary>>
        +manageUsers() void
        +manageOrganizations() void
        +showUsage() void
    }

    class AuthController {
        <<control>>
        +register(data) UserOut
        +login(email, password) UserOut
    }
    class MaterialController {
        <<control>>
        +upload_material(file) MaterialOut
        +reprocess_material(id) MaterialOut
        +publish_by_week(ids) MaterialOut[]
    }
    class LabController {
        <<control>>
        +sync_work(material) void
        +update_lab(deadline, max_score) LabOut
        +submit(lab_id, file) MySubmission
        +list_submissions(lab_id) Roster
        +grade(submission_id, score, feedback) TeacherSubmission
    }
    class DraftController {
        <<control>>
        +generate_drafts(material_id) JobOut
        +list_drafts(status) DraftOut[]
        +approve(id, edits) DraftOut
        +reject(id) void
    }
    class FaqController {
        <<control>>
        +import_faq(file) FaqImportResult
    }
    class ChatController {
        <<control>>
        +chat(message) SSE
    }
    class LearningController {
        <<control>>
        +start_quiz(topic_id) QuizOut
        +submit_quiz(attempt_id, answers) ResultOut
        +due_flashcards() CardOut[]
        +review_card(id, known) void
    }
    class AnalyticsController {
        <<control>>
        +top_questions(course_id) Stat[]
        +route_share(course_id) Stat[]
    }
    class AdminController {
        <<control>>
        +list_users() UserOut[]
        +set_role(id, role) void
        +usage() UsageOut
    }
    class AnswerRouter {
        <<control>>
        +route_question(q, history) RoutedAnswer
        +passes_gate(found) bool
    }
    class RetrievalService {
        <<control>>
        +search_faq(vector) FaqHit[]
        +search_hybrid(q, vector) HybridResult
    }
    class IngestPipeline {
        <<control>>
        +process_material(id) void
    }
    class DraftGenerator {
        <<control>>
        +run_job(job_id) void
        +parse_json(text) Drafts
    }
    class LabReviewer {
        <<control>>
        +review_submission(id) void
        +parse_review(data, max_score) AiReview
    }
    class LearningService {
        <<control>>
        +build_quiz(topic, n) QuizQuestion[]
        +grade(attempt) int
        +next_box(card, known) int
    }
    class LLMClient {
        <<control>>
        +stream_chat(system, turns) LLMStream
        +generate_json(prompt) str
    }

    class Material { <<entity>> }
    class Chunk { <<entity>> }
    class FaqItem { <<entity>> }
    class Summary { <<entity>> }
    class GlossaryTerm { <<entity>> }
    class QuizQuestion { <<entity>> }
    class QuizAttempt { <<entity>> }
    class FlashcardReview { <<entity>> }
    class Message { <<entity>> }
    class User { <<entity>> }
    class LabAssignment { <<entity>> }
    class LabSubmission { <<entity>> }

    AuthForms --> AuthController
    MaterialsManager --> MaterialController
    DraftReviewPage --> DraftController
    FaqManager --> FaqController
    Chat --> ChatController
    QuizPage --> LearningController
    FlashcardsPage --> LearningController
    AnalyticsDashboard --> AnalyticsController
    AdminPages --> AdminController
    LabPages --> LabController

    MaterialController --> IngestPipeline
    DraftController --> DraftGenerator
    ChatController --> AnswerRouter
    ChatController --> LLMClient
    DraftGenerator --> LLMClient
    LabController --> LabReviewer
    LabReviewer --> LLMClient
    AnswerRouter --> RetrievalService
    LearningController --> LearningService

    AuthController --> User
    AdminController --> User
    IngestPipeline --> Chunk
    MaterialController --> Material
    FaqController --> FaqItem
    DraftGenerator --> Summary
    DraftGenerator --> GlossaryTerm
    DraftGenerator --> QuizQuestion
    AnswerRouter --> GlossaryTerm
    RetrievalService --> Chunk
    LabController --> LabAssignment
    LabReviewer --> LabSubmission
    LearningService --> QuizAttempt
    LearningService --> FlashcardReview
    AnalyticsController --> Message
```

> Зохиомжийн шатны класс диаграммд классуудыг boundary (хэрэглэгчийн интерфейс — React хуудас, компонент),
> control (бизнес логик — FastAPI router болон сервисүүд), entity (өгөгдлийн сангийн хүснэгт) гэж гурав
> ангилсан. LLMClient-ийг зөвхөн ChatController (шинэ асуулт) ба DraftGenerator (нэг удаагийн ноорог)
> ашигладаг нь LLM дуудлагыг хязгаарлах зохиомжийн шийдвэрийг харуулна.

---

## Зураг 3.3: Материал оруулах зохиомжийн дарааллын диаграмм

<!-- file: 3.3-upload-sequence -->
```mermaid
sequenceDiagram
    actor T as Багш
    participant UI as MaterialsManager
    participant MC as MaterialController
    participant IP as IngestPipeline
    participant EM as Embeddings
    participant D as Database

    T->>UI: 1: Файл чирж оруулах (PDF/DOCX)
    UI->>MC: 1.1: upload_material(file)
    MC->>MC: 1.2: Хэмжээ (≤ 50 MB), файлын төрөл шалгах
    alt Буруу эсвэл хэт том файл
        MC-->>UI: 1.3: 413 file_too_large / 415 unsupported_file_type
        UI-->>T: 1.4: Алдааны мэдэгдэл
    else Зөв файл
        MC->>D: 1.5: SHA-256-аар давхардал шалгах
        alt Давхардсан бол
            MC-->>UI: 1.6: 409 duplicate_material
        else Шинэ файл бол
            MC->>D: 1.7: Material хадгалах (status = processing)
            MC-->>UI: 1.8: 202 Accepted
            MC-)IP: 1.9: process_material() (background)
            IP->>IP: 1.10: parse_file() (скан хуудсыг OCR-оор) → chunk_pages()
            IP->>EM: 1.11: embed_texts(хэсгүүд)
            EM-->>IP: 1.12: 384 хэмжээст векторууд
            IP->>D: 1.13: Chunk хадгалах, status = ready
            loop status = processing байх хооронд
                UI->>MC: 1.14: get_material(id)
                MC-->>UI: 1.15: status
            end
            UI-->>T: 1.16: «Бэлэн» төлөв харуулах
        end
    end
```

> Багш файл оруулахад систем эхлээд хэмжээ, төрөл, давхардлыг шалгана. Зөв бол файлыг хадгалж, хариуг
> шууд (202) буцаагаад уншилт, хэсэглэлт, вектор тооцооллыг арын процесст (background task) хийнэ.
> Интерфейс төлөвийг үе үе шалгаж, «Бэлэн» болмогц багшид харуулна. Үүний дараа багш AI ноорог үүсгэж болно
> (Зураг 3.6).

---

## Зураг 3.4: Асуултад хариулах зохиомжийн дарааллын диаграмм

<!-- file: 3.4-answer-sequence -->
```mermaid
sequenceDiagram
    actor S as Оюутан
    participant UI as Chat
    participant CC as ChatController
    participant AR as AnswerRouter
    participant RS as RetrievalService
    participant D as Database
    participant LL as LLMClient
    participant G as Gemini API

    S->>UI: 1: Асуулт бичих
    UI->>CC: 1.1: chat(message)
    CC->>D: 1.2: Асуултыг хадгалах
    CC-->>UI: 1.3: SSE meta
    CC->>AR: 1.4: route_question(асуулт, түүх)
    alt Мэндчилгээ бол (rule)
        AR-->>CC: 1.5: match_rule() хариулт
    else Хураангуй / нэр томьёо хүссэн (precomputed)
        AR->>D: 1.6: approved Summary / GlossaryTerm хайх
        AR-->>CC: 1.7: Батлагдсан агуулга + хуудас
    else FAQ-тай төстэй ≥ 0.75 (faq)
        AR->>RS: 1.8: search_faq(vector)
        AR-->>CC: 1.9: Багшийн хариулт
    else Кэштэй төстэй ≥ 0.92 (cache)
        AR->>D: 1.10: CachedAnswer хайх
        AR-->>CC: 1.11: Хадгалсан хариулт + ишлэл
    else Хамааралгүй (not_found)
        AR->>RS: 1.12: search_hybrid()
        AR->>AR: 1.13: passes_gate() = false
        AR-->>CC: 1.14: «Материалд олдсонгүй»
    else Шинэ асуулт (llm)
        AR->>RS: 1.15: search_hybrid(асуулт, vector)
        RS-->>AR: 1.16: Шилдэг 5 хэсэг
        AR-->>CC: 1.17: LLMPlan (prompt, эх сурвалж)
        CC->>LL: 1.18: stream_chat(system, turns)
        LL->>G: 1.19: generate_content_stream()
        loop Текстийн хэсэг бүр
            G-->>LL: 1.20: текст
            LL-->>CC: 1.21: текст
            CC-->>UI: 1.22: SSE delta
        end
        CC->>CC: 1.23: extract_citations() ([n] → файл, хуудас)
        CC->>D: 1.24: CachedAnswer хадгалах
    end
    CC->>D: 1.25: Хариулт, route, latency, token хадгалах
    CC-->>UI: 1.26: SSE done (ишлэлүүд)
    UI-->>S: 1.27: Хариулт, ишлэлийн товч харуулах
```

> Хариултыг Server-Sent Events (SSE) аргаар хэсэгчлэн дамжуулдаг тул оюутан хариултыг бичигдэж буйгаар нь
> харна. Ишлэлийг LLM биш, код өөрөө [n] тэмдэгээс файлын нэр, хуудасны дугаар руу хөрвүүлдэг тул ишлэл
> үргэлж бодит хуудсыг заана.

---

## Зураг 3.5: FAQ импортлох зохиомжийн дарааллын диаграмм

<!-- file: 3.5-faq-import-sequence -->
```mermaid
sequenceDiagram
    actor T as Багш
    participant UI as FaqManager
    participant FC as FaqController
    participant FP as FaqParser
    participant EM as Embeddings
    participant D as Database

    T->>UI: 1: Асуулт/Хариулт DOCX файл сонгох
    UI->>FC: 1.1: import_faq(file)
    FC->>FC: 1.2: Хэмжээ, DOCX эсэхийг шалгах
    alt DOCX биш бол
        FC-->>UI: 1.3: 415 faq_docx_only
    else DOCX бол
        FC->>FP: 1.4: parse_faq_docx(file)
        FP-->>FC: 1.5: FaqEntry жагсаалт (ангилал, асуулт, хариулт)
        alt Асуулт олдоогүй бол
            FC-->>UI: 1.6: 422 faq_empty
        else Олдсон бол
            FC->>D: 1.7: Байгаа асуултуудтай харьцуулах
            FC->>EM: 1.8: embed_texts(шинэ асуултууд)
            FC->>D: 1.9: FaqItem нэмэх / шинэчлэх
            FC-->>UI: 1.10: Нэмсэн, шинэчилсэн тоо
            UI-->>T: 1.11: Үр дүнг харуулах
        end
    end
```

> Багшийн «Асуулт: … Хариулт: …» хэлбэртэй Word файлыг автоматаар задлан FAQ болгоно. Нэг файлыг дахин
> импортлоход давхардсан асуулт нэмэгдэхгүй, зөвхөн өөрчлөгдсөн хариулт шинэчлэгдэнэ.

---

## Зураг 3.6: AI ноорог үүсгэж хянах дарааллын диаграмм

<!-- file: 3.6-draft-review-sequence -->
```mermaid
sequenceDiagram
    actor T as Багш
    participant UI as DraftReviewPage
    participant DC as DraftController
    participant DG as DraftGenerator
    participant D as Database
    participant G as Gemini API

    T->>UI: 1: Материал сонгож «AI ноорог үүсгэх»
    UI->>DC: 1.1: generate_drafts(material_id)
    DC->>D: 1.2: GenerationJob хадгалах (status = running)
    DC-->>UI: 1.3: 202 Accepted
    DC-)DG: 1.4: run_job() (background)
    DG->>D: 1.5: Материалын хэсгүүд, өмнө үүсгэсэн ноорог унших
    loop Хураангуй, нэр томьёо, сорилын асуулт
        DG->>G: 1.6: JSON хэлбэрээр ноорог хүсэх (байгааг давтахгүй)
        G-->>DG: 1.7: Ноорог (JSON)
        DG->>DG: 1.8: JSON шалгах, хуудасны дугаар холбох
    end
    DG->>DG: 1.9: Давхардсан нэр томьёо, асуултыг алгасах
    DG->>D: 1.10: Зөвхөн шинийг хадгалах (status = draft)
    DG->>D: 1.11: GenerationJob = done, токен, нэмсэн / алгассан тоо
    T->>UI: 2: Хянах дараалал нээх
    UI->>DC: 2.1: list_drafts(status = draft)
    DC-->>UI: 2.2: Ноорог жагсаалт (эх хуудасны хамт)
    loop Ноорог бүр
        alt Зөв бол
            T->>UI: 2.3: Батлах (шаардлагатай бол засаад)
            UI->>DC: 2.4: approve(id, edits)
            DC->>D: 2.5: status = approved, reviewed_by
        else Буруу бол
            T->>UI: 2.6: Татгалзах
            UI->>DC: 2.7: reject(id)
            DC->>D: 2.8: status = rejected
        end
    end
    Note over UI,D: Зөвхөн батлагдсан агуулга оюутанд харагдана
```

> Материал бүрт Gemini-г зөвхөн нэг удаа дуудаж хураангуй, нэр томьёо, сорилын асуултын ноорог үүсгэнэ.
> Ноорог бүр эх хуудасны дугаартай тул багш хялбар шалгана. Багш баталсан агуулгыг дараа нь хариулт
> чиглүүлэгч (precomputed алхам), сорил, флэшкарт LLM дуудалгүйгээр олон удаа ашиглана — ингэснээр нэг удаагийн
> зардлаар олон оюутанд үйлчилнэ. Багш дахин үүсгэхэд систем зөвхөн шинэ зүйл нэмнэ: хураангуй байгаа бол
> дахин бичихгүй, ижил эсвэл бараг ижил нэр томьёо, асуултыг алгасна.

---

## Зураг 3.7: Сорил өгөх дарааллын диаграмм

<!-- file: 3.7-quiz-sequence -->
```mermaid
sequenceDiagram
    actor S as Оюутан
    participant UI as QuizPage
    participant LC as LearningController
    participant LS as LearningService
    participant D as Database

    S->>UI: 1: Сэдэв сонгоод «Сорил эхлүүлэх»
    UI->>LC: 1.1: start_quiz(topic_id)
    LC->>LS: 1.2: build_quiz(topic, 10)
    LS->>D: 1.3: Батлагдсан QuizQuestion санамсаргүй сонгох
    alt Батлагдсан асуулт байхгүй бол
        LC-->>UI: 1.4: «Энэ сэдэвт сорил бэлэн болоогүй»
    else Асуулт байгаа бол
        LS->>D: 1.5: QuizAttempt үүсгэх
        LC-->>UI: 1.6: Асуултууд (зөв хариугүйгээр)
        loop Асуулт бүр
            S->>UI: 1.7: Хариулт сонгох
        end
        S->>UI: 2: «Дуусгах»
        UI->>LC: 2.1: submit_quiz(attempt_id, хариултууд)
        LC->>LS: 2.2: grade(attempt)
        LS->>D: 2.3: QuizAnswer хадгалах, оноо тооцох
        LS->>D: 2.4: Сэдвийн ахицыг шинэчлэх
        LC-->>UI: 2.5: Оноо, зөв хариу, тайлбар, эх хуудас
        UI-->>S: 2.6: Үр дүн ба «PDF-ийн хуудсыг нээх» холбоос
    end
```

> Сорилын асуултууд нь багшийн баталсан асуултуудаас санамсаргүй сонгогдох тул LLM дуудахгүй. Зөв хариуг
> зөвхөн сервер мэддэг бөгөөд оюутан дуусгасны дараа оноо, тайлбар, эх сурвалжийн хуудсыг харуулна.

---

## Зураг 3.8: Хариулт чиглүүлэгчийн үйл ажиллагааны диаграмм

<!-- file: 3.8-router-activity -->
```mermaid
flowchart TD
    start((" ")) --> q(Оюутны асуулт)
    q --> r1{Алхам 1а: Мэндчилгээ,<br/>талархал уу?}
    r1 -- Тийм --> a1(Бэлэн хариулт<br/>route = rule)
    r1 -- Үгүй --> r1b{Алхам 1б: Хураангуй, нэр<br/>томьёо, сорил хүссэн үү?}
    r1b -- Тийм --> a1b(Багшийн баталсан агуулга<br/>route = precomputed)
    r1b -- Үгүй --> emb(Асуултын векторыг тооцох)
    emb --> fu{Өмнөх асуултын<br/>үргэлжлэл үү?}
    fu -- Тийм --> hy
    fu -- Үгүй --> r2{Алхам 2: FAQ-тай<br/>төстэй ≥ 0.75?}
    r2 -- Тийм --> a2(Багшийн хариулт<br/>route = faq)
    r2 -- Үгүй --> r3{Алхам 3: Кэштэй<br/>төстэй ≥ 0.92?}
    r3 -- Тийм --> a3(Хадгалсан хариулт<br/>route = cache)
    r3 -- Үгүй --> hy(Hybrid хайлт:<br/>утга + түлхүүр үг)
    hy --> r4{Алхам 4: Утга ≥ 0.50, эсвэл<br/>≥ 0.40 + түлхүүр үг?}
    r4 -- Үгүй --> a4(«Материалд олдсонгүй»<br/>route = not_found)
    r4 -- Тийм --> lim{Өдрийн AI хязгаар<br/>дууссан уу?}
    lim -- Тийм --> a6(«Өнөөдрийн хязгаар дууссан»<br/>route = error)
    lim -- Үгүй --> a5(Алхам 5: Gemini + 5 хэсэг<br/>route = llm)
    a5 --> c(Ишлэл үүсгэж, кэшэд хадгалах)
    a1 --> e(((" ")))
    a1b --> e
    a2 --> e
    a3 --> e
    a4 --> e
    a6 --> e
    c --> e

    classDef act fill:#BFE3F7,stroke:#1F5F8B,color:#000
    classDef ok fill:#CDEFD6,stroke:#2E8B57,color:#000
    classDef warn fill:#FCE9C4,stroke:#C98A1B,color:#000
    classDef llm fill:#E2D4F7,stroke:#7B4FD0,color:#000
    classDef node0 fill:#000,stroke:#000,color:#000
    class q,emb,hy,c,r1,r1b,fu,r2,r3,r4,lim act
    class a1,a1b,a2,a3 ok
    class a4,a6 warn
    class a5 llm
    class start,e node0
```

> Хариулт чиглүүлэгч нь асуулт бүрт хамгийн хямд алхмаас эхэлж, хариулт олдмогц зогсдог. Ногоон алхмууд
> LLM дуудахгүй (миллисекундээр хариулна), нил ягаан алхам л Gemini-г дуудна. Хэмжсэн хугацаа: rule ~2 мс,
> cache ~17 мс, faq ~48 мс, not_found ~59 мс, llm 4–25 с.

---

## Зураг 3.9: Өгөгдлийн сангийн ерөнхий схем

<!-- file: 3.9-database-schema -->
```mermaid
erDiagram
    users ||--o{ flashcard_reviews : "student_id"
    materials ||--o{ glossary_terms : "material_id"
    courses ||--o{ enrollments : "course_id"
    courses ||--o{ materials : "course_id"
    courses ||--o{ topics : "course_id"
    courses ||--o{ course_events : "course_id"
    courses ||--o{ lab_assignments : "course_id"
    lab_assignments ||--o{ lab_submissions : "assignment_id"
    users ||--o{ lab_submissions : "student_id"
    courses ||--o{ answer_cache : "course_id"
    users ||--o{ enrollments : "student_id"
    quiz_attempts ||--o{ quiz_answers : "attempt_id"
    materials ||--o{ generation_jobs : "material_id"
    users ||--o{ courses : "teacher_id"
    topics |o--o{ materials : "topic_id"
    materials ||--o| summaries : "material_id"
    users ||--o{ conversations : "user_id"
    users ||--o{ quiz_attempts : "student_id"
    quiz_questions ||--o{ quiz_answers : "question_id"
    courses ||--o{ conversations : "course_id"
    materials ||--o{ quiz_questions : "material_id"
    materials ||--o{ chunks : "material_id"
    conversations ||--o{ messages : "conversation_id"
    glossary_terms ||--o{ flashcard_reviews : "term_id"
    courses ||--o{ faq_items : "course_id"
    organizations |o--o{ users : "organization_id"

    users {
        int id PK
        varchar email UK
        varchar full_name
        varchar password_hash
        user_role role
        boolean is_active
        int organization_id FK
    }
    organizations {
        int id PK
        varchar name UK
        organization_kind kind
        boolean is_active
    }
    courses {
        int id PK
        varchar title
        varchar code
        varchar join_code UK
        int teacher_id FK
        date starts_on
    }
    enrollments {
        int id PK
        int course_id FK
        int student_id FK
    }
    topics {
        int id PK
        int course_id FK
        varchar title
        int position
    }
    materials {
        int id PK
        int course_id FK
        int topic_id FK
        varchar filename
        varchar content_hash
        material_status status
        int page_count
        timestamptz published_at
        material_kind kind
        int week
    }
    lab_assignments {
        int id PK
        int course_id FK
        int material_id FK
        work_kind kind
        varchar title
        int week
        int max_score
        timestamptz opens_at
        timestamptz due_at
        bool allow_late
    }
    lab_submissions {
        int id PK
        int assignment_id FK
        int student_id FK
        varchar stored_name
        bool is_late
        submission_status status
        jsonb ai_review
        float score
        text feedback
    }
    course_events {
        int id PK
        int course_id FK
        varchar title
        event_kind kind
        timestamptz starts_at
        timestamptz ends_at
    }
    chunks {
        int id PK
        int material_id FK
        int course_id FK
        int page
        text text
        vector_384 embedding
    }
    generation_jobs {
        int id PK
        int material_id FK
        int created_by_id FK
        job_status status
        varchar llm_model
        int prompt_tokens
        int output_tokens
    }
    summaries {
        int id PK
        int material_id FK
        int course_id FK
        text content
        review_status status
        int reviewed_by_id FK
    }
    glossary_terms {
        int id PK
        int material_id FK
        int course_id FK
        varchar term
        text definition
        int page
        vector_384 embedding
        review_status status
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
        review_status status
    }
    quiz_attempts {
        int id PK
        int student_id FK
        int course_id FK
        int topic_id FK
        int score
        int total
        timestamptz finished_at
    }
    quiz_answers {
        int id PK
        int attempt_id FK
        int question_id FK
        int chosen_index
        boolean is_correct
    }
    flashcard_reviews {
        int id PK
        int student_id FK
        int term_id FK
        int box
        timestamptz next_review_at
    }
    faq_items {
        int id PK
        int course_id FK
        varchar category
        text question
        text answer
        vector_384 embedding
    }
    conversations {
        int id PK
        int course_id FK
        int user_id FK
        varchar title
    }
    messages {
        int id PK
        int conversation_id FK
        text content
        answer_route route
        json citations
        int latency_ms
        int prompt_tokens
        int output_tokens
    }
    answer_cache {
        int id PK
        int course_id FK
        varchar materials_version
        text question
        vector_384 embedding
        text answer
        int hit_count
    }
```

> Өгөгдлийн сан 22 хүснэгтээс бүрдэнэ. Зураг дээр 21 хүснэгтийн гол багануудыг харуулав; бусадтай холбоогүй
> системийн тохиргооны `system_settings` хүснэгтийг орхисон. `chunks`, `faq_items`, `glossary_terms`, `answer_cache`
> хүснэгтүүд 384 хэмжээст утгын векторыг pgvector өргөтгөлөөр хадгалж, HNSW индексээр хурдан хайна. AI-аар
> үүсгэсэн агуулга `review_status` (draft / approved / rejected) төлөвтэй. `messages.route` болон
> `generation_jobs`-ийн токены тоо нь LLM-ийн зардал, хэмнэлтийг үнэлэх гол өгөгдөл болно.
> `materials.published_at` нь материал оюутанд хэзээ нээгдэхийг заана (NULL — нууц, ирээдүйн огноо — товлосон);
> `course_events` хүснэгт хуанлийн хичээл, лаборатори, шалгалт, эцсийн хугацааг хадгална. `organizations` нь
> админы удирддаг сургууль, их сургууль, компанийн жагсаалт бөгөөд хэрэглэгч бүртгүүлэхдээ нэгийг нь сонгоно.
> `materials.kind` нь ном (үргэлж нээлттэй), лекц, лаборатори, бие даалтыг ялгана; лекц, лаборатори, бие даалт
> 1–16 дугаар 7 хоногт (`week`) харьяалагдаж, `courses.starts_on`-оос тооцсон 7 хоногийн эхэнд нээгдэж болно.
> Лаборатори эсвэл бие даалтын файл оруулахад `lab_assignments`-д мөр автоматаар үүснэ (`kind` = lab /
> assignment, файлтайгаа хамт нээгдэнэ; эцсийн хугацаа, оноог багш хүсвэл дараа нь тавина). `lab_submissions` нь
> оюутны илгээсэн ажил, AI-ийн дүгнэлт (`ai_review`, зөвхөн багшид харагдана), багшийн оноо, саналыг хадгална.

---

## Зураг 3.10: Байршуулалтын диаграмм

<!-- file: 3.10-deployment -->
```mermaid
flowchart LR
    U["Хэрэглэгчийн<br/>вэб хөтөч"]
    subgraph CLOUD["Үүлэн орчин (cloud)"]
        direction LR
        V["Frontend хостинг<br/>(Vercel)<br/>Next.js 16"]
        F["Backend сервер (Docker)<br/>FastAPI + Uvicorn<br/>Embeddings MiniLM (локал)"]
        subgraph DATA["Өгөгдөл"]
            direction TB
            P[("Neon PostgreSQL<br/>pgvector · pg_trgm")]
            S[/"Neon Object Storage<br/>(S3, хувийн bucket)"/]
        end
    end
    G(["Google Gemini API"])
    subgraph DEV["Хөгжүүлэлт"]
        direction TB
        GH["GitHub repository"] --> CI["GitHub Actions CI<br/>ruff · pytest · lint · build"]
    end

    U -- "HTTPS" --> V
    V -- "/api/* (HTTPS)" --> F
    F -- "SQL (TLS)" --> P
    F -- "файл" --> S
    F -- "HTTPS + API key" --> G
    CI -. "deploy" .-> V
    CI -. "deploy" .-> F

    classDef fe fill:#E3F0FB,stroke:#4A90D9,color:#000
    classDef be fill:#FFF4CC,stroke:#D9B23C,color:#000
    classDef data fill:#DFF3E3,stroke:#3E9B57,color:#000
    classDef ext fill:#E6F4F1,stroke:#2E8B7A,color:#000
    classDef dev fill:#F4F4F4,stroke:#888,color:#000
    class U,V fe
    class F be
    class P,S data
    class G ext
    class GH,CI dev
```

> Систем үүлэн орчинд гурван хэсэгт байршина: Next.js фронтенд (Vercel), Docker контейнер дотор ажиллах
> FastAPI сервер (embeddings загвар ч мөн энд ажиллана), pgvector өргөтгөлтэй PostgreSQL. Хөгжүүлэлтийн үед
> GitHub руу код илгээхэд GitHub Actions автоматаар тест, шалгалт ажиллуулаад байршуулна. Өгөгдлийн сан болон
> багшийн байршуулсан файлууд Neon үйлчилгээнд (PostgreSQL ба S3-тэй нийцтэй Object Storage) хадгалагдана, тиймээс
> аль ч компьютер, серверээс ижил файлд хандана. Backend серверийн хостингийг M8 шатанд эцэслэн сонгоно.

---

## Зураг 3.11: Лабораторийн ажил илгээж AI-аар шалгуулах дарааллын диаграмм

<!-- file: 3.11-lab-review-sequence -->
```mermaid
sequenceDiagram
    actor S as Оюутан
    actor T as Багш
    participant LC as LabController
    participant ST as Storage
    participant LR as LabReviewer
    participant D as Database
    participant G as Gemini API

    T->>LC: 1: Лаборатори / бие даалтын файл оруулж нийтлэх
    LC->>D: 1.1: LabAssignment автоматаар үүсгэх (хугацаа заавал биш)
    S->>LC: 2: Ажлаа илгээх (PDF / DOCX, тайлбар)
    LC->>LC: 2.1: Файлын хэмжээ, төрөл, хоцорсон эсэхийг шалгах
    LC->>ST: 2.2: Файл хадгалах
    LC->>D: 2.3: LabSubmission (status = submitted)
    LC-->>S: 2.4: 202 «Илгээсэн, багш шалгаж байна»
    LC-)LR: 2.5: review_submission() (background)
    LR->>D: 2.6: Өдрийн LLM хязгаар шалгах
    LR->>ST: 2.7: Ажил, даалгаврын файлын текст унших
    LR->>G: 2.8: Даалгавар + оюутны ажил (өгөгдөл гэж) + JSON схем
    G-->>LR: 2.9: Оноо, дүгнэлт, сайн тал, алдаа, зөвлөмж
    LR->>D: 2.10: ai_review хадгалах (status = ai_reviewed)
    T->>LC: 3: Илгээсэн ажлууд, AI дүгнэлт харах
    LC-->>T: 3.1: Жагсаалт + AI дүгнэлт (зөвхөн багшид)
    T->>LC: 4: Оноо, санал засаж «Оюутанд буцаах»
    LC->>D: 4.1: score, feedback (status = returned)
    S->>LC: 5: Лабораторийн хуудас нээх
    LC-->>S: 5.1: Багшийн оноо, санал (AI дүгнэлтгүй)
```

> AI зөвхөн урьдчилсан дүгнэлт бэлддэг; оюутанд харагдах оноог үргэлж багш шийднэ. AI шалгалт амжилтгүй болбол
> (хязгаар дууссан, скан файл, алдаа) багш гараар дүгнэнэ.

---

## Зураг 3.12–3.23: Интерфейсийн зургууд

Screenshots of the running system (1440×900 window at 2× pixel density → 2880 px wide, sharp in print), taken
with a temporary test course built from the real F.CSM101 files; the test accounts and course were deleted
afterwards. These show the **built** pages; take screenshots of the M4–M6 pages (draft review, quiz,
flashcards, analytics, admin) when they exist.

| Зураг | Файл | Тайлбар |
|---|---|---|
| 3.12: Системийн нүүр хуудас | `ui/01-home.png` | Нэвтрээгүй хэрэглэгчид системийн боломж, ажиллах зарчмыг танилцуулна. |
| 3.13: Нэвтрэх хуудасны интерфейс | `ui/02-login.png` | Бүртгэлтэй хэрэглэгч и-мэйл, нууц үгээр нэвтэрнэ. |
| 3.14: Бүртгүүлэх хуудасны интерфейс | `ui/03-register.png` | Оюутан эсвэл багш эрхээ, байгууллагаа сонгож, нэр, и-мэйл, нууц үгээ оруулж бүртгүүлнэ. |
| 3.15: Оюутны хяналтын самбар | `ui/04-student-dashboard.png` | Оюутны элссэн хичээлүүд, кодоор шинэ хичээлд нэгдэх хэсэг. |
| 3.16: Хичээлийн хуудас (оюутан) | `ui/05-student-course.png` | Хичээлийн FAQ (ангиллаар), материалууд болон AI туслах руу орох товч. |
| 3.17: AI туслахын чат хуудас | `ui/06-student-chat.png` | Нэг ярианд 4 өөр алхам харагдана: шууд хариулт (rule), багшийн хариулт (faq), материалаас AI хариулт ишлэлтэй (llm), «Материалд олдсонгүй» (not_found). |
| 3.18: Ишлэлийн хуудсыг нээсэн байдал | `ui/07-pdf-citation.png` | Ишлэл дээр дарахад PDF файл яг тухайн (3-р) хуудсан дээр нээгдэнэ. |
| 3.19: Багшийн хяналтын самбар | `ui/08-teacher-dashboard.png` | Багшийн хичээлүүд, шинэ хичээл үүсгэх хэсэг. |
| 3.20: Хичээл удирдах хуудас (багш) | `ui/09-teacher-course.png` | Материал чирж оруулах, боловсруулалтын төлөв («Бэлэн»), нэгдэх код, оюутнуудын жагсаалт. |
| 3.21: FAQ удирдах хуудас | `ui/10-teacher-faq.png` | Word файлаас FAQ импортлох, гараар нэмэх, засах, устгах. |
| 3.22: Туршилтын хайлтын хуудас | `ui/11-teacher-search.png` | Багш асуулт бичиж систем FAQ болон материалаас юу олохыг төстэй байдлын оноотой харна. |
| 3.23: Материалын уншсан текст | `ui/12-teacher-material-text.png` | PDF-ийн хажууд AI-ийн уншсан текстийг хуудсаар харуулж, буруу уншсан эсэхийг шалгах боломж олгоно. |
