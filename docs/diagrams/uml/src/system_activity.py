"""Overall activity diagram of the system (thesis 2.7, Visual Paradigm look): home → register / log in →
role → fork bars with the main flows of the student, teacher and admin. Wide: the thesis puts it on a
landscape page.

Run:  python3 system_activity.py && ./export.sh 2.7-system-activity
"""

from svgkit import Svg

s = Svg()
FILL, STROKE, INK = "#86D3F4", "#1B3B57", "#1B1B1B"
FS = 17
W, H = 1680, 1175


def act(x, y, label, w=196, h=62):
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


def start(x, y):
    s.add(f'<circle cx="{x}" cy="{y}" r="12" fill="{INK}"/>')
    return (x, y + 12)


def end(x, y):
    s.add(f'<circle cx="{x}" cy="{y}" r="13" fill="#fff" stroke="{INK}" stroke-width="2"/>')
    s.add(f'<circle cx="{x}" cy="{y}" r="7.5" fill="{INK}"/>')
    return (x - 13, y)


def bar(x, y1, y2):
    s.add(f'<rect x="{x - 7}" y="{y1}" width="14" height="{y2 - y1}" rx="4" fill="{INK}"/>')


def arr(*pts):
    s.arrow(*pts, color=INK, sw=1.6, filled=False)


def line(*pts):
    s.line(*pts, color=INK, sw=1.6)


# frame with the «act» tab
s.rect(8, 8, W - 16, H - 16, "none", "#555", r=0, sw=1.4)
s.add('<polygon points="8,8 300,8 300,30 288,42 8,42" fill="#fff" stroke="#555" stroke-width="1.4"/>')
s.text(18, 25, "act", 16, "bold", anchor="start")
s.text(56, 25, "[Үйл ажиллагааны диаграм]", 16, anchor="start")

# ---- registration / login ------------------------------------------------------------
L, R = 200, 470
st = start(L, 80)
home = act(L, 145, "Нүүр хуудас")
arr(st, home["t"])
d_reg = dec(L, 225)
arr(home["b"], d_reg["t"])
label(L - 28, 222, "Бүртгэлтэй эсэх", anchor="end")

login = act(R, 225, "Нэвтрэх")
arr(d_reg["r"], login["l"])
label((d_reg["r"][0] + login["l"][0]) / 2, 210, "Тийм")

reg = act(L, 320, "Бүртгүүлэх")
arr(d_reg["b"], reg["t"])
label(L + 10, 268, "Үгүй", anchor="start")
form = act(L, 415, "Эрх, байгууллага, нэр,\nи-мэйл, нууц үг оруулах", w=230, h=66)
arr(reg["b"], form["t"])
d_mail = dec(L, 510)
arr(form["b"], d_mail["t"])
label(L + 28, 507, "И-мэйл\nдавхардсан эсэх", anchor="start")
line(d_mail["l"], (50, 510), (50, 415))
arr((50, 415), form["l"])
label(56, 470, "Тийм", anchor="start")
ok = act(L, 610, "Амжилттай\nбүртгэгдлээ")
arr(d_mail["b"], ok["t"])
label(L + 10, 553, "Үгүй", anchor="start")
line(ok["r"], (360, 610), (360, 225))          # joins the arrow into «Нэвтрэх»

cred = act(R, 320, "И-мэйл, нууц үг\nоруулах")
arr(login["b"], cred["t"])
d_pw = dec(R, 410)
arr(cred["b"], d_pw["t"])
label(R - 28, 407, "Нууц үг\nзөв эсэх", anchor="end")
line(d_pw["r"], (590, 410), (590, 320))
arr((590, 320), cred["r"])
label(584, 368, "Үгүй", anchor="end")
d_role = dec(R, 560, 46, 46)
arr(d_pw["b"], d_role["t"])
label(R + 10, 485, "Тийм", anchor="start")
label(R + 26, 522, "Хэрэглэгчийн\nэрх", anchor="start")

# ---- fork bars per role ---------------------------------------------------------------
BX = 650
C = [800, 1030, 1260, 1490]      # action columns
EX = 1625                        # end column
JX = 1590                        # join bar of each role


def jn(y):
    return (JX - 7, y)

bars = {"Оюутан": (50, 495), "Багш": (520, 945), "Админ": (975, 1130)}
ENTRY = {"Оюутан": 160, "Багш": 732, "Админ": 1052}
for name, (y1, y2) in bars.items():
    bar(BX, y1, y2)
line(d_role["r"], (605, 560))
for name, (y1, y2) in bars.items():
    ym = ENTRY[name]
    arr((605, 560), (605, ym), (BX - 8, ym)) if ym != 560 else arr((605, 560), (BX - 8, 560))
    label(598, ym - 12, name, anchor="end")


def row(y, steps, end_at=EX):
    """steps: labels for consecutive columns; draws bar → steps → end and returns the boxes."""
    arr((BX + 7, y), (C[0] - 98, y))
    boxes = []
    for i, t in enumerate(steps):
        boxes.append(act(C[i], y, t))
        if i:
            arr(boxes[i - 1]["r"], boxes[i]["l"])
    if end_at:
        e = jn(y)
        arr(boxes[-1]["r"], e)
    return boxes


# student
b = row(90, ["Хичээлийн код\nоруулах"], end_at=None)
d = dec(C[1] - 60, 90)
arr(b[0]["r"], d["l"])
label(C[1] - 78, 62, "Код зөв эсэх", anchor="start")
j = act(C[2], 90, "Хичээлд нэгдэх")
arr(d["r"], j["l"])
label((d["r"][0] + j["l"][0]) / 2, 77, "Тийм")
arr(j["r"], jn(90))
line(d["b"], (C[1] - 60, 135), (C[0], 135))
arr((C[0], 135), b[0]["b"])
label(C[1] - 52, 127, "Үгүй", anchor="start")

b = row(195, ["Асуулт асуух"], end_at=None)
d = dec(C[1] - 60, 195)
arr(b[0]["r"], d["l"])
label(C[1] - 78, 167, "Материалд олдсон уу?", anchor="start")
ans = act(C[2], 195, "Эх сурвалжтай\nхариулт харах")
arr(d["r"], ans["l"])
label((d["r"][0] + ans["l"][0]) / 2, 182, "Тийм")
arr(ans["r"], jn(195))
nf = act(C[2], 275, "«Материалд олдсонгүй»\nхарах", w=230)
line(d["b"], (C[1] - 60, 275))
arr((C[1] - 60, 275), nf["l"])
label(C[1] - 52, 245, "Үгүй", anchor="start")
arr(nf["r"], jn(275))

row(365, ["Сорил эхлүүлэх", "Асуултад\nхариулах", "Дүн, тайлбар\nхарах"])
row(455, ["Лаб, бие даалт\nилгээх", "Багшийн дүнг\nхүлээх", "Дүн, санал\nхарах"])

# teacher
b = row(560, ["Материал оруулах"], end_at=None)
d = dec(C[1] - 60, 560)
arr(b[0]["r"], d["l"])
label(C[1] - 78, 516, "Боловсруулалт\nамжилттай юу?", anchor="start")
pub = act(C[2], 560, "Нийтлэх эсвэл\nтовлох")
arr(d["r"], pub["l"])
label((d["r"][0] + pub["l"][0]) / 2, 547, "Тийм")
arr(pub["r"], jn(560))
line(d["b"], (C[1] - 60, 605), (C[0], 605))
arr((C[0], 605), b[0]["b"])
label(C[1] - 52, 600, "Үгүй: дахин боловсруулах", anchor="start", size=14)

b = row(675, ["AI ноорог үүсгэх", "Ноорог хянах"], end_at=None)
d = dec(C[2] - 60, 675)
arr(b[1]["r"], d["l"])
label(C[2] - 78, 647, "Зөв эсэх", anchor="start")
ap = act(C[3] - 50, 675, "Батлах")
arr(d["r"], ap["l"])
label((d["r"][0] + ap["l"][0]) / 2, 662, "Тийм")
arr(ap["r"], jn(675))
rj = act(C[3] - 50, 755, "Засах эсвэл\nтатгалзах")
line(d["b"], (C[2] - 60, 755))
arr((C[2] - 60, 755), rj["l"])
label(C[2] - 52, 725, "Үгүй", anchor="start")
arr(rj["r"], jn(755))

row(840, ["FAQ файл\nимпортлох", "Асуулт, хариулт\nзасах"])
row(915, ["Ирсэн ажил нээх", "AI-ийн үнэлгээ\nхарах", "Оноо, санал\nбичиж буцаах"])

# admin
row(1010, ["Хэрэглэгч, эрх\nудирдах", "Байгууллага\nудирдах"])
row(1095, ["AI ашиглалт\nхарах", "Өдрийн хязгаар\nтохируулах"])

# one join bar and one final node per role
for y1, y2 in [(90, 455), (560, 915), (1010, 1095)]:
    bar(JX, y1 - 24, y2 + 24)
    ym = (y1 + y2) / 2
    arr((JX + 7, ym), end(1640, ym))

s.save("2.7-system-activity", W, H)
