"""Design class diagram (thesis Chapter 3, Visual Paradigm look): boundary (web pages) → control (API routers and
services) → entity (models) → enumeration. Names and signatures follow backend/app (api/, ai/, learning/, models/).

Run:  python3 design_class.py && ./export.sh 3.2-design-class
"""

from svgkit import Svg, text_width

s = Svg()
FILL, STROKE, INK = "#7CCFF2", "#1A1A1A", "#1A1A1A"
FS, ST, NM = 14, 12, 15.5          # member, stereotype and name font sizes
LH, PAD = 18, 6                      # member line height, compartment padding
HEAD = 42                            # header (stereotype + name)

C = {}   # name: (stereotype, col, row, attrs, ops)


def cls(name, st, col, row, attrs=(), ops=()):
    C[name] = (st, col, row, list(attrs), list(ops))


B, K, E, N = "boundary", "control", "entity", "enumeration"
# ---- boundary: pages of the web interface -----------------------------------------------------
cls("AuthPage", B, 0, 0, ["-email : string", "-password : string"],
    ["+submitLogin(email, password) : void", "+submitRegister(data) : void", "+showError(code) : void"])
cls("ChatPage", B, 1, 0, ["-conversationId : int", "-messages : Message[]"],
    ["+send(question) : void", "+readStream(response) : void", "+openCitation(n) : void"])
cls("MaterialsManager", B, 3, 0, ["-files : Material[]"],
    ["+uploadFile(file, kind, week) : void", "+publishByWeek() : void", "+pollStatus() : void"])
cls("DraftReviewPage", B, 4, 0, ["-drafts : DraftsOut"],
    ["+generate(materialId) : void", "+approve(id) : void", "+reject(id) : void", "+approveAll() : void"])
cls("LearningPage", B, 5, 0, ["-answers : Map<int, int>"],
    ["+startQuiz(topicId) : void", "+submitQuiz() : void", "+reviewCard(termId, known) : void"])
cls("LabPage", B, 6, 0, ["-files : File[]"],
    ["+submitWork(files) : void", "+openSubmission(id) : void", "+grade(score, feedback) : void"])
# ---- control: API routers ------------------------------------------------------------------------
cls("AuthController", K, 0, 1, [],
    ["+register(data) : UserOut", "+login(email, password) : UserOut", "+logout() : void", "+me() : UserOut",
     "-hash_password(password) : string", "-create_access_token(user_id, role) : string"])
cls("ChatController", K, 1, 1, [],
    ["+chat(course_id, data) : SSE", "+list_conversations(course_id) : Conversation[]",
     "+delete_conversation(id) : void", "-run_llm(plan, message) : Iterator[string]"])
cls("LLMClient", K, 2, 1, ["-model : string", "-fallback_model : string"],
    ["+stream_chat(system, turns) : LLMStream", "+generate_json(prompt, schema) : LLMResult"])
cls("MaterialController", K, 3, 1, [],
    ["+upload_material(file, kind, week) : Material", "+list_materials(course_id) : Material[]",
     "+publish_by_week(data) : Material[]", "+reprocess_material(id) : Material", "+delete_material(id) : void"])
cls("DraftController", K, 4, 1, [],
    ["+generate_drafts(material_id) : JobOut", "+list_drafts(material_id) : DraftsOut",
     "+update_quiz(id, data) : QuizOut", "+approve_all(material_id) : void"])
cls("LearningController", K, 5, 1, [],
    ["+start_quiz(data) : QuizStartOut", "+submit_quiz(attempt_id, answers) : QuizResult",
     "+get_flashcards() : FlashcardsOut", "+review_flashcard(term_id, known) : void"])
cls("LabController", K, 6, 1, [],
    ["+submit_lab(lab_id, files) : MySubmission", "+list_submissions(lab_id) : TeacherSubmission[]",
     "+rerun_review(submission_id) : void", "+grade_submission(id, score, feedback) : void"])
# ---- control: services -----------------------------------------------------------------------------
cls("AnswerRouter", K, 1, 2, [],
    ["+route_question(question, history) : RoutedAnswer", "+passes_gate(found) : bool",
     "+materials_version(course_id) : string"])
cls("Retrieval", K, 2, 2, [],
    ["+embed_query(text) : float[]", "+search_faq(course_id, vector) : FaqHit[]",
     "+search_hybrid(question, vector) : HybridResult"])
cls("IngestPipeline", K, 3, 2, [], ["+process_material(material_id) : void", "+read_pages(material) : Page[]"])
cls("DraftGenerator", K, 4, 2, [],
    ["+run_job(job_id) : void", "+parse_drafts(raw, page_count) : Drafts", "+save_drafts(material, drafts) : dict"])
cls("LearningService", K, 5, 2, [],
    ["+build_quiz(topic_id, size) : QuizQuestion[]", "+grade(attempt, answers) : GradedItem[]",
     "+next_box(box, known) : int", "+due_cards(student_id, topic_id) : GlossaryTerm[]"])
cls("LabReviewer", K, 6, 2, [], ["+review_submission(submission_id) : void", "+parse_review(text, max_score) : AiReview"])
# ---- entity ----------------------------------------------------------------------------------------
cls("User", E, 0, 3, ["-id : int", "-email : string", "-full_name : string", "-password_hash : string", "-role : UserRole",
                      "-is_active : bool"])
cls("Course", E, 1, 3, ["-id : int", "-title : string", "-join_code : string", "-starts_on : date", "-teacher_id : int"])
cls("Material", E, 3, 3, ["-id : int", "-filename : string", "-kind : MaterialKind", "-week : int",
                          "-status : MaterialStatus", "-page_count : int", "-published_at : datetime"],
    ["+visible() : Filter", "+visible_now() : bool"])
cls("GlossaryTerm", E, 4, 3, ["-id : int", "-term : string", "-definition : string", "-page : int",
                              "-review_status : ReviewStatus"])
cls("LabAssignment", E, 6, 3, ["-id : int", "-kind : WorkKind", "-title : string", "-max_score : int",
                               "-due_at : datetime", "-allow_late : bool"],
    ["+open_at() : datetime", "+is_open(now) : bool"])
cls("Conversation", E, 0, 4, ["-id : int", "-title : string", "-created_at : datetime"])
cls("Message", E, 1, 4, ["-id : int", "-role : MessageRole", "-content : string", "-route : Route",
                         "-citations : json", "-latency_ms : int"])
cls("FaqItem", E, 2, 4, ["-id : int", "-question : string", "-answer : string", "-embedding : vector(384)"])
cls("Chunk", E, 3, 4, ["-id : int", "-page : int", "-text : string", "-embedding : vector(384)"])
cls("QuizQuestion", E, 4, 4, ["-id : int", "-question : string", "-options : json", "-correct_index : int",
                              "-review_status : ReviewStatus"])
cls("QuizAttempt", E, 5, 4, ["-id : int", "-question_ids : json", "-score : int", "-total : int"])
cls("LabSubmission", E, 6, 4, ["-id : int", "-status : SubmissionStatus", "-is_late : bool", "-ai_review : json",
                               "-score : float", "-feedback : string"])
# ---- enumeration -----------------------------------------------------------------------------------
cls("UserRole", N, 0, 5, ["student", "teacher", "admin"])
cls("Route", N, 1, 5, ["rule", "precomputed", "faq", "cache", "not_found", "llm", "error"])
cls("MessageRole", N, 1, 5, ["user", "assistant"])
cls("MaterialKind", N, 3, 5, ["book", "lecture", "lab", "assignment"])
cls("WorkKind", N, 5, 5, ["lab", "assignment"])
DX = {"MessageRole": -88, "Route": 88}         # two enumerations share the Message column
cls("MaterialStatus", N, 2, 5, ["processing", "ready", "no_text", "failed"])
cls("ReviewStatus", N, 4, 5, ["draft", "approved", "rejected"])
cls("SubmissionStatus", N, 6, 5, ["submitted", "ai_reviewed", "ai_failed", "returned"])


# ---- layout: column widths and row heights from the content ------------------------------------------
def size(name):
    st, _, _, at, op = C[name]
    w = max([text_width(t, FS) for t in at + op] + [text_width(name, NM, bold=True)]) + 2 * PAD + 6
    h = HEAD + (len(at) * LH + 2 * PAD if at else 10) + (0 if st == N else (len(op) * LH + 2 * PAD if op else 10))
    return max(w, 140), h


SZ = {n: size(n) for n in C}
NCOL, NROW = 7, 6
GX = 42                                        # gap between columns
GY = [56, 76, 92, 104, 112]                      # gaps between rows (room for the routed lines)
CWID = [max(SZ[n][0] for n in C if C[n][1] == c) for c in range(NCOL)]
RHT = [max(SZ[n][1] for n in C if C[n][2] == r) for r in range(NROW)]
X0, Y0 = 46, 20
CX, RY = [], []
x = X0
for c in range(NCOL):
    CX.append(x + CWID[c] / 2)
    x += CWID[c] + GX
W = x - GX + 100
y = Y0
for r in range(NROW):
    RY.append(y)
    y += RHT[r] + (GY[r] if r < NROW - 1 else 0)
H = y + 20

BOX = {}
for n, (st, c, r, at, op) in C.items():
    w, h = SZ[n]
    BOX[n] = (CX[c] + DX.get(n, 0) - w / 2, RY[r], w, h)


def gap(c):                                    # x in the middle of the gap right of column c
    return CX[c] + CWID[c] / 2 + GX / 2


def L(n, dy):                                  # point on the left edge, dy below the top
    x, y, w, h = BOX[n]
    return (x, y + dy)


def R(n, dy):
    x, y, w, h = BOX[n]
    return (x + w, y + dy)


def T(n, dx=0):
    x, y, w, h = BOX[n]
    return (x + w / 2 + dx, y)


def Bm(n, dx=0):
    x, y, w, h = BOX[n]
    return (x + w / 2 + dx, y + h)


# ---- drawing ------------------------------------------------------------------------------------------
LINES = []      # drawn after the boxes are known, before them in z-order


def dep(*pts):
    """UML dependency «use»: dashed line, open head (boundary → control → entity, entity → enumeration)."""
    LINES.append(("dep", pts, None))


def assoc(*pts, m1="", m2="", label="", comp=False, lpos=None, left=False, below=False):
    """association; comp = composition (filled diamond at pts[0]); below = multiplicities under the line."""
    LINES.append(("assoc", pts, (m1, m2, label, comp, lpos, left, below)))


def draw_box(n):
    st, c, r, at, op = C[n]
    x, y, w, h = BOX[n]
    s.rect(x, y, w, h, FILL, STROKE, r=0, sw=1.3)
    s.text(x + w / 2, y + 13, f"«{st}»", ST, color=INK)
    s.text(x + w / 2, y + 30, n, NM, "bold", color=INK)
    yy = y + HEAD
    s.line((x, yy), (x + w, yy), color=STROKE, sw=1.1)
    sec = [at] if st == N else [at, op]
    for k, items in enumerate(sec):
        hh = len(items) * LH + 2 * PAD if items else 10
        for i, t in enumerate(items):
            s.text(x + PAD, yy + PAD + LH / 2 + i * LH, t, FS, anchor="start", color=INK)
        yy += hh
        if k < len(sec) - 1:
            s.line((x, yy), (x + w, yy), color=STROKE, sw=1.1)


def seg_dir(a, b):
    return ("r" if b[0] > a[0] else "l") if abs(b[0] - a[0]) > abs(b[1] - a[1]) else ("d" if b[1] > a[1] else "u")


def diamond(p, d):
    x, y = p
    ux, uy = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}[d]
    pts = [(x, y), (x + ux * 11 - uy * 6, y + uy * 11 + ux * 6), (x + ux * 22, y + uy * 22),
           (x + ux * 11 + uy * 6, y + uy * 11 - ux * 6)]
    s.add('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + f'" fill="{INK}"/>')


def mult(p, d, t, side=1, off=16, below=False):
    """multiplicity text next to end point p of a segment that leaves the box in direction d."""
    ux, uy = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}[d]
    x, y = p[0] + ux * off, p[1] + uy * off
    if ux:
        s.text(x, y + (10 if below else -9), t, FS, anchor="middle", color=INK)
    else:
        s.text(x + 8 * side, y, t, FS, anchor="start" if side > 0 else "end", color=INK)


def render_lines():
    for kind, pts, extra in LINES:
        if kind == "dep":
            s.line(*pts, color=INK, sw=1.2, dash=True)
            s.head(*pts[-1], seg_dir(pts[-2], pts[-1]), INK, filled=False, size=10)
        else:
            m1, m2, label, comp, lpos, m2side, below = extra
            s.line(*pts, color=INK, sw=1.2)
            d0 = seg_dir(pts[0], pts[1])
            d1 = seg_dir(pts[-1], pts[-2])
            if comp:
                diamond(pts[0], d0)
            if m1:
                mult(pts[0], d0, m1, off=34 if comp else 16, below=below)
            if m2:
                mult(pts[-1], d1, m2, side=-1 if m2side else 1, below=below)
            if label:
                (a, b) = lpos or ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2 - 9)
                lw = len(label) * 7.6 + 4
                s.add(f'<rect x="{a - lw / 2:.1f}" y="{b - 7:.1f}" width="{lw:.1f}" height="14" fill="#fff"/>')
                s.text(a, b, label, FS, style="italic", color=INK)


# boundary → controller
for b, k in [("AuthPage", "AuthController"), ("ChatPage", "ChatController"), ("MaterialsManager", "MaterialController"),
             ("DraftReviewPage", "DraftController"), ("LearningPage", "LearningController"), ("LabPage", "LabController")]:
    dep(Bm(b), T(k))
# controller → service / entity
dep(Bm("AuthController"), T("User"))
dep(Bm("ChatController"), T("AnswerRouter"))
yc = RY[1] + 46
dep(R("ChatController", 46), L("LLMClient", 46))
xa = gap(0)
p = L("ChatController", 70)
dep(p, (xa, p[1]), (xa, RY[4] + 30), R("Conversation", 30))
dep(R("AnswerRouter", 46), L("Retrieval", 46))
dep(Bm("Retrieval"), T("FaqItem"))
xb = gap(2)
p = R("Retrieval", 70)
dep(p, (xb, p[1]), (xb, RY[4] + 30), L("Chunk", 30))
dep(Bm("MaterialController"), T("IngestPipeline"))
dep(Bm("IngestPipeline"), T("Material"))
xi = gap(3) - 16                               # the pipeline also creates the chunks
p = R("IngestPipeline", 62)
dep(p, (xi, p[1]), (xi, RY[4] + 30), R("Chunk", 30))
dep(Bm("DraftController"), T("DraftGenerator"))
dep(Bm("DraftGenerator"), T("GlossaryTerm"))
xc = gap(4)
p = R("DraftGenerator", 62)
dep(p, (xc, p[1]), (xc, RY[4] + 30), R("QuizQuestion", 30))
dep(Bm("LearningController"), T("LearningService"))
dep(Bm("LearningService"), T("QuizAttempt"))
p = Bm("LearningService", -60)
dep(p, (p[0], RY[3] + 46), R("GlossaryTerm", 46))
p = Bm("LearningService", -36)                 # a quiz is built from approved questions
dep(p, (p[0], RY[4] - 36), (CX[4] + 70, RY[4] - 36), T("QuizQuestion", 70))
dep(Bm("LabController"), T("LabReviewer"))
xr1, xr2 = CX[6] + CWID[6] / 2 + 26, CX[6] + CWID[6] / 2 + 48
p = R("LabController", 70)
dep(p, (xr1, p[1]), (xr1, RY[3] + 30), R("LabAssignment", 30))
p = R("LabReviewer", 46)
dep(p, (xr2, p[1]), (xr2, RY[4] + 30), R("LabSubmission", 30))
xr3 = xr2 + 22                                 # the controller itself saves and grades the submission
p = R("LabController", 54)
dep(p, (xr3, p[1]), (xr3, RY[4] + 52), R("LabSubmission", 52))
# DraftGenerator and LabReviewer call the LLM: bus in the gap between controllers and services
ych = RY[1] + RHT[1] + GY[1] / 2
p = T("DraftGenerator", -70)
dep(p, (p[0], ych - 8), (CX[2] + 30, ych - 8), Bm("LLMClient", 30))
p = T("LabReviewer", -70)
dep(p, (p[0], ych + 8), (CX[2] + 60, ych + 8), Bm("LLMClient", 60))

# entity associations
xl = BOX["Course"][0] - 40                    # labels stand right of the dependency lines in the gap
assoc(R("User", 34), L("Course", 34), m1="1", m2="0..*", label="заадаг", below=True, lpos=(xl, RY[3] + 24))
assoc(R("User", 84), L("Course", 84), m1="0..*", m2="0..*", label="суралцдаг", below=True, lpos=(xl, RY[3] + 74))
assoc(R("Course", 34), L("Material", 34), m1="1", m2="0..*", label="агуулна", comp=True,
      lpos=(CX[2] - 70, RY[3] + 24))
ych2 = RY[3] + RHT[3] + GY[3] / 2
p = Bm("Course", 70)
assoc(p, (p[0], ych2), (CX[2] - 50, ych2), T("FaqItem", -50), m1="1", m2="0..*", left=True, comp=True)
p = T("Course", 70)
assoc(p, (p[0], RY[3] - 44), (CX[6] - 70, RY[3] - 44), T("LabAssignment", -70), m1="1", m2="0..*", comp=True)
assoc(Bm("Material"), T("Chunk"), m1="1", m2="1..*", comp=True)
assoc(R("Material", 34), L("GlossaryTerm", 34), m1="1", m2="0..*")
xd = gap(3)
p = R("Material", 118)
assoc(p, (xd, p[1]), (xd, RY[4] + 60), L("QuizQuestion", 60), m1="1", m2="0..*")
assoc(Bm("User"), T("Conversation"), m1="1", m2="0..*", label="эхлүүлдэг", lpos=(CX[0] + 46, (BOX["User"][1] + BOX["User"][3] + RY[4]) / 2 - 8))
assoc(R("Conversation", 60), L("Message", 60), m1="1", m2="1..*", comp=True)
assoc(R("Message", 60), L("FaqItem", 60), m1="0..*", m2="0..1")
assoc(L("QuizAttempt", 60), R("QuizQuestion", 60), m1="0..*", m2="1..*")
assoc(Bm("LabAssignment"), T("LabSubmission"), m1="1", m2="0..*", comp=True)

# entity → enumeration
p = L("User", 70)
dep(p, (24, p[1]), (24, RY[5] + 30), L("UserRole", 30))
dep(Bm("Message", 60), T("Route", 60 - DX["Route"]))
dep(Bm("Message", -60), T("MessageRole", -60 - DX["MessageRole"]))
xk = gap(3) + 16
p = R("Material", 150)
dep(p, (xk, p[1]), (xk, RY[5] + 30), R("MaterialKind", 30))
xw = gap(5)
p = L("LabAssignment", 60)
dep(p, (xw, p[1]), (xw, RY[5] + 30), R("WorkKind", 30))

# associations that run under the entity rows (student of a quiz attempt / a submission)
ybot = RY[4] + RHT[4] + 24
xu1, xu2 = gap(0) - 14, gap(0) - 28
p = Bm("QuizAttempt")
assoc(R("User", 118), (xu1, BOX["User"][1] + 118), (xu1, ybot), (p[0], ybot), p, m1="1", m2="0..*",
      label="өгдөг", lpos=(CX[2] + 60, ybot - 10))
p = Bm("LabSubmission", -60)
assoc(R("User", 140), (xu2, BOX["User"][1] + 140), (xu2, ybot + 28), (p[0], ybot + 28), p, m1="1", m2="0..*",
      label="илгээдэг", lpos=(CX[4] + 60, ybot + 18))
# a conversation belongs to a course; the chat controller saves the messages
p = Bm("Course", -60)
assoc(p, (p[0], ych2 - 12), (CX[0] + 60, ych2 - 12), T("Conversation", 60), m1="1", m2="0..*", comp=True)
xm = gap(0) + 14
p = L("ChatController", 100)
dep(p, (xm, p[1]), (xm, BOX["Message"][1] + 110), L("Message", 110))
xe = gap(2) - 16
p = L("Material", 90)
dep(p, (xe, p[1]), (xe, RY[5] + 30), R("MaterialStatus", 30))
dep(Bm("QuizQuestion"), T("ReviewStatus"))
dep(Bm("LabSubmission"), T("SubmissionStatus"))

render_lines()
for n in C:
    draw_box(n)
s.save("3.2-design-class", W, H)
