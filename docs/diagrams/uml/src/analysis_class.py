"""Draws the analysis class diagram (thesis figure «Шинжилгээний класс диаграмм»), Visual Paradigm look: name,
attributes and operations of the 9 main classes. The operations are the messages of the analysis sequence diagrams
2.5 / 2.6 (sequences.py), so keep the names the same in both files.

Run:  python3 analysis_class.py && ./export.sh 2.4-analysis-class
Everything that belongs to a course (or a material / conversation) is deleted with it → composition (filled diamond
at the whole). A user is linked by plain associations.
"""

from svgkit import Svg

s = Svg()
FILL, INK = "#87D3F3", "#1A1A1A"
BW, HEAD, RH, PAD = 330, 46, 30, 9
CX = [190, 640, 1090]
box = {}


def height(at, op):
    return HEAD + 2 * PAD + RH * len(at) + 2 * PAD + RH * len(op)


def cls(name, cx, top, at, op):
    h = height(at, op)
    x = cx - BW / 2
    s.rect(x, top, BW, h, FILL, INK, r=0, sw=1.8)
    s.text(cx, top + HEAD / 2, name, 22, "bold", color=INK)
    y = top + HEAD
    for sec in (at, op):
        s.line((x, y), (x + BW, y), color=INK, sw=1.6)
        for i, t in enumerate(sec):
            s.text(x + 14, y + PAD + RH / 2 + i * RH, t, 19, anchor="start", color=INK)
        y += 2 * PAD + RH * len(sec)
    box[name] = (x, top, BW, h)


CLASSES = {
    "FaqItem": (["- question : String", "- answer : String"], ["+ importDocx()", "+ findSimilar(question)"]),
    "LabAssignment": (["- title : String", "- due_at : DateTime", "- max_score : int"],
                      ["+ setDeadline()", "+ setMaxScore()"]),
    "Chunk": (["- page : int", "- text : String", "- embedding : vector"], ["+ search(question)"]),
    "User": (["- email : String", "- full_name : String", "- role : UserRole"],
             ["+ register()", "+ login()", "+ logout()"]),
    "Course": (["- title : String", "- join_code : String", "- starts_on : Date"],
               ["+ create()", "+ update()", "+ regenerateJoinCode()"]),
    "Material": (["- filename : String", "- kind : MaterialKind", "- week : int", "- status : MaterialStatus"],
                 ["+ upload()", "+ process()", "+ generateDrafts()"]),
    "Conversation": (["- title : String", "- created_at : DateTime"], ["+ ask(question)", "+ delete()"]),
    "Message": (["- content : String", "- route : Route", "- citations : JSON"], ["+ getCitations()"]),
    "AiDraft": (["- type : DraftType", "- content : String", "- status : ReviewStatus"], ["+ approve()", "+ reject()"]),
}
GRID = [["FaqItem", "LabAssignment", "Chunk"], ["User", "Course", "Material"], ["Conversation", "Message", "AiDraft"]]
GAP = [150, 140]
y = 24
for r, names in enumerate(GRID):
    hs = [height(*CLASSES[n]) for n in names]
    for c, n in enumerate(names):
        cls(n, CX[c], y + (max(hs) - hs[c] if r == 0 else 0), *CLASSES[n])     # first row: aligned at the bottom
    y += max(hs) + (GAP[r] if r < 2 else 0)
H = y + 24


def edge(n, side, d=0):
    x, top, w, h = box[n]
    return {"t": (x + w / 2 + d, top), "b": (x + w / 2 + d, top + h), "l": (x, top + d), "r": (x + w, top + d)}[side]


def diamond(p, d):
    """filled diamond at the whole; d = direction in which the line leaves the box."""
    x, y = p
    ux, uy = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}[d]
    pts = [(x, y), (x + ux * 14 - uy * 8, y + uy * 14 + ux * 8), (x + ux * 28, y + uy * 28),
           (x + ux * 14 + uy * 8, y + uy * 14 - ux * 8)]
    s.add('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) + f'" fill="{INK}"/>')


def t(x, y, txt, anchor="middle"):
    s.text(x, y, txt, 18, anchor=anchor, color=INK)


def assoc(pts, whole=None):
    s.line(*pts, color=INK, sw=1.8)
    if whole:
        diamond(pts[0], whole)


# --- User — Course -------------------------------------------------------------------------------
a, b = edge("User", "r", 66), edge("Course", "l", 66)
assoc([a, b])
t((a[0] + b[0]) / 2, a[1] - 18, "заадаг")
t(a[0] + 12, a[1] + 18, "1", "start")
t(b[0] - 10, b[1] + 18, "0..*", "end")
a, b = edge("User", "r", 176), edge("Course", "l", 176)
assoc([a, b])
t((a[0] + b[0]) / 2, a[1] - 18, "суралцдаг")
t(a[0] + 10, a[1] + 18, "0..*", "start")
t(b[0] - 10, b[1] + 18, "0..*", "end")
# --- Course ◆— Material ----------------------------------------------------------------------------
a, b = edge("Course", "r", 120), edge("Material", "l", 120)
assoc([a, b], "r")
t((a[0] + b[0]) / 2, a[1] - 18, "агуулна")
t(a[0] + 34, a[1] + 18, "1")
t(b[0] - 10, b[1] + 18, "0..*", "end")
# --- Course ◆— LabAssignment -------------------------------------------------------------------------
a, b = edge("Course", "t", 60), edge("LabAssignment", "b", 60)
assoc([a, b], "u")
t(a[0] + 14, (a[1] + b[1]) / 2, "даалгавартай", "start")
t(a[0] + 14, a[1] - 40, "1", "start")
t(b[0] + 14, b[1] + 18, "0..*", "start")
# --- Course ◆— FaqItem ----------------------------------------------------------------------------------
a, b = edge("Course", "t", -80), edge("FaqItem", "b")
ym = (a[1] + b[1]) / 2 + 8
assoc([a, (a[0], ym), (b[0], ym), b], "u")
t((a[0] + b[0]) / 2, ym - 16, "FAQ-тай")
t(a[0] + 14, a[1] - 40, "1", "start")
t(b[0] + 14, b[1] + 18, "0..*", "start")
# --- Material ◆— Chunk, Material — AiDraft ----------------------------------------------------------------
a, b = edge("Material", "t"), edge("Chunk", "b")
assoc([a, b], "u")
t(a[0] + 14, (a[1] + b[1]) / 2, "хэсэглэгдэнэ", "start")
t(a[0] + 14, a[1] - 40, "1", "start")
t(b[0] + 14, b[1] + 18, "1..*", "start")
a, b = edge("Material", "b"), edge("AiDraft", "t")
assoc([a, b])
t(a[0] + 14, (a[1] + b[1]) / 2, "үүсгэнэ", "start")
t(a[0] + 14, a[1] + 18, "1", "start")
t(b[0] + 14, b[1] - 18, "0..*", "start")
# --- User — Conversation, Course ◆— Conversation, Conversation ◆— Message -----------------------------------
a, b = edge("User", "b", -60), edge("Conversation", "t", -60)
assoc([a, b])
t(a[0] + 14, (a[1] + b[1]) / 2, "эхлүүлдэг", "start")
t(a[0] + 14, a[1] + 18, "1", "start")
t(b[0] + 14, b[1] - 18, "0..*", "start")
a, b = edge("Course", "b", -80), edge("Conversation", "t", 110)
ym = (a[1] + b[1]) / 2
assoc([a, (a[0], ym), (b[0], ym), b], "d")
t((a[0] + b[0]) / 2, ym - 16, "яриатай")
t(a[0] + 14, a[1] + 40, "1", "start")
t(b[0] + 14, b[1] - 18, "0..*", "start")
a, b = edge("Conversation", "r", 100), edge("Message", "l", 100)
assoc([a, b], "r")
t((a[0] + b[0]) / 2, a[1] - 18, "бүрдэнэ")
t(a[0] + 34, a[1] + 18, "1")
t(b[0] - 10, b[1] + 18, "1..*", "end")

s.save("2.4-analysis-class", CX[2] + BW / 2 + 24, H)
