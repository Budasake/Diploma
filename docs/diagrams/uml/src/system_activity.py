"""Overall activity diagram of the system (thesis 2.7, Visual Paradigm look): home → register / log in → role →
the main tasks of the student, teacher and admin. Wide: the thesis puts it on a landscape page.

The user picks ONE task at a time, so the tasks leave a decision node (guards) and meet in a merge node — not
fork / join bars, which would mean that all of them run in parallel. Every retry loop returns to a merge node.
Registering also logs the user in (backend/app/api/auth.py), so it joins the flow after the password check.

Run:  python3 system_activity.py && ./export.sh 2.7-system-activity
"""

from svgkit import Activity

s = Activity()
W, H = 1895, 1235
s.frame(W, H, "Системийн ерөнхий үйл ажиллагаа", 370)
lab, flow, wire = s.label, s.flow, s.wire

# ---- registration / login ------------------------------------------------------------
L, R = 175, 435
home = s.act(L, 150, "Нүүр хуудас нээх")
flow(s.initial(L, 82), home["t"])
d = s.dec(L, 240)
flow(home["b"], d["t"])
lab(L - 26, 222, "Бүртгэлтэй юу?", anchor="end")
login = s.act(R, 240, "Нэвтрэх хуудас\nнээх")
flow(d["r"], login["l"])
lab((d["r"][0] + login["l"][0]) / 2, 226, "[тийм]")
reg = s.act(L, 335, "Бүртгүүлэх хуудас\nнээх")
flow(d["b"], reg["t"])
lab(L + 10, 281, "[үгүй]", anchor="start")
m = s.dec(L, 412, 30)
flow(reg["b"], m["t"])
form = s.act(L, 490, "Эрх, байгууллага, нэр,\nи-мэйл, нууц үг оруулах", w=226, h=66)
flow(m["b"], form["t"])
d = s.dec(L, 590)
flow(form["b"], d["t"])
wire(d["l"], (36, 590), (36, 412))
flow((36, 412), m["l"])
lab(44, 614, "[и-мэйл\nдавхардсан]", anchor="start")
ok = s.act(L, 690, "Бүртгэл үүсгэж,\nнэвтрүүлэх")
flow(d["b"], ok["t"])
lab(L + 10, 640, "[давхардаагүй]", anchor="start")

m = s.dec(R, 335, 30)
flow(login["b"], m["t"])
cred = s.act(R, 415, "И-мэйл, нууц үг\nоруулах")
flow(m["b"], cred["t"])
d = s.dec(R, 510)
flow(cred["b"], d["t"])
wire(d["l"], (316, 510), (316, 335))
flow((316, 335), m["l"])
lab(410, 496, "[буруу]", anchor="end")
mr = s.dec(R, 690, 30)
flow(d["b"], mr["t"])
lab(R + 10, 600, "[нууц үг зөв]", anchor="start")
flow(ok["r"], mr["l"])
role = s.dec(R, 790, 46)
flow(mr["b"], role["t"])
lab(R, 832, "Хэрэглэгчийн эрх")

# ---- tasks per role ---------------------------------------------------------------------
TX, DX = 565, 665                    # trunk of the role decision, task decision of each role
A, B, C3, D4 = 965, 1205, 1445, 1685  # action columns
MX, EX = 1808, 1866                  # merge and final node of each role


def tasks(name, y, rows):
    """role guard → decision; returns a function that starts the row of one task."""
    if y == 790:
        flow(role["r"], (DX - 20, y))
    else:
        wire(role["r"], (TX, 790), (TX, y))
        flow((TX, y), (DX - 20, y))
    lab((TX + DX - 34) / 2, y - 13, name)
    d = s.dec(DX, y)
    lab(DX + 26, y - 4, "Хийх ажил", anchor="start") if y not in rows else None
    m = s.dec(MX, y)
    ups, downs = [r for r in rows if r < y], [r for r in rows if r > y]
    if ups:
        wire(d["t"], (DX, min(ups)))
    if downs:
        wire(d["b"], (DX, max(downs)))
    flow(m["r"], s.final(EX, y))
    return d, m


def enter(y, guard, d, to):
    """guarded flow from the task decision to the first node of the row."""
    x0 = DX if y != d["r"][1] else d["r"][0]
    flow((x0, y), to)
    lab(DX + 12 if y != d["r"][1] else d["r"][0] + 6, y - 13, guard, anchor="start")


def leave(node, ends):
    ends.append(node["r"][1])
    wire(node["r"], (MX, node["r"][1]))


def merge(m, ends):
    y = m["l"][1]
    up, dn = [e for e in ends if e < y], [e for e in ends if e > y]
    if up:
        flow((MX, min(up)), m["t"])
    if dn:
        flow((MX, max(dn)), m["b"])


def chain(y, guard, d, ends, *labels):
    prev = None
    for x, t in zip((A, B, C3, D4), labels):
        a = s.act(x, y, t)
        if prev:
            flow(prev["r"], a["l"])
        else:
            enter(y, guard, d, a["l"])
        prev = a
    leave(prev, ends)


# student
d, mg = tasks("[оюутан]", 285, [90, 200, 375, 460])
ends = []
m = s.dec(835, 90, 30)
enter(90, "[хичээлд нэгдэх]", d, m["l"])
a = s.act(A, 90, "Хичээлийн код\nоруулах")
flow(m["r"], a["l"])
c = s.dec(1110, 90)
flow(a["r"], c["l"])
j = s.act(1325, 90, "Хичээлд нэгдэх")
flow(c["r"], j["l"])
lab((c["r"][0] + j["l"][0]) / 2, 77, "[код зөв]")
wire(c["b"], (1110, 142), (835, 142))
flow((835, 142), m["b"])
lab(1120, 130, "[код буруу]", anchor="start")
leave(j, ends)

a = s.act(A, 200, "Асуулт асуух")
enter(200, "[асуулт асуух]", d, a["l"])
c = s.dec(1110, 200)
flow(a["r"], c["l"])
o = s.act(1325, 200, "Эх сурвалжтай\nхариулт харах")
flow(c["r"], o["l"])
lab((c["r"][0] + o["l"][0]) / 2, 187, "[олдсон]")
leave(o, ends)
o = s.act(1325, 285, "«Материалд олдсонгүй»\nхариу харах", w=220)
wire(c["b"], (1110, 285))
flow((1110, 285), o["l"])
lab(1120, 250, "[олдоогүй]", anchor="start")
flow(o["r"], mg["l"])
chain(375, "[сорил өгөх]", d, ends, "Сорил эхлүүлэх", "Асуултад\nхариулах", "Дүн, тайлбар\nхарах")
chain(460, "[ажил илгээх]", d, ends, "Лаб, бие даалт\nилгээх", "Багшийн дүнг\nхүлээх", "Дүн, санал\nхарах")
merge(mg, ends)

# teacher
d, mg = tasks("[багш]", 790, [580, 700, 870, 955])
ends = []
a = s.act(A, 580, "Материал оруулах")
enter(580, "[материал оруулах]", d, a["l"])
m = s.dec(1105, 580, 30)
flow(a["r"], m["l"])
b = s.act(1245, 580, "Материалыг\nболовсруулах")
flow(m["r"], b["l"])
c = s.dec(1385, 580)
flow(b["r"], c["l"])
o = s.act(1610, 580, "Нийтлэх эсвэл\nтовлох")
flow(c["r"], o["l"])
lab((c["r"][0] + o["l"][0]) / 2 - 8, 565, "[амжилттай]")
wire(c["b"], (1385, 632), (1105, 632))
flow((1105, 632), m["b"])
lab(1395, 620, "[амжилтгүй]", anchor="start")
leave(o, ends)

a = s.act(A, 700, "Хиймэл оюуны\nноорог үүсгэх")
enter(700, "[ноорог бэлтгэх]", d, a["l"])
b = s.act(1245, 700, "Ноорог хянах")
flow(a["r"], b["l"])
c = s.dec(1385, 700)
flow(b["r"], c["l"])
o = s.act(1610, 700, "Батлах")
flow(c["r"], o["l"])
lab((c["r"][0] + o["l"][0]) / 2, 687, "[зөв]")
leave(o, ends)
o = s.act(1610, 790, "Засах эсвэл\nтатгалзах")
wire(c["b"], (1385, 790))
flow((1385, 790), o["l"])
lab(1395, 752, "[буруу]", anchor="start")
flow(o["r"], mg["l"])
chain(870, "[FAQ оруулах]", d, ends, "FAQ файл\nимпортлох", "Асуулт, хариулт\nзасах")
chain(955, "[ажил дүгнэх]", d, ends, "Ирсэн ажил нээх", "Хиймэл оюуны\nүнэлгээ харах", "Оноо, санал\nбичиж буцаах")
merge(mg, ends)

# admin
d, mg = tasks("[админ]", 1115, [1050, 1115, 1180])
ends = []
a = s.act(A, 1045, "Хэрэглэгч, эрх\nудирдах", h=56)
wire((DX, 1050), (DX, 1045))
enter(1045, "[хэрэглэгч]", d, a["l"])
leave(a, ends)
a = s.act(A, 1115, "Байгууллага\nудирдах", h=56)
enter(1115, "[байгууллага]", d, a["l"])
flow(a["r"], mg["l"])
wire((DX, 1180), (DX, 1185))
a = s.act(A, 1185, "Хиймэл оюуны\nашиглалт харах", h=56)
enter(1185, "[ашиглалт]", d, a["l"])
b = s.act(B, 1185, "Өдрийн хязгаар\nтохируулах", h=56)
flow(a["r"], b["l"])
leave(b, ends)
merge(mg, ends)

s.save("2.7-system-activity", W, H)
