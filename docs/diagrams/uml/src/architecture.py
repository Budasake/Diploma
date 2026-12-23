"""Draws the system architecture figure: users → web interface → server (7 modules) → data layer, external AI service.
Three layers as in the text: 1 web interface, 2 server, 3 data. The embedding model runs inside the server process;
Gemini is the only external service (chat answers, drafts, review of hand-ins).

Run:  python3 architecture.py && ./export.sh 3.1-architecture
"""

from svgkit import Svg

s = Svg()
FILL, STROKE, INK, PANEL, SUB = "#87D3F3", "#1B3B57", "#1A1A1A", "#EEF7FC", "#1F4E79"
TOP, H = 56, 540
XU, WU = 20, 140          # users
XF, WF = 235, 215         # web interface
XB, WB = 530, 345         # server
XR, WR = 965, 270         # data / external


def panel(x, y, w, h, title, sub="", layer=""):
    s.rect(x, y, w, h, PANEL, STROKE, r=0, sw=1.8)
    s.text(x + w / 2, y + 24, title, 19, "bold", color=INK)
    if sub:
        s.text(x + w / 2, y + 49, sub, 16, color=SUB)
    if layer:
        s.text(x + w / 2, y - 18, layer, 16, "bold", color=SUB)


def box(x, y, w, h, t, size=17, weight="normal"):
    s.rect(x, y, w, h, FILL, STROKE, r=0, sw=1.5)
    s.text(x + w / 2, y + h / 2, t, size, weight, color=INK)


def link(a, b, label="", both=True):
    """request / response between two parts (arrow heads on both ends when the answer comes back)."""
    s.line(a, b, color=INK, sw=2)
    d = "r" if b[0] > a[0] else "l"
    s.head(b[0], b[1], d, INK, size=13)
    if both:
        s.head(a[0], a[1], "l" if d == "r" else "r", INK, size=13)
    if label:
        s.text((a[0] + b[0]) / 2, a[1] - 14 - 9 * label.count("\n"), label, 15, "bold", color=SUB)


# users
panel(XU, TOP, WU, H, "Хэрэглэгч", "веб хөтчөөр")
for i, u in enumerate(["Оюутан", "Багш", "Админ"]):
    box(XU + 14, TOP + 100 + i * 140, WU - 28, 70, u, 18)

# 1. web interface
panel(XF, TOP, WF, H, "Веб интерфейс", "Next.js · TypeScript", "1-р давхарга")
for i, t in enumerate(["Нэвтрэх, бүртгүүлэх", "Оюутны хуудсууд\n(чат, сорил,\nфлэшкарт, лаб)",
                       "Багшийн хуудсууд\n(материал, ноорог,\nанализ, дүгнэлт)", "Админы хуудсууд"]):
    y, h = [(TOP + 76, 62), (TOP + 156, 118), (TOP + 292, 118), (TOP + 428, 62)][i]
    box(XF + 14, y, WF - 28, h, t)

# 2. server
panel(XB, TOP, WB, H, "Сервер", "FastAPI · Python", "2-р давхарга")
mods = ["Нэвтрэлт, эрх (JWT)", "Хичээл, материал боловсруулах", "Хиймэл оюуны чатбот\n(хайлт + хариулт чиглүүлэгч)",
        "Хиймэл оюуны ноорог,\nсорил, флэшкарт", "Лаб, бие даалт, хуанли", "Анализ, админ", "Embedding загвар (MiniLM)"]
hs = [46, 46, 62, 62, 46, 46, 46]
y = TOP + 74
for t, h in zip(mods, hs):
    box(XB + 14, y, WB - 28, h, t)
    y += h + 17

# 3. data layer
panel(XR, TOP, WR, 330, "Өгөгдлийн давхарга", "Neon", "3-р давхарга")
cx, cy = XR + WR / 2, TOP + 90
s.add(f'<path d="M{cx - 105},{cy} V{cy + 78} A105,15 0 0 0 {cx + 105},{cy + 78} V{cy}" fill="{FILL}" stroke="{STROKE}" stroke-width="1.5"/>')
s.add(f'<ellipse cx="{cx}" cy="{cy}" rx="105" ry="15" fill="{FILL}" stroke="{STROKE}" stroke-width="1.5"/>')
s.text(cx, cy + 40, "PostgreSQL", 18, "bold", color=INK)
s.text(cx, cy + 64, "pgvector · pg_trgm", 16, color=INK)
box(XR + 30, TOP + 215, WR - 60, 88, "Файлын сан\n(Object Storage):\nхичээлийн файлууд")

# external service
yg = TOP + 400
panel(XR, yg, WR, H - 400, "Гадаад үйлчилгээ")
box(XR + 30, yg + 44, WR - 60, 82, "Google Gemini API\n(хариулт, ноорог,\nажлын үнэлгээ)", 16)

ym = TOP + H / 2
link((XU + WU, ym), (XF, ym), "HTTPS")
link((XF + WF, ym), (XB, ym), "REST\nSSE")
link((XB + WB, cy + 40), (cx - 105, cy + 40), "SQL")
link((XB + WB, TOP + 259), (XR + 30, TOP + 259), "S3 API")
link((XB + WB, yg + 85), (XR + 30, yg + 85), "HTTPS")

s.save("3.1-architecture", XR + WR + 20, TOP + H + 20)
