"""Plain ER diagram of the whole database (dbdiagram-like): all 23 tables, every column with its type."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
C = json.load(open(HERE / "database_schema_full_columns.json", encoding="utf-8"))
ls = C["lab_submissions"]
# diagram only: the 7 ai_* service columns are shown as ai_review + ai_reviewed_at and one note row
AI_HIDE = {"ai_score?", "ai_error?", "ai_model?", "ai_prompt_tokens?", "ai_output_tokens?"}
k = [r[1] for r in ls].index("ai_review?")
ls[:] = [r for r in ls if r[1] not in AI_HIDE]
k = [r[1] for r in ls].index("ai_reviewed_at?")
ls.insert(k + 1, ["NOTE", "+5 AI туслах талбар", "", ""])
TY = {"Integer": "int", "BigInteger": "bigint", "String": "varchar", "Text": "text", "Boolean": "bool",
      "DateTime": "timestamptz", "Date": "date", "Enum": "enum", "Float": "float", "JSON": "json", "VECTOR": "vector(384)"}
assert len(C) == 23 and sum(r[0] == "FK" for v in C.values() for r in v) == 45

TW, HH, RH, GAP, TG, M = 262, 30, 21, 78, 26, 24
HEAD, LINE, GRID = "#2E6094", "#8C99A8", "#E4EAF1"
X = [M + i * (TW + GAP) for i in range(7)]
COLS = [["conversations", "messages", "system_settings"],
        ["organizations", "users", "enrollments", "topics", "answer_cache"],
        ["courses", "course_events", "faq_items"],
        ["materials", "chunks", "generation_jobs"],
        ["summaries", "glossary_terms", "quiz_questions"],
        ["flashcard_reviews", "quiz_attempts", "quiz_answers"],
        ["lab_assignments", "lab_submissions", "lab_submission_files"]]
h = lambda n: HH + RH * len(C[n])
pos = {}
LANE = 52                       # free channel above the tables for the long lab links
for ci, names in enumerate(COLS):
    y = M + LANE
    for n in names:
        pos[n] = [X[ci], y]; y += h(n) + TG
# align a few tables so their links are straight
def shift(col, dy):
    for n in COLS[col]: pos[n][1] += dy
o = []
def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def text(x, y, s, size, color, weight="normal", anchor="start"):
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}" '
             f'text-anchor="{anchor}" dominant-baseline="central">{esc(s)}</text>')
def rect(x, y, w, hh, fill, stroke="none", r=0, sw=1.0):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{hh:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def poly(*p, sw=1.5, color=LINE):
    o.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in p) + f'" fill="none" stroke="{color}" stroke-width="{sw}"/>')
def dot(x, y): o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="#fff" stroke="{LINE}" stroke-width="1.5"/>')
def crow(x, y, d):          # many-end at edge point, d = direction into table
    dx, dy = d
    bx, by = x - dx * 11, y - dy * 11
    for s_ in (-6, 0, 6):
        poly((bx, by), (x + (s_ if dy else 0), y + (s_ if dx else 0)))
L = lambda n: pos[n][0]; R = lambda n: pos[n][0] + TW
top = lambda n: pos[n][1]; bot = lambda n: pos[n][1] + h(n)
def ry(n, col):
    k = [r[1].rstrip("?") for r in C[n]].index(col)
    return pos[n][1] + HH + RH * k + RH / 2

# vertical alignment tweaks: users.id row level with courses.teacher_id, materials.course_id with courses.id
shift(2, ry("users", "id") - ry("courses", "teacher_id"))
shift(3, ry("courses", "id") - ry("materials", "course_id") + RH * 0)
g = lambda c: X[c] - GAP / 2

def vlink(parent, child, dx=TW / 2):
    x = L(child) + dx
    if top(child) > bot(parent):
        poly((x, bot(parent)), (x, top(child))); dot(x, bot(parent) + 5); crow(x, top(child), (0, 1))
    else:
        poly((x, top(parent)), (x, bot(child))); dot(x, top(parent) - 5); crow(x, bot(child), (0, -1))
def elink(parent, child, ccol, xb, side="r"):
    y1, y2 = ry(parent, "id"), ry(child, ccol)
    if side == "r":   # parent right -> child left
        poly((R(parent), y1), (xb, y1), (xb, y2), (L(child), y2)); dot(R(parent) + 5, y1); crow(L(child), y2, (1, 0))
    else:             # parent left -> child right
        poly((L(parent), y1), (xb, y1), (xb, y2), (R(child), y2)); dot(L(parent) - 5, y1); crow(R(child), y2, (-1, 0))
def bus(parent, side, pcol, xs, kids):
    py = ry(parent, pcol); px = L(parent) if side == "l" else R(parent)
    ys = [py]
    for n, col in kids:
        yy = ry(n, col); ys.append(yy)
        if L(n) > xs: poly((xs, yy), (L(n), yy)); crow(L(n), yy, (1, 0))
        else: poly((xs, yy), (R(n), yy)); crow(R(n), yy, (-1, 0))
    poly((px, py), (xs, py)); dot(px + (-5 if side == "l" else 5), py)
    poly((xs, min(ys)), (xs, max(ys)))

vlink("organizations", "users"); vlink("conversations", "messages")
bus("users", "l", "id", g(1), [("conversations", "user_id"), ("system_settings", "updated_by_id")])
vlink("materials", "chunks"); vlink("lab_assignments", "lab_submissions"); vlink("lab_submissions", "lab_submission_files"); vlink("quiz_attempts", "quiz_answers")
vlink("courses", "course_events")
poly((R("users"), ry("users", "id")), (L("courses"), ry("courses", "teacher_id"))); dot(R("users") + 5, ry("users", "id")); crow(L("courses"), ry("courses", "teacher_id"), (1, 0))
bus("courses", "l", "created_at", g(2) - 10, [("enrollments", "course_id"), ("topics", "course_id"), ("answer_cache", "course_id")])
bus("courses", "r", "id", g(3), [("materials", "course_id"), ("faq_items", "course_id")])
bus("materials", "r", "id", g(4), [("generation_jobs", "material_id"), ("summaries", "material_id"),
                                   ("glossary_terms", "material_id"), ("quiz_questions", "material_id")])
# long links through the top channel: courses / materials -> lab_assignments
def toplink(parent, px, lane_y, cx):
    poly((px, top(parent)), (px, lane_y), (cx, lane_y), (cx, top("lab_assignments")))
    dot(px, top(parent) - 5); crow(cx, top("lab_assignments"), (0, 1))
toplink("courses", L("courses") + TW / 2, M - 4, L("lab_assignments") + TW * 0.7)
toplink("materials", L("materials") + TW / 2, M + 18, L("lab_assignments") + TW * 0.3)
elink("glossary_terms", "flashcard_reviews", "term_id", g(5) - 12)
elink("quiz_questions", "quiz_answers", "question_id", g(5) + 12)

for n, rows in C.items():
    x, y = pos[n]
    rect(x + 2, y + 3, TW, h(n), "#D5DCE5", r=5)                 # soft shadow
    rect(x, y, TW, h(n), "#FFFFFF", "#B9C4D0", r=5)
    rect(x, y, TW, HH, HEAD, r=5); rect(x, y + HH - 5, TW, 5, HEAD)
    text(x + 10, y + HH / 2, n, 15, "#FFFFFF", "bold")
    for k, (m, c, ty, tgt) in enumerate(rows):
        yy = y + HH + RH * k
        if k % 2: rect(x + 1, yy, TW - 2, RH, "#F5F8FB")
        if k: poly((x + 1, yy), (x + TW - 1, yy), sw=0.8, color=GRID)
        name_c = "#1A1A1A"
        if m == "NOTE":
            text(x + 10, yy + RH / 2, c, 12, "#7A8594", "normal"); continue
        text(x + 10, yy + RH / 2, c, 13, name_c, "bold" if m == "PK" else "normal")
        tag = {"PK": "PK", "FK": "FK", "UK": "UK"}.get(m, "")
        if tag:
            text(x + 10 + len(c) * 7.2 + 8, yy + RH / 2, tag, 10, "#2E6094" if tag != "FK" else "#0E7A62", "bold")
        text(x + TW - 10, yy + RH / 2, TY.get(ty, ty.lower()), 11.5, "#7A8594", anchor="end")
    rect(x, y, TW, h(n), "none", "#B9C4D0", r=5)

W = X[-1] + TW + M
H = max(bot(n) for n in C) + M
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" '
       f'font-family="Arial, Helvetica, sans-serif"><rect width="100%" height="100%" fill="#fff"/>' + "".join(o) + "</svg>")
(HERE.parent / "3.9-database-schema-full.svg").write_text(svg, encoding="utf-8"); print(round(W), round(H))
