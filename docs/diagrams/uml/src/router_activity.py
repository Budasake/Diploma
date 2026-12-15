"""Draws the answer-router activity figure: a vertical chain of 4 checks, every «Тийм» leads right to an answer.

Run:  python3 router_activity.py && ./export.sh 3.8-router-activity
"""

from svgkit import LINE, PALETTE, Svg

s = Svg()
XD, HW, HH = 235, 200, 64          # decision centre x, half width, half height
XR, RW, RBH = 560, 320, 76          # result box left x, width, height
XM = XR + RW + 50                   # merge line x
BLUE = ("#BFE3F7", "#1F5F8B")


def diamond(cx, cy, label):
    pts = [(cx, cy - HH), (cx + HW, cy), (cx, cy + HH), (cx - HW, cy)]
    s.add('<polygon points="' + " ".join(f"{a},{b}" for a, b in pts) +
          f'" fill="{BLUE[0]}" stroke="{BLUE[1]}" stroke-width="1.8"/>')
    s.text(cx, cy, label, 19)


def result(cy, label, colour):
    fill, stroke, _ = PALETTE[colour]
    s.rect(XR, cy - RBH / 2, RW, RBH, fill, stroke, r=12, sw=1.8)
    s.text(XR + RW / 2, cy, label, 19)
    s.line((XR + RW, cy), (XM, cy))


# start → question
y = 34
s.add(f'<circle cx="{XD}" cy="{y}" r="13" fill="#111"/>')
qy = 115
s.arrow((XD, y + 13), (XD, qy - 30))
s.rect(XD - 130, qy - 30, 260, 60, BLUE[0], BLUE[1], r=12)
s.text(XD, qy, "Оюутны асуулт", 20, "bold")

steps = [
    ("Алхам 1: Мэндчилгээ, эсвэл\nбатлагдсан агуулга уу?", "Бэлэн хариулт", "green"),
    ("Алхам 2: FAQ-д төстэй\nасуулт бий юу?", "Багшийн FAQ хариулт", "green"),
    ("Алхам 3: Кэшэд төстэй\nасуулт бий юу?", "Хадгалсан хариулт", "green"),
    ("Алхам 4: Материалд\nхамааралтай юу?", "Алхам 5: Gemini хариулна\n(ишлэлтэй, кэшэд хадгална)", "purple"),
]
prev = qy + 30
STEP = 175
for i, (q, ans, colour) in enumerate(steps):
    cy = 260 + i * STEP
    s.arrow((XD, prev), (XD, cy - HH))
    if i:
        s.text(XD + 14, cy - HH - 30, "Үгүй", 18, "bold", anchor="start", color="#8A4512")
    diamond(cx=XD, cy=cy, label=q)
    s.arrow((XD + HW, cy), (XR, cy))
    s.text((XD + HW + XR) / 2, cy - 16, "Тийм", 18, "bold", color="#22663A")
    result(cy, ans, colour)
    prev = cy + HH

# last «Үгүй» → not found
ny = prev + 110
s.arrow((XD, prev), (XD, ny - RBH / 2))
s.text(XD + 14, prev + 32, "Үгүй", 18, "bold", anchor="start", color="#8A4512")
fill, stroke, _ = PALETTE["orange"]
s.rect(XD - 170, ny - RBH / 2, 340, RBH, fill, stroke, r=12, sw=1.8)
s.text(XD, ny, "«Материалд олдсонгүй»\nгэж хариулна", 19)
s.line((XD + 170, ny), (XM, ny))

# merge line → end
first = 260
end = ny + 85
s.line((XM, first), (XM, end - 24))
s.head(XM, end - 20, "d")
s.add(f'<circle cx="{XM}" cy="{end}" r="17" fill="none" stroke="#111" stroke-width="2.2"/>')
s.add(f'<circle cx="{XM}" cy="{end}" r="11" fill="#111"/>')
s.text(XM - 28, end, "Хариултыг\nхэрэглэгчид илгээх", 17, anchor="end", color="#333")

s.save("3.8-router-activity", XM + 40, end + 50)
