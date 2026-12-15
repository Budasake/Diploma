"""Draws the analysis class diagram (thesis figure «Шинжилгээний класс диаграм»).

Run:  python3 analysis_class.py && ./export.sh 2.4-analysis-class
Hand-placed 3×3 grid with straight (orthogonal) lines; Mermaid's automatic layout curved and crossed them.
"""

from svgkit import LINE, Svg

s = Svg()
HEAD, BODY, STROKE = "#BFE3F7", "#F4FAFE", "#1F5F8B"
BW, HH, AH, PAD = 290, 68, 30, 12
C = [165, 605, 1005]
boxes = {}


def height(attrs):
    return HH + PAD * 2 + AH * len(attrs) - 4


def cls(key, cx, top, name, mn, attrs):
    h = height(attrs)
    x = cx - BW / 2
    s.rect(x, top, BW, h, BODY, STROKE, r=4)
    s.rect(x, top, BW, HH, HEAD, STROKE, r=4)
    s.text(cx, top + 25, name, 21, "bold")
    s.text(cx, top + 50, f"({mn})", 16, color="#1F4E79", style="italic")
    for i, a in enumerate(attrs):
        s.text(x + 16, top + HH + PAD + AH / 2 + i * AH, a, 18, anchor="start")
    boxes[key] = (x, top, BW, h)


def side(key, d):
    x, y, w, h = boxes[key]
    return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y), "b": (x + w / 2, y + h)}[d]


def diamond(x, y, d):
    """filled diamond touching (x, y) and pointing away in direction d; returns its far tip."""
    dx, dy = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}[d]
    L, W = 24, 9
    pts = [(x, y), (x + dx * L / 2 - dy * W, y + dy * L / 2 + dx * W), (x + dx * L, y + dy * L),
           (x + dx * L / 2 + dy * W, y + dy * L / 2 - dx * W)]
    s.add('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + f'" fill="{LINE}"/>')
    return x + dx * L, y + dy * L


def lab(x, y, t, anchor="middle", bold=False, size=16):
    s.text(x, y, t, size, "bold" if bold else "normal", anchor=anchor, color="#222")


classes = {
    "faq": ("FaqItem", "Түгээмэл асуулт", ["- question : String", "- answer : String"]),
    "lab": ("LabAssignment", "Лаб, бие даалт", ["- title : String", "- due_at : DateTime", "- max_score : int"]),
    "chunk": ("Chunk", "Материалын хэсэг", ["- page : int", "- text : String", "- embedding : vector"]),
    "user": ("User", "Хэрэглэгч", ["- email : String", "- full_name : String", "- role : UserRole"]),
    "course": ("Course", "Хичээл", ["- title : String", "- join_code : String", "- starts_on : Date"]),
    "mat": ("Material", "Материал", ["- filename : String", "- kind : MaterialKind", "- week : int", "- status : Status"]),
    "conv": ("Conversation", "Яриа", ["- title : String", "- created_at : DateTime"]),
    "msg": ("Message", "Мессеж", ["- content : String", "- route : Route", "- citations : JSON"]),
    "draft": ("AiDraft", "AI ноорог", ["- type : DraftType", "- content : String", "- status : ReviewStatus"]),
}
rows = [["faq", "lab", "chunk"], ["user", "course", "mat"], ["conv", "msg", "draft"]]
top = 30
for row in rows:
    for i, key in enumerate(row):
        cls(key, C[i], top, *classes[key])
    top += max(height(classes[k][2]) for k in row) + 95

# User — Course: teaches (1 → 0..*) and studies (0..* — 0..*)
ux, uy = side("user", "r")
cx_, _ = side("course", "l")
for y, name, m1 in ((uy - 24, "заадаг", "1"), (uy + 34, "суралцдаг", "0..*")):
    s.line((ux, y), (cx_, y))
    s.head(cx_, y, "r", filled=False)
    lab((ux + cx_) / 2, y - 14, name, bold=True, size=17)
    lab(ux + 6, y + 16, m1, anchor="start")
    lab(cx_ - 6, y + 16, "0..*", anchor="end")

# Course ◆— LabAssignment (straight up) and FaqItem (branch left)
tx, ty = side("course", "t")
ex, ey = diamond(tx, ty, "u")
lx, ly = side("lab", "b")
s.line((ex, ey), (lx, ly))
bus = (ey + ly) / 2
fx, fy = side("faq", "b")
s.line((tx, bus), (fx, bus), (fx, fy))
lab(tx + 10, ty - 32, "1", anchor="start")
lab(lx + 10, ly + 20, "0..*", anchor="start")
lab(fx + 10, fy + 20, "0..*", anchor="start")

# Course ◆— Material
a, b = side("course", "r"); m, _ = side("mat", "l")
ex, ey = diamond(a, b, "r"); s.line((ex, ey), (m, b))
lab(a + 30, b - 12, "1", anchor="start"); lab(m - 6, b - 12, "0..*", anchor="end")

# Material ◆— Chunk (up)
a, b = side("mat", "t"); _, d = side("chunk", "b")
ex, ey = diamond(a, b, "u"); s.line((ex, ey), (a, d))
lab(a + 12, (ey + d) / 2 + 2, "хуваагдана", anchor="start", bold=True, size=17)
lab(a - 10, b - 32, "1", anchor="end"); lab(a - 10, d + 20, "1..*", anchor="end")

# Material → AiDraft (down)
a, b = side("mat", "b"); _, d = side("draft", "t")
s.line((a, b), (a, d)); s.head(a, d, "d", filled=False)
lab(a + 12, (b + d) / 2, "үүсгэнэ", anchor="start", bold=True, size=17)
lab(a - 10, b + 20, "1", anchor="end"); lab(a - 10, d - 12, "0..*", anchor="end")

# User → Conversation (down)
a, b = side("user", "b"); _, d = side("conv", "t")
s.line((a, b), (a, d)); s.head(a, d, "d", filled=False)
lab(a + 12, (b + d) / 2, "хийдэг", anchor="start", bold=True, size=17)
lab(a - 10, b + 20, "1", anchor="end"); lab(a - 10, d - 12, "0..*", anchor="end")

# Conversation ◆— Message
a, b = side("conv", "r"); c, _ = side("msg", "l")
ex, ey = diamond(a, b, "r"); s.line((ex, ey), (c, b))
lab(a + 30, b - 12, "1", anchor="start"); lab(c - 6, b - 12, "1..*", anchor="end")

W = C[2] + BW / 2 + 25
H = max(y + h for _, y, _, h in boxes.values()) + 25
s.save("2.4-analysis-class", W, H)
