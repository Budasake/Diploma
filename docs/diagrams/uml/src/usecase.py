"""Draws the three UML use-case diagrams (Зураг 2.1–2.3), one per actor.

Run:  python3 usecase.py   → writes ../2.1-usecase-student.svg, ../2.2-usecase-teacher.svg, ../2.3-usecase-admin.svg
Items marked with * in the comments below are planned (M4–M6); they are drawn the same way, because the
diagrams show the whole project concept.
"""

import math
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent
FILL, STROKE, BOX = "#BFE3F7", "#1F5F8B", "#EEF7FC"
RX, RY = 100, 30


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def draw(filename, title, actor_name, items, side):
    """items: list of (key, label); side: list of (key, label, base_key, kind) with kind include|extend."""
    out = []

    def text(x, y, s, size=14, weight="normal"):
        lines = s.split("\n")
        y0 = y - (len(lines) - 1) * (size + 2) / 2
        for i, line in enumerate(lines):
            out.append(
                f'<text x="{x:.1f}" y="{y0 + i * (size + 2) + size * 0.35:.1f}" font-size="{size}" '
                f'font-weight="{weight}" text-anchor="middle">{esc(line)}</text>'
            )

    n = len(items)
    R = max(380, 62 * n)
    AX, AY = 110, 80 + R * math.sin(math.radians(min(144, 24 * (n - 1)) / 2))
    pos = {}
    span = min(144, 24 * (n - 1))
    for i, (key, _) in enumerate(items):
        a = -span / 2 + span * i / (n - 1)
        pos[key] = (AX + R * math.cos(math.radians(a)), AY + R * math.sin(math.radians(a)))
    for key, _, base, _ in side:
        group = [k for k, _, b, _ in side if b == base]
        bx, by = pos[base]
        x, y = bx + 280, by + (group.index(key) - (len(group) - 1) / 2) * 74
        # move right until it no longer sits on another ellipse
        while any(abs(x - px) < 2 * RX + 12 and abs(y - py) < 2 * RY + 8 for px, py in pos.values()):
            x += 40
        pos[key] = (x, y)

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    left, right = min(xs) - RX - 30, max(xs) + RX + 30
    top, bottom = min(ys) - RY - 50, max(ys) + RY + 25
    W, H = right + 30, bottom + 30

    out.append(
        f'<rect x="{left:.0f}" y="{top:.0f}" width="{right - left:.0f}" height="{bottom - top:.0f}" '
        f'fill="{BOX}" stroke="{STROKE}" stroke-width="1.5"/>'
    )
    text((left + right) / 2, top + 22, title, 16, "bold")

    def edge(cx, cy, tx, ty):
        dx, dy = tx - cx, ty - cy
        t = 1 / math.sqrt((dx / RX) ** 2 + (dy / RY) ** 2)
        return cx + dx * t, cy + dy * t

    # association lines (drawn first, under the ellipses)
    sx, sy = AX + 22, AY - 12
    for key, _ in items:
        ex, ey = edge(*pos[key], sx, sy)
        out.append(f'<line x1="{sx}" y1="{sy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="#333" stroke-width="1.3"/>')

    # include / extend
    for key, _, base, kind in side:
        src, dst = (base, key) if kind == "include" else (key, base)
        (x1, y1), (x2, y2) = edge(*pos[src], *pos[dst]), edge(*pos[dst], *pos[src])
        out.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#333" stroke-width="1.3" '
            f'stroke-dasharray="6 4" marker-end="url(#open)"/>'
        )
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        out.append(f'<rect x="{mx - 36:.1f}" y="{my - 22:.1f}" width="72" height="16" fill="{BOX}"/>')
        text(mx, my - 14, f"«{kind}»", 12)

    for key, label in items + [(k, lab) for k, lab, _, _ in side]:
        x, y = pos[key]
        out.append(
            f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{RX}" ry="{RY}" fill="{FILL}" stroke="{STROKE}" stroke-width="1.5"/>'
        )
        text(x, y, label, 13)

    # actor
    s = 'stroke="#222" stroke-width="2" fill="none"'
    out.append(f'<circle cx="{AX}" cy="{AY - 38}" r="11" fill="{FILL}" stroke="#222" stroke-width="2"/>')
    out.append(f'<line x1="{AX}" y1="{AY - 27}" x2="{AX}" y2="{AY + 8}" {s}/>')
    out.append(f'<line x1="{AX - 20}" y1="{AY - 14}" x2="{AX + 20}" y2="{AY - 14}" {s}/>')
    out.append(f'<line x1="{AX}" y1="{AY + 8}" x2="{AX - 16}" y2="{AY + 34}" {s}/>')
    out.append(f'<line x1="{AX}" y1="{AY + 8}" x2="{AX + 16}" y2="{AY + 34}" {s}/>')
    text(AX, AY + 52, actor_name, 15, "bold")

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}" '
        'font-family="Arial, sans-serif"><defs><marker id="open" markerWidth="12" markerHeight="12" refX="10" '
        'refY="6" orient="auto"><path d="M0,0 L10,6 L0,12" fill="none" stroke="#333" stroke-width="1.5"/></marker>'
        f'</defs><rect width="{W:.0f}" height="{H:.0f}" fill="#fff"/>' + "".join(out) + "</svg>"
    )
    (OUT / filename).write_text(svg, encoding="utf-8")


TITLE = "AI сургалтын туслах систем"

draw("2.1-usecase-student.svg", TITLE, "Оюутан", [
    ("reg", "Бүртгүүлэх\n(байгууллага сонгох)"),
    ("login", "Нэвтрэх"),
    ("join", "Хичээлд нэгдэх\n(кодоор)"),
    ("topic", "Сэдэв, материал\nүзэх"),                 # * topics (M5)
    ("sum", "Хураангуй, нэр\nтомьёо үзэх"),             # * approved drafts (M4)
    ("faq", "FAQ үзэх"),
    ("ask", "Асуулт асуух"),
    ("quiz", "Сорил өгөх"),                             # * M5
    ("flash", "Флэшкарт давтах"),                       # * M5
    ("prog", "Ахицаа харах"),                           # * M5
    ("lab", "Лаборатори,\nбие даалт илгээх"),               # M6g
    ("hist", "Ярианы түүх харах"),
], [
    ("route", "Хариултыг\nчиглүүлэх", "ask", "include"),
    ("cite", "Ишлэлийн PDF\nхуудас нээх", "ask", "extend"),
    ("grade", "Хариуг шалгаж\nоноо авах", "quiz", "include"),
    ("labgrade", "Багшийн оноо,\nсанал харах", "lab", "extend"),
])

draw("2.2-usecase-teacher.svg", TITLE, "Багш", [
    ("reg", "Бүртгүүлэх\n(байгууллага сонгох)"),
    ("login", "Нэвтрэх"),
    ("course", "Хичээл үүсгэх,\nзасах"),
    ("topic", "Сэдэв зохион\nбайгуулах"),               # * M5
    ("upload", "Ном, лекц, лаб\nоруулах (7 хоногоор)"),
    ("review", "Ноорог хянаж\nбатлах"),                 # * M4
    ("faq", "FAQ импортлох,\nзасах"),
    ("try", "AI туслахыг\nтурших"),
    ("search", "Туршилтын\nхайлт хийх"),
    ("stud", "Оюутан удирдах"),
    ("anal", "Асуултын анализ\nхарах"),                 # * M6
    ("sprog", "Оюутны ахиц\nхарах"),                    # * M5/M6
    ("lab", "Лаборатори, бие даалт\nхүлээн авах, дүгнэх"),  # M6g
], [
    ("gen", "AI ноорог үүсгэх\n(хураангуй, сорил)", "upload", "extend"),   # * M4
    ("edit", "Ноорог засах", "review", "extend"),                          # * M4
    ("code", "Нэгдэх код\nшинэчлэх", "stud", "extend"),
    ("deadline", "Эцсийн хугацаа\nтавих", "lab", "extend"),
    ("aicheck", "AI дүгнэлт\nхарах", "lab", "include"),
])

draw("2.3-usecase-admin.svg", TITLE, "Админ", [
    ("login", "Нэвтрэх"),
    ("users", "Хэрэглэгч\nудирдах"),                    # * M6
    ("orgs", "Байгууллагын\nжагсаалт удирдах"),
    ("courses", "Бүх хичээлийг\nудирдах"),
    ("usage", "AI ашиглалт\nхарах"),                    # * M6
    ("settings", "Системийн\nтохиргоо"),                # * M6
], [
    ("role", "Эрх\nөөрчлөх", "users", "include"),
    ("block", "Хэрэглэгч\nидэвхгүй болгох", "users", "extend"),
    ("cost", "LLM дуудлага,\nтокен харах", "usage", "include"),
])


def draw_combined(filename, title):
    """One diagram for all actors. «Бүртгүүлэх» / «Нэвтрэх» belong to the general actor «Хэрэглэгч» at the top;
    Оюутан, Багш, Админ inherit from it (generalization), so no line has to cross the use-case columns.
    Actor lines end on the outer side of each ellipse, so they never cross another ellipse."""
    from svgkit import Svg

    sv = Svg()
    rx, ry, step = 122, 31, 69
    LX, RXc = 345, 660
    left, right = 205, 800
    top = 175
    student = [
        "Хичээлд нэгдэх\n(кодоор)", "Материал, хураангуй\nүзэх", "FAQ үзэх", "Асуулт асуух\n(AI чатбот)",
        "Сорил өгөх", "Флэшкарт давтах", "Ахицаа харах", "Лаб, бие даалт\nилгээх",
    ]
    teacher = [
        "Хичээл, сэдэв\nүүсгэх", "Материал оруулах\n(7 хоногоор)", "AI ноорог\nхянаж батлах",
        "FAQ импортлох,\nзасах", "AI туслахыг\nтурших", "Оюутан удирдах", "Анализ, ахиц\nхарах",
        "Лаб, бие даалт\nдүгнэх",
    ]
    admin = ["Хэрэглэгч, эрх\nудирдах", "Байгууллага\nудирдах", "AI ашиглалт\nхарах", "Системийн\nтохиргоо"]

    y_shared = top + 70
    y0 = y_shared + step + 20
    pos = {}
    for i, lab in enumerate(student):
        pos[("s", i)] = (LX, y0 + i * step, lab)
    for i, lab in enumerate(teacher):
        pos[("t", i)] = (RXc, y0 + i * step, lab)
    a0 = y0 + len(teacher) * step + 20
    for i, lab in enumerate(admin):
        pos[("a", i)] = (RXc, a0 + i * step, lab)
    pos[("reg",)] = (LX, y_shared, "Бүртгүүлэх\n(байгууллага сонгох)")
    pos[("login",)] = (RXc, y_shared, "Нэвтрэх")

    bottom = a0 + (len(admin) - 1) * step + ry + 62
    sv.rect(left, top, right - left, bottom - top, BOX, STROKE, r=0, sw=1.8)
    sv.text((left + right) / 2, bottom - 30, title, 21, "bold")

    def actor(ax, ay, name, label_above=False):
        st = 'stroke="#222" stroke-width="2.2" fill="none"'
        sv.add(f'<circle cx="{ax}" cy="{ay - 40}" r="12" fill="{FILL}" stroke="#222" stroke-width="2.2"/>')
        sv.add(f'<line x1="{ax}" y1="{ay - 28}" x2="{ax}" y2="{ay + 8}" {st}/>')
        sv.add(f'<line x1="{ax - 21}" y1="{ay - 15}" x2="{ax + 21}" y2="{ay - 15}" {st}/>')
        sv.add(f'<line x1="{ax}" y1="{ay + 8}" x2="{ax - 17}" y2="{ay + 36}" {st}/>')
        sv.add(f'<line x1="{ax}" y1="{ay + 8}" x2="{ax + 17}" y2="{ay + 36}" {st}/>')
        sv.text(ax, ay - 68 if label_above else ay + 58, name, 20, "bold")

    UX, UY = (LX + RXc) / 2, 95
    SX, SY = 95, (y0 + pos[("s", len(student) - 1)][1]) / 2
    TX, TY = 885, (y0 + pos[("t", len(teacher) - 1)][1]) / 2
    AX, AY = 945, (a0 + pos[("a", len(admin) - 1)][1]) / 2

    def outer(key, side):
        x, y, _ = pos[key]
        return (x - rx, y) if side == "l" else (x + rx, y)

    # association lines: actor hand → outer side of the ellipse
    for i in range(len(student)):
        sv.line((SX + 22, SY - 15), outer(("s", i), "l"), sw=1.3)
    for i in range(len(teacher)):
        sv.line((TX - 22, TY - 15), outer(("t", i), "r"), sw=1.3)
    for i in range(len(admin)):
        sv.line((AX - 22, AY - 15), outer(("a", i), "r"), sw=1.3)
    for key in (("reg",), ("login",)):
        x, y, _ = pos[key]
        sv.line((UX + (-8 if x < UX else 8), UY + 36), (x + (rx * 0.55 if x < UX else -rx * 0.55), y - ry * 0.84), sw=1.3)

    # generalization: Оюутан, Багш, Админ → Хэрэглэгч (one hollow triangle per side)
    gy = UY - 15
    sv.line((SX, SY - 52), (SX, gy), (UX - 40, gy), sw=1.6)
    sv.line((TX, TY - 52), (TX, gy), sw=1.6)
    sv.line((AX, AY - 52), (AX, gy), (UX + 40, gy), sw=1.6)
    for tip, d in (((UX - 26, gy), 1), ((UX + 26, gy), -1)):
        x, y = tip
        sv.add(f'<polygon points="{x},{y} {x - d * 16},{y - 9} {x - d * 16},{y + 9}" fill="#fff" stroke="#222" stroke-width="1.6"/>')
    sv.line((UX - 40, gy), (UX - 42, gy), sw=1.6)

    for key, (x, y, lab) in pos.items():
        sv.add(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx}" ry="{ry}" fill="{FILL}" stroke="{STROKE}" stroke-width="1.6"/>')
        sv.text(x, y, lab, 18)

    actor(UX, UY, "Хэрэглэгч", label_above=True)
    actor(SX, SY, "Оюутан")
    actor(TX, TY, "Багш")
    actor(AX, AY, "Админ")
    sv.save(filename.removesuffix(".svg"), AX + 50, bottom + 25)


draw_combined("2.1-usecase.svg", TITLE)
print("ok")
