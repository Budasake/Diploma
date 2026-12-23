"""ER diagram of the whole database (crow's foot notation): all 23 tables, every column with its type and a line for
every one of the 45 foreign keys (the script fails if one is missing).

Run:  python3 database_schema_full.py && ./export.sh 3.9-database-schema-full
Columns come from database_schema_full_columns.json ([key, name("?" = nullable), type, target table]).

Routing: every parent table has its own colour and its own vertical lane in the gutters between the table columns; the
lanes are joined by horizontal trunks above the tables. A filled dot is a junction — lines that only cross have none.
Parent end = bar (one), child end = crow's foot (many).
"""
import json
from pathlib import Path

from svgkit import text_width

HERE = Path(__file__).resolve().parent
C = json.load(open(HERE / "database_schema_full_columns.json", encoding="utf-8"))
TY = {"Integer": "int", "BigInteger": "bigint", "String": "varchar", "Text": "text", "Boolean": "bool",
      "DateTime": "timestamptz", "Date": "date", "Enum": "enum", "Float": "float", "JSON": "json", "VECTOR": "vector(384)"}
FKS = {(n, r[1].rstrip("?")): r[3] for n, rows in C.items() for r in rows if r[0] == "FK"}
assert len(C) == 23 and len(FKS) == 45

TW, HH, RH, GAP, TG, M = 216, 30, 22, 68, 28, 20
HEAD, GRID = "#2E6094", "#E4EAF1"
COL = {"courses": "#1F6FB2", "users": "#C2571A", "materials": "#2B8A4B", "topics": "#7B4BB3", "other": "#4A5560"}
COLS = [["conversations", "messages", "system_settings"],
        ["organizations", "users", "enrollments", "topics", "answer_cache"],
        ["courses", "course_events", "faq_items"],
        ["materials", "chunks", "generation_jobs"],
        ["summaries", "glossary_terms", "quiz_questions"],
        ["flashcard_reviews", "quiz_attempts", "quiz_answers"],
        ["lab_assignments", "lab_submissions", "lab_submission_files"]]
X = [M + i * (TW + GAP) for i in range(7)]
TRUNK = {"courses": M, "users": M + 12, "materials": M + 24, "topics": M + 36}
TOP = M + 36 + 22
START = [TOP + 40, TOP, TOP, TOP, TOP, TOP, TOP]


def h(n):
    return HH + RH * len(C[n])


pos = {}
for ci, names in enumerate(COLS):
    y = START[ci]
    for n in names:
        pos[n] = (X[ci], y)
        y += h(n) + TG

o, lines, over = [], [], []
drawn = set()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, color, weight="normal", anchor="start"):
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}" '
             f'text-anchor="{anchor}" dominant-baseline="central">{esc(s)}</text>')


def rect(x, y, w, hh, fill, stroke="none", r=0, sw=1.0):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{hh:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" '
             f'stroke-width="{sw}"/>')


def poly(*p, c, sw=1.6):
    lines.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in p) +
                 f'" fill="none" stroke="{c}" stroke-width="{sw}"/>')


def dot(x, y, c):
    over.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{c}"/>')


def bar(x, y, vertical_line, c):
    """«one» end: short bar across the line."""
    if vertical_line:
        poly((x - 6, y), (x + 6, y), c=c, sw=1.8)
    else:
        poly((x, y - 6), (x, y + 6), c=c, sw=1.8)


def crow(x, y, dx, dy, c):
    """«many» end at the table edge (x, y); (dx, dy) = direction into the table."""
    for k in (-6, 6):
        poly((x - dx * 11, y - dy * 11), (x + (k if dy else 0), y + (k if dx else 0)), c=c)


def ry(n, col):
    k = [r[1].rstrip("?") for r in C[n]].index(col)
    return pos[n][1] + HH + RH * k + RH / 2


def lane(g, i):
    """x of lane i (0…3) in gutter g = the gap left of table column g (0-based)."""
    return X[g] - GAP + 18 + i * 10.5


def edge(n, g):
    """(x, direction into the table) of table n seen from gutter g."""
    return (pos[n][0], 1) if COLS[g].count(n) else (pos[n][0] + TW, -1)


def bus(parent, g, i, kids=(), parents=(), to=()):
    """vertical lane i in gutter g with stubs to child columns `kids` = [(table, fk column)] and to the parent's id;
    `to` = extra y values the lane must reach (trunks)."""
    c = COL.get(parent, COL["other"])
    x = lane(g, i)
    ys = list(to)
    stubs = []
    for n in parents:
        ex, d = edge(n, g)
        y = ry(n, "id")
        poly((x, y), (ex, y), c=c)
        bar(ex - d * 7, y, False, c)
        stubs.append(y)
    for n, col in kids:
        assert FKS[(n, col)] == parent, (n, col, parent)
        drawn.add((n, col))
        ex, d = edge(n, g)
        y = ry(n, col)
        poly((x, y), (ex, y), c=c)
        crow(ex, y, d, 0, c)
        stubs.append(y)
    ys += stubs
    poly((x, min(ys)), (x, max(ys)), c=c)
    for y in stubs:
        if min(ys) < y < max(ys):
            dot(x, y, c)
    return x


def trunk(parent, xs):
    y, c = TRUNK[parent], COL[parent]
    poly((min(xs), y), (max(xs), y), c=c)
    for x in xs:
        if min(xs) < x < max(xs):
            dot(x, y, c)


def vlink(parent, child, col):
    """parent directly above its child in the same column."""
    assert FKS[(child, col)] == parent
    drawn.add((child, col))
    c = COL.get(parent, COL["other"])
    x = pos[child][0] + TW / 2
    y1, y2 = pos[parent][1] + h(parent), pos[child][1]
    poly((x, y1), (x, y2), c=c)
    bar(x, y1 + 6, True, c)
    crow(x, y2, 0, 1, c)


T = TRUNK
# courses.id — left part (conversations and the tables of column 2, 3), right part (columns 4–7)
c2 = bus("courses", 1, 0, [("conversations", "course_id")], to=[T["courses"]])
c3 = bus("courses", 2, 1, [("enrollments", "course_id"), ("topics", "course_id"), ("answer_cache", "course_id"),
                           ("course_events", "course_id"), ("faq_items", "course_id")], ["courses"], [T["courses"]])
trunk("courses", [c2, c3])
c4 = bus("courses", 3, 0, [("materials", "course_id"), ("chunks", "course_id")], ["courses"], [T["courses"]])
c5 = bus("courses", 4, 1, [("summaries", "course_id"), ("glossary_terms", "course_id"), ("quiz_questions", "course_id")],
         to=[T["courses"]])
c6 = bus("courses", 5, 2, [("quiz_attempts", "course_id")], to=[T["courses"]])
c7 = bus("courses", 6, 1, [("lab_assignments", "course_id")], to=[T["courses"]])
trunk("courses", [c4, c5, c6, c7])
# users.id
bus("users", 1, 1, [("conversations", "user_id"), ("system_settings", "updated_by_id")], ["users"])
u3 = bus("users", 2, 2, [("enrollments", "student_id"), ("courses", "teacher_id"), ("course_events", "created_by_id"),
                         ("faq_items", "created_by_id")], ["users"], [T["users"]])
u4 = bus("users", 3, 1, [("materials", "uploaded_by_id"), ("generation_jobs", "created_by_id")], to=[T["users"]])
u5 = bus("users", 4, 2, [("summaries", "reviewed_by_id"), ("glossary_terms", "reviewed_by_id"),
                         ("quiz_questions", "reviewed_by_id")], to=[T["users"]])
u6 = bus("users", 5, 3, [("flashcard_reviews", "student_id"), ("quiz_attempts", "student_id")], to=[T["users"]])
u7 = bus("users", 6, 2, [("lab_assignments", "created_by_id"), ("lab_submissions", "student_id"),
                         ("lab_submissions", "graded_by_id")], to=[T["users"]])
trunk("users", [u3, u4, u5, u6, u7])
# materials.id
m5 = bus("materials", 4, 0, [("chunks", "material_id"), ("generation_jobs", "material_id"), ("summaries", "material_id"),
                             ("glossary_terms", "material_id"), ("quiz_questions", "material_id")], ["materials"],
         [T["materials"]])
m7 = bus("materials", 6, 0, [("lab_assignments", "material_id")], to=[T["materials"]])
trunk("materials", [m5, m7])
# topics.id
t3 = bus("topics", 2, 0, [], ["topics"], [T["topics"]])
t4 = bus("topics", 3, 2, [("materials", "topic_id")], to=[T["topics"]])
t6 = bus("topics", 5, 1, [("quiz_attempts", "topic_id")], to=[T["topics"]])
trunk("topics", [t3, t4, t6])
# single links
bus("glossary_terms", 5, 0, [("flashcard_reviews", "term_id")], ["glossary_terms"])
bus("quiz_questions", 5, 0, [("quiz_answers", "question_id")], ["quiz_questions"])
vlink("organizations", "users", "organization_id")
vlink("conversations", "messages", "conversation_id")
vlink("quiz_attempts", "quiz_answers", "attempt_id")
vlink("lab_assignments", "lab_submissions", "assignment_id")
vlink("lab_submissions", "lab_submission_files", "submission_id")
# faq_items → messages: under column 2
yb = pos["answer_cache"][1] + h("answer_cache") + 16
bus("faq_items", 1, 2, [("messages", "faq_item_id")], to=[yb])
bus("faq_items", 2, 3, [], ["faq_items"], [yb])
poly((lane(1, 2), yb), (lane(2, 3), yb), c=COL["other"])
assert drawn == set(FKS), set(FKS) - drawn

for n, rows in C.items():
    x, y = pos[n]
    rect(x, y, TW, h(n), "#FFFFFF", "#8FA3B8", r=3)
    rect(x, y, TW, HH, HEAD, r=3)
    rect(x, y + HH - 5, TW, 5, HEAD)
    text(x + 9, y + HH / 2, n, 15.5, "#FFFFFF", "bold")
    for k, (m, c, ty, _) in enumerate(rows):
        yy = y + HH + RH * k
        if k % 2:
            rect(x + 1, yy, TW - 2, RH, "#F3F7FB")
        if k:
            o.append(f'<path d="M{x + 1},{yy} H{x + TW - 1}" stroke="{GRID}" stroke-width="0.8"/>')
        text(x + 9, yy + RH / 2, c, 14, "#1A1A1A", "bold" if m == "PK" else "normal")
        if m:
            text(x + 9 + text_width(c, 14, m == "PK") + 9, yy + RH / 2, m, 10.5, "#0E7A62" if m == "FK" else "#2E6094", "bold")
        text(x + TW - 8, yy + RH / 2, TY.get(ty, ty.lower()), 12, "#5C6876", anchor="end")
    rect(x, y, TW, h(n), "none", "#8FA3B8", r=3)

# legend in the free place under column 6
lx, ly = X[5], pos["quiz_answers"][1] + h("quiz_answers") + 44
rect(lx, ly, TW, 286, "#FFFFFF", "#8FA3B8", r=3)
text(lx + 12, ly + 20, "Тэмдэглэгээ", 15, "#1A1A1A", "bold")
yy = ly + 48
for key, lab in [("courses", "courses.id руу"), ("users", "users.id руу"), ("materials", "materials.id руу"),
                 ("topics", "topics.id руу"), ("other", "бусад хүснэгт рүү")]:
    poly((lx + 12, yy), (lx + 60, yy), c=COL[key], sw=2.2)
    text(lx + 72, yy, lab, 13.5, "#1A1A1A")
    yy += 24
poly((lx + 12, yy + 2), (lx + 60, yy + 2), c=COL["other"])
bar(lx + 19, yy + 2, False, COL["other"])
crow(lx + 60, yy + 2, 1, 0, COL["other"])
text(lx + 72, yy + 2, "нэг — олон", 13.5, "#1A1A1A")
for a, b in [("PK", "үндсэн түлхүүр"), ("FK", "гадаад түлхүүр"), ("UK", "давтагдашгүй утга")]:
    yy += 23
    text(lx + 12, yy, a, 12, "#0E7A62" if a == "FK" else "#2E6094", "bold")
    text(lx + 72, yy, b, 13.5, "#1A1A1A")
yy += 23
text(lx + 12, yy, "нэр?", 13.5, "#1A1A1A")
text(lx + 72, yy, "хоосон байж болно", 13.5, "#1A1A1A")

W = X[-1] + TW + M
H = max([yb] + [pos[n][1] + h(n) for n in C]) + M
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" '
       f'font-family="Arial, Helvetica, sans-serif"><rect width="100%" height="100%" fill="#fff"/>'
       + "".join(o) + "".join(lines) + "".join(over) + "</svg>")
(HERE.parent / "3.9-database-schema-full.svg").write_text(svg, encoding="utf-8")
print("3.9-database-schema-full", round(W), round(H), len(drawn), "FK lines")
