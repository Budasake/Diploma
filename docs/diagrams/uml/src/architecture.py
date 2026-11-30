"""Draws Зураг 3.1: Системийн архитектур (whole project concept, M0–M8).

Run:  python3 architecture.py   → writes ../3.1-architecture.svg
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "3.1-architecture.svg"
o = []


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size=14, weight="normal", color="#222"):
    lines = s.split("\n")
    y0 = y - (len(lines) - 1) * (size + 3) / 2
    for i, line in enumerate(lines):
        o.append(
            f'<text x="{x}" y="{y0 + i * (size + 3) + size * 0.35:.1f}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="middle">{esc(line)}</text>'
        )


def box(x, y, w, h, fill, stroke, label="", size=14, weight="normal", dash=False, r=8, color="#222"):
    d = ' stroke-dasharray="6 4"' if dash else ""
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"{d}/>')
    if label:
        text(x + w / 2, y + h / 2, label, size, weight, color)


def arrow(x1, y1, x2, y2, color="#444", width=1.6):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" marker-end="url(#a{color[1:]})"/>')


ROW0, STEP, RH = 125, 66, 52
ROWS = [  # router, service, colours
    ("auth.py", "security.py\nArgon2 · JWT", "#FDE2E4", "#E07A86"),
    ("courses.py · topics.py", "Эрх шалгах\ncan_manage()", "#FFF4CC", "#D9B23C"),
    ("materials.py", "IngestPipeline\nунших · хэсэглэх", "#DFF3E3", "#3E9B57"),
    ("drafts.py (хяналт)", "DraftGenerator\nнэг удаагийн ноорог", "#E6F4F1", "#2E8B7A"),
    ("faq.py", "FAQ parser\n(DOCX)", "#E3F0FB", "#4A90D9"),
    ("chat.py (SSE)", "AnswerRouter\nхариулт чиглүүлэгч", "#FDE7D6", "#E08A4A"),
    ("search.py", "Retrieval\nhybrid хайлт", "#EFE7FB", "#9B7BD8"),
    ("learning.py", "Learning service\nсорил · Leitner · ахиц", "#FCE4F1", "#C9559A"),
    ("analytics.py · admin.py", "Analytics\nroute · токен статистик", "#EAEAEA", "#888888"),
]
N = len(ROWS)
PANEL_BOTTOM = ROW0 + STEP * N + 2 * 60 + 20
H = PANEL_BOTTOM + 40
W = 1520

# FRONTEND
box(20, 60, 270, PANEL_BOTTOM - 40, "#EAF3FC", "#4A90D9", r=14)
text(155, 92, "FRONTEND", 17, "bold", "#1F4E79")
text(155, 116, "(Next.js 16 · TypeScript)", 13, color="#1F4E79")
fe = ["Вэб хөтөч", "Хуудсууд\nReact Server Components", "Оюутан: чат, сорил,\nфлэшкарт, ахиц",
      "Багш: материал, ноорог\nхянах, FAQ, анализ", "Админ: хэрэглэгч,\nAI ашиглалт", "proxy.ts\nнэвтрээгүй бол /login",
      "/api/* rewrite\n(нэг origin, CORS-гүй)", "JWT httpOnly cookie"]
fy = 150
for i, label in enumerate(fe):
    box(45, fy, 220, 62, "#FFFFFF", "#7FB0E0", label, 13, dash=(i == len(fe) - 1))
    fy += 80
arrow(155, 212, 155, 228)

# BACKEND
box(330, 30, 850, PANEL_BOTTOM - 10, "#F5F5F5", "#9A9A9A", r=14)
text(755, 58, "BACKEND (FastAPI · Python 3.12)", 17, "bold")
mid = ROW0 + STEP * (N - 1) / 2 + RH / 2
box(352, mid - 50, 150, 100, "#FFFFFF", "#888", "Auth dependency\nJWT шалгах\n(deps.py)", 13)
box(530, mid - 150, 160, 300, "#D9C8F5", "#7B4FD0", "", r=10)
text(610, mid - 110, "REST API", 16, "bold", "#4B2A8A")
text(610, mid + 15, "/auth  /courses\n/topics  /materials\n/drafts  /faq\n/chat (SSE)  /search\n/quiz  /flashcards\n/progress\n/analytics  /admin", 12, color="#4B2A8A")
box(715, 80, 215, PANEL_BOTTOM - 70, "#EBEBEB", "#BBBBBB", r=10)
text(822, 102, "Routers", 15, "bold")
box(950, 80, 210, PANEL_BOTTOM - 70, "#EBEBEB", "#BBBBBB", r=10)
text(1055, 102, "Services", 15, "bold")
for i, (r_, sv, f, s) in enumerate(ROWS):
    y = ROW0 + STEP * i
    box(727, y, 191, RH, f, s, r_, 13)
    box(962, y, 186, RH, f, s, sv, 12, weight="bold" if "Answer" in sv else "normal")
    arrow(918, y + RH / 2, 960, y + RH / 2)
    arrow(690, mid, 725, y + RH / 2, "#7B4FD0", 1.1)
ly = ROW0 + STEP * N
box(962, ly, 186, 48, "#E6F4F1", "#2E8B7A", "LLM client (Gemini)", 13)
box(962, ly + 60, 186, 48, "#FFFFFF", "#888", "Embeddings\nMiniLM (локал)", 12, dash=True)
# AnswerRouter and DraftGenerator use the LLM client: a line down the right edge of the services column
ar_y = ROW0 + STEP * 5 + RH / 2
dg_y = ROW0 + STEP * 3 + RH / 2
o.append(f'<polyline points="1148,{dg_y} 1166,{dg_y} 1166,{ly + 24} 1150,{ly + 24}" fill="none" stroke="#2E8B7A" stroke-width="1.4" marker-end="url(#a2E8B7A)"/>')
o.append(f'<line x1="1148" y1="{ar_y}" x2="1166" y2="{ar_y}" stroke="#2E8B7A" stroke-width="1.4"/>')
arrow(502, mid, 528, mid)
arrow(290, mid, 350, mid, "#1F4E79", 2.2)

# DATA
dy0 = 150
box(1220, dy0, 280, 400, "#E6F4E9", "#3E9B57", r=14)
text(1360, dy0 + 28, "Өгөгдөл хадгалалт", 16, "bold", "#22663A")
o.append(f'<ellipse cx="1360" cy="{dy0 + 72}" rx="70" ry="14" fill="#3E9B57" stroke="#2C7A44"/>')
o.append(f'<rect x="1290" y="{dy0 + 72}" width="140" height="70" fill="#3E9B57"/>')
o.append(f'<ellipse cx="1360" cy="{dy0 + 142}" rx="70" ry="14" fill="#2C7A44"/>')
text(1360, dy0 + 103, "PostgreSQL 17", 15, "bold", "#FFFFFF")
text(1360, dy0 + 182, "pgvector · pg_trgm", 13, "bold", "#22663A")
text(1360, dy0 + 262, "users · courses · topics\nmaterials · chunks · faq_items\nsummaries · glossary_terms\nquiz_questions · quiz_attempts\nflashcard_reviews · messages\nanswer_cache · settings", 12, color="#22663A")
box(1270, dy0 + 345, 180, 40, "#FFFFFF", "#3E9B57", "Файлын сан (uploads)", 13)
arrow(1180, dy0 + 160, 1218, dy0 + 160, "#22663A", 2.2)

gy = ly - 10
box(1220, gy, 280, 75, "#E6F4F1", "#2E8B7A", "Google Gemini API\ngemini-3.5-flash", 14, "bold", color="#1E5E52")
o.append(f'<line x1="1180" y1="{ly + 24}" x2="1218" y2="{ly + 24}" stroke="#2E8B7A" stroke-width="2" marker-end="url(#a2E8B7A)"/>')
o.append(f'<line x1="1148" y1="{ly + 24}" x2="1180" y2="{ly + 24}" stroke="#2E8B7A" stroke-width="2"/>')
text(1360, gy + 98, "Зөвхөн шинэ асуулт болон\nнэг удаагийн ноорогт дуудна", 12, color="#1E5E52")

colors = {"#444", "#7B4FD0", "#1F4E79", "#22663A", "#2E8B7A"}
defs = "".join(
    f'<marker id="a{c[1:]}" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto">'
    f'<path d="M0,0 L9,5 L0,10 z" fill="{c}"/></marker>'
    for c in colors
)
OUT.write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif">'
    f'<defs>{defs}</defs><rect width="{W}" height="{H}" fill="#fff"/>' + "".join(o) + "</svg>",
    encoding="utf-8",
)
print("ok")
