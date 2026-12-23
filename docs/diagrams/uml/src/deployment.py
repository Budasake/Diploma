"""Draws the deployment figure (UML 2 deployment diagram). Nodes are 3D boxes with «device» or
«executionEnvironment»; our programs on them are «artifact», ready services «component»; communication paths are plain lines (no arrow heads)
with the protocol as stereotype.

Run:  python3 deployment.py && ./export.sh 3.10-deployment
"""

from svgkit import Svg

s = Svg()
FILL, SIDE, INNER, STROKE, INK = "#CDEBFA", "#A5D8F0", "#EAF6FC", "#1B3B57", "#1A1A1A"
D = 16                            # 3D depth


def node(x, y, w, h, stereo, title, fill=FILL, d=D):
    s.add(f'<polygon points="{x},{y} {x + d},{y - d} {x + w + d},{y - d} {x + w},{y}" fill="{SIDE}" stroke="{STROKE}" stroke-width="1.6"/>')
    s.add(f'<polygon points="{x + w},{y} {x + w + d},{y - d} {x + w + d},{y + h - d} {x + w},{y + h}" fill="{SIDE}" '
          f'stroke="{STROKE}" stroke-width="1.6"/>')
    s.rect(x, y, w, h, fill, STROKE, r=0, sw=1.7)
    s.text(x + w / 2, y + 19, f"«{stereo}»", 15, color=INK)
    s.text(x + w / 2, y + 41, title, 19, "bold", color=INK)


def artifact(x, y, w, name, h=52):
    """box with «artifact» and the document icon in the corner."""
    s.rect(x, y, w, h, "#FFFFFF", STROKE, r=0, sw=1.4)
    s.text(x + w / 2 - 6, y + 16, "«artifact»", 13.5, color=INK)
    s.text(x + w / 2 - 6, y + 36, name, 17, color=INK)
    ix, iy = x + w - 21, y + 6
    s.add(f'<path d="M{ix},{iy} h9 l5,5 v13 h-14 z M{ix + 9},{iy} v5 h5" fill="#fff" stroke="{STROKE}" stroke-width="1.2"/>')


def component(x, y, w, name, h=56):
    """box with «component» and the component icon: a ready service that is not deployed by this project."""
    s.rect(x, y, w, h, "#FFFFFF", STROKE, r=0, sw=1.4)
    s.text(x + w / 2 - 6, y + 17, "«component»", 13.5, color=INK)
    s.text(x + w / 2 - 6, y + 38, name, 17, color=INK)
    ix, iy = x + w - 23, y + 7
    s.rect(ix + 3, iy, 13, 16, "#fff", STROKE, r=0, sw=1.2)
    for dy in (3, 9):
        s.rect(ix, iy + dy, 7, 4, "#fff", STROKE, r=0, sw=1.1)


def path(pts, label, x, y, anchor="middle"):
    s.line(*pts, color=INK, sw=2)
    s.text(x, y, label, 15.5, "bold", anchor=anchor, color=INK)


X1, X2, X3 = 24, 400, 790
Y1, Y2 = 40, 420
# user's device
node(X1, Y1 + 50, 260, 170, "device", "Хэрэглэгчийн төхөөрөмж")
node(X1 + 24, Y1 + 134, 196, 62, "executionEnvironment", "Веб хөтөч", INNER, 10)
# Vercel
node(X2, Y1 + 50, 270, 170, "executionEnvironment", "Vercel")
artifact(X2 + 24, Y1 + 134, 222, "Веб интерфейс (Next.js)")
# server
node(X3, Y1, 340, 290, "device", "Сервер")
node(X3 + 20, Y1 + 76, 290, 196, "executionEnvironment", "Docker контейнер", INNER, 10)
artifact(X3 + 40, Y1 + 138, 250, "Сервер програм (FastAPI)")
artifact(X3 + 40, Y1 + 202, 250, "Embedding загвар (MiniLM)")
# Neon
node(X2, Y2, 270, 210, "executionEnvironment", "Neon")
component(X2 + 24, Y2 + 66, 222, "PostgreSQL + pgvector")
component(X2 + 24, Y2 + 136, 222, "Object Storage (файл)")
# Google
node(X3 + 35, Y2 + 26, 270, 150, "executionEnvironment", "Google Cloud")
component(X3 + 59, Y2 + 96, 222, "Gemini API")

ym = Y1 + 128
path([(X1 + 260 + D, ym), (X2, ym)], "«HTTPS»", (X1 + 260 + D + X2) / 2, ym - 15)
path([(X2 + 270 + D, ym), (X3, ym)], "«HTTPS»", (X2 + 270 + D + X3) / 2, ym - 15)
gx = X3 + 230
path([(gx, Y1 + 290), (gx, Y2 + 26 - D)], "«HTTPS»", gx + 12, (Y1 + 290 + Y2 + 10) / 2, "start")
# the server uses the database (SQL) and the object storage (S3 API) of Neon
sx, my = X3 + 60, Y1 + 326
path([(sx, Y1 + 290), (sx, my), (X2 + 135, my), (X2 + 135, Y2 - D)], "«SQL / TLS», «S3 API / HTTPS»", X2 + 268, my - 15)

s.save("3.10-deployment", X3 + 340 + D + 20, Y2 + 230)
