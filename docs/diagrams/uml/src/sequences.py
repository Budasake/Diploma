"""Draws the two sequence diagrams of the thesis in the same look as the other figures:
3.4 «Асуултад хариулах дарааллын диаграм» and 3.6 «AI ноорог үүсгэж хянах дарааллын диаграм».

Run:  python3 sequences.py && ./export.sh 3.4-answer-sequence 3.6-draft-review-sequence
Ops: ("msg", from, to, text[, "reply"]), ("self", who, text), ("alt", guard), ("else", guard), ("end",),
     ("note", text)
"""

from svgkit import LINE, Svg

HEAD, STROKE = "#BFE3F7", "#1F5F8B"
FS, ROW = 18, 54


def draw(name, parts, ops, width, frame_left=None):
    s = Svg()
    xs = {k: x for k, (x, _, _) in parts.items()}
    top = 20
    # participant heads
    for k, (x, label, kind) in parts.items():
        if kind == "actor":
            st = 'stroke="#222" stroke-width="2.2" fill="none"'
            s.add(f'<circle cx="{x}" cy="{top + 12}" r="11" fill="{HEAD}" stroke="#222" stroke-width="2.2"/>')
            s.add(f'<line x1="{x}" y1="{top + 23}" x2="{x}" y2="{top + 50}" {st}/>')
            s.add(f'<line x1="{x - 18}" y1="{top + 33}" x2="{x + 18}" y2="{top + 33}" {st}/>')
            s.add(f'<line x1="{x}" y1="{top + 50}" x2="{x - 14}" y2="{top + 70}" {st}/>')
            s.add(f'<line x1="{x}" y1="{top + 50}" x2="{x + 14}" y2="{top + 70}" {st}/>')
            s.text(x, top + 90, label, 19, "bold")
        else:
            s.rect(x - 92, top + 18, 184, 56, HEAD, STROKE, r=6)
            s.text(x, top + 46, label, 19, "bold")
    y = top + 140
    frames = []          # stack of [y_top, guard rows]
    body = []            # drawn after lifelines

    def row(extra=0):
        nonlocal y
        y += ROW + extra

    for op in ops:
        kind = op[0]
        if kind == "msg":
            a, b, t = op[1], op[2], op[3]
            reply = len(op) > 4
            x1, x2 = xs[a], xs[b]
            body.append(("line", (x1, y), (x2, y), reply))
            body.append(("text", (x1 + x2) / 2, y - 13, t))
            row()
        elif kind == "self":
            a, t = op[1], op[2]
            x = xs[a]
            body.append(("self", x, y))
            body.append(("text_l", x + 44, y + 12, t))
            row(16)
        elif kind == "alt":
            frames.append([y - 26, [(y - 26, op[1])]])
            row(-6)
        elif kind == "else":
            frames[-1][1].append((y - 26, op[1]))
            row(-6)
        elif kind == "end":
            ytop, guards = frames.pop()
            body.append(("frame", ytop, y - 30, guards))
            row(-12)
        elif kind == "note":
            body.append(("note", y - 22, op[1]))
            row(10)

    bottom = y - 10
    # lifelines
    for k, x in xs.items():
        s.line((x, top + (100 if parts[k][2] == "actor" else 74)), (x, bottom), color=STROKE, sw=1.6, dash=True)
    fx1 = frame_left if frame_left is not None else min(xs.values()) + 120
    fx2 = width - 20
    for item in body:
        if item[0] == "frame":
            _, y1, y2, guards = item
            s.rect(fx1, y1, fx2 - fx1, y2 - y1, "none", STROKE, r=0, sw=1.5)
            s.add(f'<polygon points="{fx1},{y1} {fx1 + 58},{y1} {fx1 + 58},{y1 + 20} {fx1 + 48},{y1 + 30} {fx1},{y1 + 30}" '
                  f'fill="{HEAD}" stroke="{STROKE}" stroke-width="1.5"/>')
            s.text(fx1 + 26, y1 + 15, "alt", 17, "bold")
            for i, (gy, g) in enumerate(guards):
                if i:
                    s.line((fx1, gy), (fx2, gy), color=STROKE, sw=1.4, dash=True)
                gw = (len(g) + 2) * 17 * 0.6 + 8
                s.add(f'<rect x="{fx1 + 66}" y="{gy + 4}" width="{gw:.0f}" height="24" fill="#fff"/>')
                s.text(fx1 + 70, gy + 16, f"[{g}]", 17, "bold", anchor="start", color="#1F4E79")
    for item in body:
        if item[0] == "line":
            _, p1, p2, reply = item
            s.line(p1, p2, sw=1.8, dash=reply)
            s.head(p2[0], p2[1], "r" if p2[0] > p1[0] else "l", filled=not reply)
        elif item[0] == "text":
            _, x, ty, t = item
            w = len(t) * FS * 0.52 + 12
            s.add(f'<rect x="{x - w / 2:.1f}" y="{ty - 13:.1f}" width="{w:.1f}" height="24" fill="#fff" fill-opacity="0.92"/>')
            s.text(x, ty, t, FS)
        elif item[0] == "text_l":
            _, x, ty, t = item
            w = len(t) * FS * 0.52 + 10
            s.add(f'<rect x="{x - 4:.1f}" y="{ty - 13:.1f}" width="{w:.1f}" height="24" fill="#fff" fill-opacity="0.92"/>')
            s.text(x, ty, t, FS, anchor="start")
        elif item[0] == "self":
            _, x, sy = item
            s.line((x, sy), (x + 36, sy), (x + 36, sy + 24), (x + 2, sy + 24), sw=1.8)
            s.head(x + 2, sy + 24, "l")
        elif item[0] == "note":
            _, ny, t = item
            s.rect(fx1, ny, fx2 - fx1, 40, "#FFF4CC", "#D9B23C", r=4, sw=1.4)
            s.text((fx1 + fx2) / 2, ny + 20, t, FS)
    s.save(name, width, bottom + 20)


draw("3.4-answer-sequence",
     {"s": (70, "Оюутан", "actor"), "ui": (255, "Вэб", "box"), "api": (480, "Сервер", "box"),
      "db": (775, "Өгөгдлийн сан", "box"), "g": (1035, "Gemini", "box")},
     [("msg", "s", "ui", "Асуулт бичих"),
      ("msg", "ui", "api", "Асуулт илгээх"),
      ("msg", "api", "db", "FAQ, кэш, батлагдсан агуулга хайх"),
      ("alt", "Бэлэн хариулт олдсон"),
      ("msg", "db", "api", "Бэлэн хариулт", "reply"),
      ("else", "Материалд хамаарахгүй"),
      ("msg", "api", "ui", "«Материалд олдсонгүй»", "reply"),
      ("else", "Шинэ асуулт"),
      ("msg", "api", "db", "Материалаас хэсэг хайх"),
      ("msg", "db", "api", "5 хэсэг (файл, хуудас)", "reply"),
      ("msg", "api", "g", "Асуулт + 5 хэсэг"),
      ("msg", "g", "api", "Хариулт (урсгалаар)", "reply"),
      ("self", "api", "Ишлэл үүсгэх"),
      ("msg", "api", "db", "Кэшэд хадгалах"),
      ("end",),
      ("msg", "api", "ui", "Хариулт + ишлэл", "reply"),
      ("msg", "ui", "s", "Хариулт харуулах", "reply")],
     width=1150)

draw("3.6-draft-review-sequence",
     {"t": (70, "Багш", "actor"), "ui": (255, "Вэб", "box"), "api": (480, "Сервер", "box"),
      "g": (745, "Gemini", "box"), "db": (1005, "Өгөгдлийн сан", "box")},
     [("msg", "t", "ui", "«AI ноорог үүсгэх»"),
      ("msg", "ui", "api", "Ноорог үүсгэх хүсэлт"),
      ("self", "api", "Өдрийн AI хязгаар шалгах"),
      ("msg", "api", "ui", "Ажил эхэлсэн (202)", "reply"),
      ("msg", "api", "db", "Материалын текст, өмнөх ноорог унших"),
      ("msg", "api", "g", "Текст + JSON схем + байгаа зүйлс"),
      ("msg", "g", "api", "Хураангуй, нэр томьёо, сорил (JSON)", "reply"),
      ("self", "api", "Хуудас, 4 сонголт шалгах, давхардлыг алгасах"),
      ("msg", "api", "db", "Шинэ ноорог (хянагдаагүй) + статистик"),
      ("msg", "ui", "api", "Ажлын төлөв шалгах (давтан)"),
      ("msg", "api", "ui", "Дууссан: нэмсэн / алгассан тоо", "reply"),
      ("msg", "t", "ui", "Ноорог хянах"),
      ("alt", "Зөв"),
      ("msg", "ui", "api", "Батлах (засаж болно)"),
      ("msg", "api", "db", "Төлөв = батлагдсан"),
      ("else", "Бүгд зөв"),
      ("msg", "ui", "api", "Бүгдийг батлах"),
      ("msg", "api", "db", "Бүх ноорог = батлагдсан"),
      ("else", "Буруу"),
      ("msg", "ui", "api", "Татгалзах"),
      ("msg", "api", "db", "Төлөв = татгалзсан"),
      ("end",),
      ("note", "Зөвхөн батлагдсан агуулга оюутанд болон чатботод хүрнэ")],
     width=1120)

# --- analysis-level sequences (thesis 2.6): participants are the analysis classes of figure 2.2 ---
draw("2.5-analysis-seq-ask",
     {"s": (70, "Оюутан", "actor"), "c": (265, ":Conversation", "box"), "f": (470, ":FaqItem", "box"),
      "k": (675, ":Chunk", "box"), "g": (880, "Gemini", "box"), "m": (1085, ":Message", "box")},
     [("msg", "s", "c", "асуулт илгээх"),
      ("msg", "c", "f", "ижил асуулт хайх"),
      ("alt", "FAQ-д олдсон"),
      ("msg", "f", "c", "багшийн хариулт", "reply"),
      ("else", "Шинэ асуулт"),
      ("msg", "c", "k", "search(question)"),
      ("msg", "k", "c", "5 хэсэг (файл, хуудас)", "reply"),
      ("msg", "c", "g", "асуулт + 5 хэсэг"),
      ("msg", "g", "c", "хариулт", "reply"),
      ("end",),
      ("msg", "c", "m", "хариултыг хадгалах"),
      ("self", "m", "getCitations()"),
      ("msg", "m", "s", "хариулт + эх сурвалж", "reply")],
     width=1290)

draw("2.6-analysis-seq-material",
     {"t": (70, "Багш", "actor"), "m": (265, ":Material", "box"), "k": (490, ":Chunk", "box"),
      "g": (715, "Gemini", "box"), "d": (940, ":AiDraft", "box")},
     [("msg", "t", "m", "upload()"),
      ("self", "m", "process()"),
      ("msg", "m", "k", "хэсгүүд үүсгэх"),
      ("msg", "t", "m", "generateDrafts()"),
      ("msg", "m", "g", "материалын текст"),
      ("msg", "g", "m", "ноорог", "reply"),
      ("msg", "m", "d", "хадгалах (хянагдаагүй)"),
      ("alt", "Зөв"),
      ("msg", "t", "d", "approve()"),
      ("else", "Буруу"),
      ("msg", "t", "d", "reject()"),
      ("end",),
      ("note", "Зөвхөн батлагдсан ноорог оюутанд харагдана")],
     width=1055, frame_left=22)
