"""Draws the system architecture figure: users → frontend → backend (6 modules) → data and AI services.

Run:  python3 architecture.py && ./export.sh 3.1-architecture
"""

from svgkit import PALETTE, Svg

s = Svg()
TOP, H_ALL = 30, 540
XU, WU = 20, 150          # users
XF, WF = 225, 225         # frontend
XB, WB = 505, 370         # backend
XR, WR = 930, 265         # data / AI
NAVY = "#1F4E79"

# users
s.rect(XU, TOP, WU, H_ALL, "#F7FBFE", "#7FB0E0", r=14)
s.text(XU + WU / 2, TOP + 32, "Хэрэглэгч", 20, "bold", color=NAVY)
for i, u in enumerate(["Оюутан", "Багш", "Админ"]):
    y = TOP + 90 + i * 140
    s.rect(XU + 15, y, WU - 30, 70, "#FFFFFF", "#7FB0E0", r=10)
    s.text(XU + WU / 2, y + 35, u, 19)
    s.arrow((XU + WU - 15, y + 35), (XF, y + 35), color=NAVY, sw=1.8)
s.text(XU + WU / 2, TOP + H_ALL - 28, "Вэб хөтөч", 17, color=NAVY)

# frontend
fy, fh = TOP + 75, 400
s.rect(XF, fy, WF, fh, "#EAF3FC", "#4A90D9", r=14, sw=2)
s.text(XF + WF / 2, fy + 34, "Frontend", 22, "bold", color=NAVY)
s.text(XF + WF / 2, fy + 64, "Next.js · TypeScript", 16, color=NAVY)
s.rect(XF + 18, fy + 95, WF - 36, 270, "#FFFFFF", "#7FB0E0", r=10)
s.text(XF + WF / 2, fy + 230, "Оюутан, багш,\nадмины хуудсууд\n\n(чат, материал,\nсорил, анализ)", 18)
ay = fy + fh / 2
s.arrow((XF + WF, ay), (XB, ay), color=NAVY, sw=2.6)
s.text((XF + WF + XB) / 2, ay - 34, "REST\nSSE", 15, "bold", color=NAVY)

# backend
s.rect(XB, TOP, WB, H_ALL, "#F5F5F5", "#9A9A9A", r=14, sw=2)
s.text(XB + WB / 2, TOP + 34, "Backend", 22, "bold")
s.text(XB + WB / 2, TOP + 62, "FastAPI · Python", 16)
mods = [
    ("Нэвтрэлт, эрх (JWT)", "pink", "normal"),
    ("Хичээл, материал\nболовсруулах", "green", "normal"),
    ("AI чатбот\n(хайлт + чиглүүлэгч)", "orange", "bold"),
    ("AI ноорог, сорил,\nфлэшкарт", "teal", "normal"),
    ("Лаб, бие даалт, хуанли", "yellow", "normal"),
    ("Анализ, админ", "grey", "normal"),
]
for i, (lab, colour, w) in enumerate(mods):
    fill, stroke, _ = PALETTE[colour]
    y = TOP + 88 + i * 73
    s.rect(XB + 18, y, WB - 36, 62, fill, stroke, r=10)
    s.text(XB + WB / 2, y + 31, lab, 18, w)

# data and AI services
fill, stroke, tc = PALETTE["green"]
s.rect(XR, TOP, WR, 160, fill, stroke, r=14, sw=2)
cx = XR + WR / 2
s.add(f'<ellipse cx="{cx}" cy="{TOP + 42}" rx="62" ry="12" fill="#3E9B57" stroke="#2C7A44"/>')
s.add(f'<rect x="{cx - 62}" y="{TOP + 42}" width="124" height="56" fill="#3E9B57"/>')
s.add(f'<ellipse cx="{cx}" cy="{TOP + 98}" rx="62" ry="12" fill="#2C7A44"/>')
s.text(cx, TOP + 71, "PostgreSQL", 18, "bold", color="#FFFFFF")
s.text(cx, TOP + 135, "pgvector · pg_trgm", 17, "bold", color=tc)
right = [
    (TOP + 185, 84, "Файлын сан\n(хичээлийн материал)", "green", "normal", False),
    (TOP + 294, 96, "Google Gemini API\n(зөвхөн шинэ\nасуултад)", "teal", "bold", False),
    (TOP + 415, 84, "Embedding загвар\n(локал, MiniLM)", "grey", "normal", True),
]
for y, h, lab, colour, w, dash in right:
    fill, stroke, tc = PALETTE[colour]
    s.rect(XR, y, WR, h, "#FFFFFF" if dash else fill, stroke, r=14, sw=2, dash=dash)
    s.text(cx, y + h / 2, lab, 18, w, color=tc)
for y, colour in [(TOP + 80, "#22663A"), (TOP + 227, "#22663A"), (TOP + 342, "#1E5E52"), (TOP + 457, "#444")]:
    s.arrow((XB + WB, y), (XR, y), color=colour, sw=2.2)

s.save("3.1-architecture", XR + WR + 20, TOP + H_ALL + 30)
