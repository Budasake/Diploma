"""Draws the database schema figure (thesis «Өгөгдлийн сангийн схем»): 22 tables in 7 coloured groups,
lines between groups show the main one-to-many links (1 … N).

Run:  python3 database_schema.py && ./export.sh 3.9-database-schema
"""

from svgkit import PALETTE, Svg

s = Svg()
PW, TH, RH, PAD, GAP = 340, 48, 42, 12, 80   # panel width, title height, row height, padding, column gap
X = [30, 30 + PW + GAP, 30 + 2 * (PW + GAP)]
panels = {}


def panel(key, col, top, title, colour, tables):
    fill, stroke, tc = PALETTE[colour]
    x = X[col]
    h = TH + PAD + RH * len(tables) + 4
    s.rect(x, top, PW, h, fill, stroke, r=12, sw=2)
    s.text(x + PW / 2, top + TH / 2 + 2, title, 22, "bold", color=tc)
    for i, (name, gloss) in enumerate(tables):
        y = top + TH + 4 + i * RH
        s.rect(x + 12, y, PW - 24, RH - 7, "#FFFFFF", stroke, r=6, sw=1.2)
        s.text(x + 22, y + (RH - 7) / 2, name, 20, "bold", anchor="start", color="#111")
        s.text(x + PW - 22, y + (RH - 7) / 2, gloss, 16, anchor="end", color="#444")
    panels[key] = (x, top, PW, h)


R1 = 30
panel("chat", 0, R1, "Чат", "orange",
      [("conversations", "яриа"), ("messages", "мессеж"), ("answer_cache", "кэш")])
panel("user", 1, R1, "Хэрэглэгч", "pink",
      [("organizations", "байгууллага"), ("users", "хэрэглэгч"), ("system_settings", "тохиргоо")])
panel("learn", 2, R1, "Сурах хэрэгсэл", "purple",
      [("quiz_attempts", "сорил"), ("quiz_answers", "хариу"), ("flashcard_reviews", "флэшкарт")])
R2 = R1 + panels["user"][3] + 90
panel("lab", 0, R2, "Лаб, бие даалт", "blue",
      [("lab_assignments", "даалгавар"), ("lab_submissions", "илгээсэн ажил")])
panel("course", 1, R2, "Хичээл", "yellow",
      [("courses", "хичээл"), ("enrollments", "элсэлт"), ("topics", "сэдэв"),
       ("course_events", "хуанли"), ("faq_items", "FAQ")])
panel("draft", 2, R2, "AI ноорог", "teal",
      [("summaries", "хураангуй"), ("glossary_terms", "нэр томьёо"), ("quiz_questions", "асуулт"),
       ("generation_jobs", "AI ажил")])
R3 = R2 + panels["course"][3] + 90
panel("mat", 1, R3, "Материал", "green",
      [("materials", "файл"), ("chunks", "хэсэг (вектор)")])


def edge(key, side, t=0.5):
    x, y, w, h = panels[key]
    return {"l": (x, y + h * t), "r": (x + w, y + h * t), "t": (x + w * t, y), "b": (x + w * t, y + h)}[side]


def link(p1, p2, one_at_start=True):
    """straight line; '1' near p1 and 'N' near p2."""
    s.line(p1, p2, sw=2.2)
    for (x, y), (ox, oy), lab in ((p1, p2, "1"), (p2, p1, "N")):
        dx, dy = ox - x, oy - y
        n = max(abs(dx), abs(dy))
        lx, ly = x + dx / n * 16, y + dy / n * 16
        # put the label beside the line, not on it
        if abs(dx) >= abs(dy):
            s.text(lx + (6 if dx > 0 else -6), ly - 14, lab, 17, "bold", anchor="start" if dx > 0 else "end")
        else:
            s.text(lx + 12, ly + (6 if dy > 0 else -6), lab, 17, "bold", anchor="start")


# users 1 — N chat / learn / courses
y = R1 + panels["user"][3] / 2
link((X[1], y), (X[0] + PW, y))                           # users → conversations
link((X[1] + PW, y), (X[2], y))                           # users → quiz_attempts, flashcards
link(edge("user", "b"), edge("course", "t"))              # users → courses (teacher), enrollments
# courses 1 — N lab / materials / chat
yl = R2 + panels["lab"][3] / 2
link((X[1], yl), (X[0] + PW, yl))                         # courses → lab_assignments
link(edge("course", "b"), edge("mat", "t"))               # courses → materials
cb = R1 + panels["chat"][3]
s.line((X[1], R2 + 34), (X[0] + PW - 70, cb), sw=2.2)                # courses → conversations, cache
s.text(X[0] + PW - 78, cb + 22, "N", 17, "bold", anchor="end")
s.text(X[1] - 14, R2 + 4, "1", 17, "bold", anchor="end")
# materials 1 — N drafts (elbow), drafts 1 — N learning
mx, my = edge("mat", "r")
dx_, dy_ = edge("draft", "b")
s.line((mx, my), (dx_, my), (dx_, dy_), sw=2.2)
s.text(mx + 10, my - 14, "1", 17, "bold", anchor="start")
s.text(dx_ + 12, dy_ + 22, "N", 17, "bold", anchor="start")
link(edge("draft", "t"), edge("learn", "b"))

W = X[2] + PW + 30
H = R3 + panels["mat"][3] + 30
s.save("3.9-database-schema", W, H)
