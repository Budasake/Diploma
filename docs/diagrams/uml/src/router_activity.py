"""Activity diagram of the answer router (thesis figure in 3.6), same plain Visual Paradigm look as
2.7-system-activity: one fill colour, small decision diamonds, guards in [brackets], one merge, one end.

Run:  python3 router_activity.py && ./export.sh 3.8-router-activity
"""

from svgkit import Svg

s = Svg()
FILL, STROKE, INK = "#86D3F4", "#1B3B57", "#1B1B1B"
FS = 17
W, H = 1010, 1190
X, OX, BUS = 330, 770, 960          # main column, answer column, right-hand bus


def act(x, y, label, w=300, h=60):
    s.rect(x - w / 2, y - h / 2, w, h, FILL, STROKE, r=16, sw=1.8)
    s.text(x, y, label, FS)
    return {"t": (x, y - h / 2), "b": (x, y + h / 2), "l": (x - w / 2, y), "r": (x + w / 2, y)}


def dec(x, y, w=40, h=40):
    pts = [(x, y - h / 2), (x + w / 2, y), (x, y + h / 2), (x - w / 2, y)]
    s.add('<polygon points="' + " ".join(f"{a},{b}" for a, b in pts) +
          f'" fill="{FILL}" stroke="{STROKE}" stroke-width="1.8"/>')
    return {"t": pts[0], "r": pts[1], "b": pts[2], "l": pts[3]}


def label(x, y, t, anchor="middle", size=15):
    s.text(x, y, t, size, anchor=anchor, color=INK)


def arr(*pts):
    s.arrow(*pts, color=INK, sw=1.6, filled=False)


def line(*pts):
    s.line(*pts, color=INK, sw=1.6)


# frame with the «act» tab
s.rect(8, 8, W - 16, H - 16, "none", "#555", r=0, sw=1.4)
s.add('<polygon points="8,8 330,8 330,30 318,42 8,42" fill="#fff" stroke="#555" stroke-width="1.4"/>')
s.text(18, 25, "act", 16, "bold", anchor="start")
s.text(56, 25, "[Хариулт чиглүүлэгч]", 16, anchor="start")

# start
s.add(f'<circle cx="{X}" cy="80" r="12" fill="{INK}"/>')
recv = act(X, 150, "Оюутны асуулт хүлээн авах")
arr((X, 92), recv["t"])

# decisions with an answer on the right
steps = [
    (250, "[мэндчилгээ, батлагдсан агуулга]", "Бэлэн хариулт өгөх", None),
    (430, "[FAQ-тай төстэй ≥ 0.75]", "Багшийн FAQ хариулт өгөх", "Асуултын вектор тооцох"),
    (580, "[кэштэй төстэй ≥ 0.92]", "Хадгалсан хариулт өгөх", None),
    (760, "[материалд хамааралгүй]", "«Материалд олдсонгүй»", "Hybrid хайлт хийх"),
]
prev = recv["b"]
for y, guard, answer, before in steps:
    if before:
        a = act(X, y - 85, before)
        arr(prev, a["t"])
        if prev != recv["b"]:
            label(X + 12, (prev[1] + a["t"][1]) / 2 + 5, "[үгүй]", anchor="start")
        prev = a["b"]
    d = dec(X, y)
    arr(prev, d["t"])
    if prev[1] < y - 60 and not before and prev != recv["b"]:
        label(X + 12, (prev[1] + d["t"][1]) / 2 + 5, "[үгүй]", anchor="start")
    o = act(OX, y, answer, w=280)
    arr(d["r"], o["l"])
    label((d["r"][0] + o["l"][0]) / 2, y - 10, guard)
    line(o["r"], (BUS, y))
    prev = d["b"]

# the only step that calls the AI
gem = act(X, 875, "Gemini-ээр хариулт үүсгэх")
arr(prev, gem["t"])
label(X + 12, (prev[1] + gem["t"][1]) / 2 + 5, "[хамааралтай]", anchor="start")
cite = act(X, 975, "Ишлэл үүсгэж, кэшэд хадгалах")
arr(gem["b"], cite["t"])

# merge, send, end
m = dec(X, 1065)
arr(cite["b"], m["t"])
line((BUS, steps[0][0]), (BUS, 1065))
arr((BUS, 1065), m["r"])
send = act(OX, 1130, "Хариултыг илгээх", w=280, h=50)
line(m["b"], (X, 1130))
arr((X, 1130), send["l"])
ex = send["r"][0] + 50
arr(send["r"], (ex - 13, 1130))
s.add(f'<circle cx="{ex}" cy="1130" r="13" fill="#fff" stroke="{INK}" stroke-width="2"/>')
s.add(f'<circle cx="{ex}" cy="1130" r="7.5" fill="{INK}"/>')

s.save("3.8-router-activity", W, H)
