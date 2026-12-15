"""Draws the deployment figure (UML nodes as 3D boxes): browser → Vercel → Hugging Face Space → Neon, Gemini.

Run:  python3 deployment.py && ./export.sh 3.10-deployment
"""

from svgkit import PALETTE, Svg

s = Svg()
NW, NH, D = 290, 170, 16           # node width, height, 3D depth
COL = [30, 30 + NW + 80, 30 + 2 * (NW + 80)]
ROW = [40, 40 + NH + 120]
nodes = {}


def node(key, col, row, stereo, title, items, colour):
    fill, stroke, tc = PALETTE[colour]
    x, y = COL[col], ROW[row]
    # 3D sides
    s.add(f'<polygon points="{x},{y} {x + D},{y - D} {x + NW + D},{y - D} {x + NW},{y}" '
          f'fill="{stroke}" fill-opacity="0.35" stroke="{stroke}" stroke-width="1.6"/>')
    s.add(f'<polygon points="{x + NW},{y} {x + NW + D},{y - D} {x + NW + D},{y + NH - D} {x + NW},{y + NH}" '
          f'fill="{stroke}" fill-opacity="0.5" stroke="{stroke}" stroke-width="1.6"/>')
    s.rect(x, y, NW, NH, fill, stroke, r=0, sw=1.8)
    s.text(x + NW / 2, y + 22, f"«{stereo}»", 15, color="#444", style="italic")
    s.text(x + NW / 2, y + 48, title, 20, "bold", color=tc)
    for i, it in enumerate(items):
        iy = y + 74 + i * 44
        s.rect(x + 18, iy, NW - 36, 36, "#FFFFFF", stroke, r=4, sw=1.2)
        s.text(x + NW / 2, iy + 18, it, 17)
    nodes[key] = (x, y)


node("pc", 0, 0, "device", "Хэрэглэгч", ["Вэб хөтөч"], "grey")
node("vercel", 1, 0, "cloud", "Vercel", ["Frontend: Next.js"], "blue")
node("hf", 2, 0, "Docker", "Hugging Face Space", ["Backend: FastAPI", "Embedding загвар"], "yellow")
node("neon", 1, 1, "cloud", "Neon", ["PostgreSQL + pgvector", "Object Storage (файл)"], "green")
node("gem", 2, 1, "external", "Google", ["Gemini API"], "teal")

ym = ROW[0] + NH / 2 + 6
s.arrow((COL[0] + NW + D, ym), (COL[1], ym))
s.text((COL[0] + NW + COL[1]) / 2 + 8, ym - 16, "HTTPS", 16, "bold")
s.arrow((COL[1] + NW + D, ym), (COL[2], ym))
s.text((COL[1] + NW + COL[2]) / 2 + 8, ym - 16, "HTTPS", 16, "bold")
# HF → Gemini (down)
gx = COL[2] + NW / 2 + 60
s.arrow((gx, ROW[0] + NH), (gx, ROW[1] - D))
s.text(gx + 10, (ROW[0] + NH + ROW[1]) / 2, "HTTPS +\nAPI түлхүүр", 16, anchor="start")
# HF → Neon (elbow: down, left, down)
hx = COL[2] + 40
my = ROW[0] + NH + 55
nx = COL[1] + NW / 2
s.arrow((hx, ROW[0] + NH), (hx, my), (nx, my), (nx, ROW[1] - D))
s.text((hx + nx) / 2, my - 16, "SQL (TLS), файл (S3)", 16)

s.save("3.10-deployment", COL[2] + NW + D + 30, ROW[1] + NH + 30)
