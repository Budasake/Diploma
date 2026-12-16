"""One combined ER diagram (22 tables, keys only), zones by domain, crow's-foot lines."""
TW, HH, RH = 330, 42, 30          # table width, header height, row height
GAP = 112                          # gutter between columns
X = [40 + i * (TW + GAP) for i in range(5)]
NAVY, NAVY2, LINE = "#1B2B44", "#155A8A", "#3F4E5E"
ZONE = {"pink": ("#FDECEE", "#E07A86", "#8E2A3A"), "orange": ("#FEF1E6", "#E08A4A", "#8A4512"),
        "yellow": ("#FFF8DD", "#D9B23C", "#6E5200"), "green": ("#E9F6EC", "#3E9B57", "#22663A"),
        "blue": ("#EAF3FC", "#4A90D9", "#1F4E79"), "teal": ("#E8F5F2", "#2E8B7A", "#1E5E52"),
        "purple": ("#F4EEFC", "#9B7BD8", "#4B2A8A")}
T = {  # name: rows (mark, column, target)
 "organizations": [("PK","id",""),("UK","name","")],
 "users": [("PK","id",""),("FK","organization_id?","organizations"),("UK","email","")],
 "system_settings": [("PK","key",""),("FK","updated_by_id?","users")],
 "conversations": [("PK","id",""),("FK","course_id","courses"),("FK","user_id","users")],
 "messages": [("PK","id",""),("FK","conversation_id","conversations"),("FK","faq_item_id?","faq_items")],
 "answer_cache": [("PK","id",""),("FK","course_id","courses"),("","embedding","vector(384)")],
 "courses": [("PK","id",""),("FK","teacher_id","users"),("UK","join_code","")],
 "topics": [("PK","id",""),("FK","course_id","courses")],
 "enrollments": [("PK","id",""),("FK*","course_id","courses"),("FK*","student_id","users")],
 "course_events": [("PK","id",""),("FK","course_id","courses"),("FK","created_by_id?","users")],
 "faq_items": [("PK","id",""),("FK","course_id","courses"),("FK","created_by_id?","users")],
 "materials": [("PK","id",""),("FK","course_id","courses"),("FK","uploaded_by_id?","users"),("FK","topic_id?","topics"),("UK","stored_name","")],
 "lab_assignments": [("PK","id",""),("FK","course_id","courses"),("FK","material_id?","materials"),("FK","created_by_id?","users")],
 "lab_submissions": [("PK","id",""),("FK*","assignment_id","lab_assignments"),("FK*","student_id","users"),("FK","graded_by_id?","users"),("UK","stored_name","")],
 "chunks": [("PK","id",""),("FK","material_id","materials"),("FK","course_id","courses"),("","embedding","vector(384)")],
 "generation_jobs": [("PK","id",""),("FK","material_id","materials"),("FK","created_by_id?","users")],
 "summaries": [("PK","id",""),("FK","material_id","materials"),("FK","course_id","courses"),("FK","reviewed_by_id?","users")],
 "glossary_terms": [("PK","id",""),("FK","material_id","materials"),("FK","course_id","courses"),("FK","reviewed_by_id?","users")],
 "quiz_questions": [("PK","id",""),("FK","material_id","materials"),("FK","course_id","courses"),("FK","reviewed_by_id?","users")],
 "flashcard_reviews": [("PK","id",""),("FK*","student_id","users"),("FK*","term_id","glossary_terms")],
 "quiz_answers": [("PK","id",""),("FK","attempt_id","quiz_attempts"),("FK","question_id?","quiz_questions")],
 "quiz_attempts": [("PK","id",""),("FK","student_id","users"),("FK","course_id","courses"),("FK","topic_id?","topics")],
}
assert len(T) == 22 and sum(r[0].startswith("FK") for v in T.values() for r in v) == 44
o, pos = [], {}
def esc(t): return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def h(n): return HH + RH * len(T[n])
def text(x, y, s, size, color="#111", weight="normal", anchor="start"):
    o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}" dominant-baseline="central">{esc(s)}</text>')
def rect(x, y, w, hh, fill, stroke="none", r=0, sw=1.5):
    o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{hh:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def poly(*p, sw=2.2):
    o.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in p) + f'" fill="none" stroke="{LINE}" stroke-width="{sw}"/>')

ZL, ZP, TG = 46, 18, 36            # zone label height, zone padding, gap between tables in a zone
zones = []
def stack(col, y, title, colour, names, align=None):
    """place tables in a column starting at y; returns bottom of the zone."""
    zy = y; y += ZL
    for i, n in enumerate(names):
        if align and n in align: y = max(y, align[n])
        pos[n] = (X[col], y); y += h(n) + TG
    zones.append((col, zy, y - TG + ZP, title, colour))
    return y - TG + ZP
Y0 = 20
b = stack(0, Y0, "Хэрэглэгч", "pink", ["organizations", "users", "system_settings"])
uy = pos["users"][1]
stack(0, b + 26, "Чат", "orange", ["conversations", "messages", "answer_cache"])
stack(1, uy - ZL - 0, "Хичээл", "yellow", ["courses", "topics", "enrollments", "course_events", "faq_items"])
b = stack(2, uy - ZL, "Материал", "green", ["materials"])
stack(2, b + 26, "Лаб, бие даалт", "blue", ["lab_assignments", "lab_submissions"])
b = stack(3, Y0, "Материалын хэсэг", "green", ["chunks", "generation_jobs"])
stack(3, b + 26, "AI ноорог (багш батална)", "teal", ["summaries", "glossary_terms", "quiz_questions"])
gy, qy = pos["glossary_terms"][1], pos["quiz_questions"][1]
stack(4, Y0, "Сурах хэрэгсэл", "purple", ["flashcard_reviews", "quiz_attempts", "quiz_answers"])

for col, zy, zb, title, c in zones:
    fill, stroke, tc = ZONE[c]
    rect(X[col] - ZP, zy, TW + 2 * ZP, zb - zy, fill, stroke, r=14, sw=1.6)
    text(X[col] + TW / 2, zy + ZL / 2 + 1, title, 21, tc, "bold", "middle")

def row_y(n, k): return pos[n][1] + HH + RH * k + RH / 2
def rowk(n, col):
    return [r[1].rstrip("?") for r in T[n]].index(col)
# lines (drawn before tables so tables cover line ends)
def one(x, y, d, optional=False):     # parent end marker at edge point (x,y); d = direction into the table
    dx, dy = d
    for k in ((8,) if optional else (8, 15)):
        cx, cy = x - dx * k, y - dy * k
        poly((cx - dy * 9, cy - dx * 9), (cx + dy * 9, cy + dx * 9), sw=2.2)
    if optional:
        cx, cy = x - dx * 21, y - dy * 21
        o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="#fff" stroke="{LINE}" stroke-width="2"/>')
def many(x, y, d):                    # child end: zero-or-many
    dx, dy = d
    bx, by = x - dx * 15, y - dy * 15
    for s_ in (-10, 0, 10):
        poly((bx, by), (x - dy * s_ * -1 if dx == 0 else x, y + (s_ if dx else 0)) if False else (x + (s_ if dy else 0), y + (s_ if dx else 0)), sw=2.2)
    cx, cy = x - dx * 22, y - dy * 22
    o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="#fff" stroke="{LINE}" stroke-width="2"/>')
L = lambda n: pos[n][0]
R = lambda n: pos[n][0] + TW
top = lambda n: pos[n][1]
bot = lambda n: pos[n][1] + h(n)
# vertical links inside a column (parent above/below child)
def vlink(parent, child, opt=False, dx=TW / 2):
    x = L(child) + dx
    if top(child) > bot(parent):
        poly((x, bot(parent)), (x, top(child))); one(x, bot(parent), (0, -1), opt); many(x, top(child), (0, -1))
    else:
        poly((x, top(parent)), (x, bot(child))); one(x, top(parent), (0, 1), opt); many(x, bot(child), (0, 1))
vlink("organizations", "users", True)
vlink("users", "system_settings", True)
vlink("conversations", "messages")
vlink("materials", "lab_assignments", True, 34)
vlink("lab_assignments", "lab_submissions")
vlink("quiz_attempts", "quiz_answers")
# elbow link: parent right edge row -> child left edge row, bend at xb
def elink(parent, pk, child, ck, xb, opt=False):
    y1, y2 = row_y(parent, pk), row_y(child, ck)
    poly((R(parent), y1), (xb, y1), (xb, y2), (L(child), y2)); one(R(parent), y1, (-1, 0), opt); many(L(child), y2, (1, 0))
g = lambda c: X[c] - GAP / 2       # gutter middle left of column c
elink("users", 0, "courses", 1, g(1) + 22)
elink("courses", 0, "materials", 1, g(2))
elink("topics", 0, "materials", 3, g(2) + 22, True)
elink("glossary_terms", 0, "flashcard_reviews", 2, g(4) - 22)
elink("quiz_questions", 0, "quiz_answers", 2, g(4) + 22, True)
# bus: courses (left edge, last row) -> children on both sides of gutter g(1)
def bus(parent, side, pk, xs, kids):
    py = row_y(parent, pk)
    px = L(parent) if side == "l" else R(parent)
    ys = [py]
    for n, col in kids:
        yy = row_y(n, rowk(n, col)); ys.append(yy)
        if L(n) > xs: poly((xs, yy), (L(n), yy)); many(L(n), yy, (1, 0))
        else: poly((xs, yy), (R(n), yy)); many(R(n), yy, (-1, 0))
    poly((px, py), (xs, py)); one(px, py, (1, 0) if side == "l" else (-1, 0))
    poly((xs, min(ys)), (xs, max(ys)))
    o.append(f'<circle cx="{xs:.1f}" cy="{py:.1f}" r="4" fill="{LINE}"/>')
bus("courses", "l", 2, g(1) - 22, [("topics", "course_id"), ("enrollments", "course_id"), ("course_events", "course_id"),
    ("faq_items", "course_id"), ("conversations", "course_id"), ("answer_cache", "course_id")])
bus("materials", "r", 0, g(3), [("chunks", "material_id"), ("generation_jobs", "material_id"), ("summaries", "material_id"),
    ("glossary_terms", "material_id"), ("quiz_questions", "material_id")])

# legend under the learning zone
lz = [z for z in zones if z[3] == "Сурах хэрэгсэл"][0]
lx, ly = X[4] - ZP, lz[2] + 26
lw, lh = TW + 2 * ZP, max(z[2] for z in zones) - ly
rect(lx, ly, lw, lh, "#F7F9FC", "#8A9BB0", r=14, sw=1.6)
text(lx + 20, ly + 30, "Тэмдэглэгээ", 21, "#1B2B44", "bold")
yy = ly + 72
for m, d in (("PK", "үндсэн түлхүүр"), ("FK", "гадаад түлхүүр"), ("UK", "давтагдахгүй"),
             ("FK*", "хосоороо давтагдахгүй"), ("?", "хоосон байж болно")):
    text(lx + 20, yy, m, 17, "#155A8A" if m in ("PK", "UK") else "#0E7A62", "bold")
    text(lx + 72, yy, d, 17, "#1A1A1A"); yy += 34
yy += 8
for opt, d in ((False, "нэг — олон"), (True, "0 эсвэл 1 — олон")):
    x1, x2 = lx + 20, lx + 110
    poly((x1, yy), (x2, yy)); one(x1, yy, (-1, 0), opt); many(x2, yy, (1, 0))
    text(lx + 128, yy, d, 17, "#1A1A1A"); yy += 38
text(lx + 20, yy + 4, "users руу заасан FK-г", 16, "#444")
text(lx + 20, yy + 26, "шугамаар зураагүй", 16, "#444")
text(lx + 20, ly + lh - 46, "22 хүснэгт", 26, "#1F6FE5", "bold")
text(lx + 20, ly + lh - 16, "44 гадаад түлхүүр", 17, "#1A1A1A")

for n, rows in T.items():
    x, y = pos[n]
    rect(x, y, TW, h(n), "#FFFFFF", "#8A9BB0", r=4, sw=1.5)
    rect(x, y, TW, HH, NAVY2 if n in ("users", "courses", "materials") else NAVY, r=4)
    rect(x, y + HH - 6, TW, 6, NAVY2 if n in ("users", "courses", "materials") else NAVY)
    text(x + 14, y + HH / 2 + 1, n, 21, "#FFFFFF", "bold")
    for k, (m, c, tgt) in enumerate(rows):
        yy = y + HH + RH * k
        if m.startswith("FK"): rect(x + 1, yy, TW - 2, RH, "#EEF5FC")
        mc = "#155A8A" if m in ("PK", "UK") else "#0E7A62"
        text(x + 12, yy + RH / 2 + 1, m, 15, mc, "bold")
        text(x + 56, yy + RH / 2 + 1, c, 17, "#1A1A1A")
        if tgt: text(x + TW - 10, yy + RH / 2 + 1, tgt, 14, "#0E7A62" if m.startswith("FK") else "#666", anchor="end")
    rect(x, y, TW, h(n), "none", "#8A9BB0", r=4, sw=1.5)

W = X[4] + TW + 40
H = max(z[2] for z in zones) + 20
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}" '
       f'font-family="Arial, Helvetica, sans-serif"><rect width="100%" height="100%" fill="#fff"/>' + "".join(o) + "</svg>")
open(__import__("pathlib").Path(__file__).resolve().parent.parent / "3.9-database-schema-combined.svg", "w", encoding="utf-8").write(svg); print(W, round(H))
