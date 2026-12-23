"""Draws the sequence diagrams of the thesis (UML 2 notation):
2.5 «UC-01 Асуулт асуух», 2.6 «UC-02 Материал оруулж, хиймэл оюуны ноорог батлах» (analysis: objects of figure 2.4)
and 3.4 «Асуултад хариулах дарааллын диаграмм» (design: web, server, database, Gemini).

Run:  python3 sequences.py && ./export.sh 2.5-analysis-seq-ask 2.6-analysis-seq-material 3.4-answer-sequence

Notation: call = solid line + filled head, return = dashed line + open head, «create» = dashed line + open head that
ends at the head of the new object; activation bars; combined fragments alt / loop with [guards].
Operations (one per row):
  ("call", a, b, text)     call, starts an activation of b        ("ret", a, b, text[, True])  return; True ends a's bar
  ("new", a, b, text)      a creates object b (its head is drawn in this row and it becomes active)
  ("self", a, text)        call to itself (small nested bar)
  ("frag", kind, guard, left, right) / ("else", guard) / ("end",)  — left, right = outermost participants inside
  ("stop", a)              end the activation of a                 ("note", a, text)   note anchored to a's lifeline
"""

from svgkit import Svg

FILL, STROKE, INK = "#BFE3F7", "#1F5F8B", "#1A1A1A"
FS, ROW, BAR = 18, 50, 12


def draw(name, parts, ops, width, row=ROW):
    s = Svg()
    xs = {k: p[0] for k, p in parts.items()}
    top = 18
    head_h = 58
    created = {op[2] for op in ops if op[0] == "new"}
    life = {}                    # participant → [y start, y end]
    active = {}                  # participant → stack of start rows
    bars, body, frames, stack, notes = [], [], [], [], []

    def head(k, y):
        x, label, kind, w = parts[k]
        if kind == "actor":
            st = 'stroke="#222" stroke-width="2.2" fill="none"'
            s.add(f'<circle cx="{x}" cy="{y + 11}" r="11" fill="{FILL}" stroke="#222" stroke-width="2.2"/>')
            s.add(f'<line x1="{x}" y1="{y + 22}" x2="{x}" y2="{y + 47}" {st}/>')
            s.add(f'<line x1="{x - 18}" y1="{y + 31}" x2="{x + 18}" y2="{y + 31}" {st}/>')
            s.add(f'<line x1="{x}" y1="{y + 47}" x2="{x - 14}" y2="{y + 66}" {st}/>')
            s.add(f'<line x1="{x}" y1="{y + 47}" x2="{x + 14}" y2="{y + 66}" {st}/>')
            s.text(x, y + 84, label, 19, "bold")
            return y + 98
        s.rect(x - w / 2, y, w, head_h, FILL, STROKE, r=0, sw=1.8)
        if "\n" in label:
            st, nm = label.split("\n")
            s.text(x, y + 18, st, 15)
            s.text(x, y + 39, nm, 19, "bold")
        else:
            s.text(x, y + head_h / 2, label, 19, "bold")
        return y + head_h

    for k in parts:
        if k not in created:
            life[k] = [head(k, top + (0 if parts[k][2] == "actor" else 26)), None]
    y = top + 150

    def edge(k, toward):
        """x where a message touches k: the side of its bar if active, else the lifeline."""
        n = len(active.get(k, []))
        if not n:
            return xs[k]
        return xs[k] + (BAR / 2 if toward > xs[k] else -BAR / 2)

    def begin(k):
        active.setdefault(k, []).append(y)

    def finish(k, at=None):
        if active.get(k):
            bars.append((k, active[k].pop(), at if at is not None else y))

    for op in ops:
        kind = op[0]
        if kind == "call":
            _, a, b, t = op
            if a not in active or not active[a]:
                begin(a)
            fresh = not active.get(b)
            if fresh:
                begin(b)
            body.append(("msg", edge(a, xs[b]), edge(b, xs[a]), y, t, "call"))
            y += row
        elif kind == "ret":
            _, a, b, t = op[:4]
            body.append(("msg", edge(a, xs[b]), edge(b, xs[a]), y, t, "ret"))
            if len(op) > 4:
                finish(a)
            y += row
        elif kind == "new":
            _, a, b, t = op
            y += 14
            x, w = xs[b], parts[b][3]
            body.append(("msg", edge(a, xs[b]), x - w / 2, y, t, "new"))
            life[b] = [y + head_h / 2, None]
            body.append(("head", b, y - head_h / 2))
            y += head_h / 2 + 12
            begin(b)
            y += row - 18
        elif kind == "self":
            _, a, t = op
            x = xs[a] + BAR / 2
            y -= 12
            body.append(("self", x, y, t))
            y += row + 26
        elif kind == "frag":
            _, fk, guard, left, right = op
            stack.append([fk, y - 24, [(y - 24, guard)], left, right])
            y += row - 8
        elif kind == "else":
            y -= 6
            stack[-1][2].append((y - 24, op[1]))
            y += row - 8
        elif kind == "end":
            fk, y1, guards, left, right = stack.pop()
            frames.append((len(stack), fk, y1, y - 26, guards, left, right))
            y += 10
        elif kind == "stop":
            finish(op[1], y - row + 14)
        elif kind == "note":
            notes.append((op[1], y - 14, op[2]))
            y += row
    bottom = y - 6
    for k in list(active):
        while active[k]:
            finish(k, y - row + 14)

    # lifelines, bars
    for k, (y1, _) in life.items():
        s.line((xs[k], y1), (xs[k], bottom), color=STROKE, sw=1.5, dash=True)
    for k, y1, y2 in bars:
        s.rect(xs[k] - BAR / 2, y1, BAR, y2 - y1, "#FFFFFF", STROKE, r=0, sw=1.6)
    # fragments: outer ones first
    guard_texts = []
    for depth, fk, y1, y2, guards, left, right in sorted(frames, key=lambda f: f[0]):
        x1, x2 = left, right
        s.rect(x1, y1, x2 - x1, y2 - y1, "none", "#444", r=0, sw=1.5)
        tw = 16 + 11 * len(fk)
        s.add(f'<polygon points="{x1},{y1} {x1 + tw + 10},{y1} {x1 + tw + 10},{y1 + 15} {x1 + tw},{y1 + 26} {x1},{y1 + 26}" '
              f'fill="{FILL}" stroke="#444" stroke-width="1.5"/>')
        s.text(x1 + tw / 2 + 2, y1 + 13, fk, 16, "bold")
        for i, (gy, g) in enumerate(guards):
            if i:
                s.line((x1, gy), (x2, gy), color="#444", sw=1.4, dash=True)
            gx, gw = x1 + (tw + 18 if i == 0 else 10), (len(g) + 2) * 8.6
            for lx in sorted(xs.values()):               # start right of a lifeline instead of covering its bar
                if gx - 8 < lx < gx + gw + 16:
                    gx = lx + BAR
            guard_texts.append((gx, gy + 14, f"[{g}]"))

    def back(x1, y1, w, h):
        s.add(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{w:.1f}" height="{h}" fill="#fff"/>')

    for x, gy, g in guard_texts:
        back(x - 2, gy - 10, len(g) * 9.3 + 4, 20)
        s.text(x, gy, g, 17, "bold", anchor="start", color="#1F4E79")
    for item in body:
        if item[0] == "msg":
            _, x1, x2, my, t, mk = item
            s.line((x1, my), (x2, my), color=INK, sw=1.8, dash=mk != "call")
            s.head(x2, my, "r" if x2 > x1 else "l", INK, filled=mk == "call", size=13)
            w = len(t) * FS * 0.51
            for k, x in xs.items():                      # hide only a lifeline that runs through the text
                if abs(x - (x1 + x2) / 2) < w / 2 + 2 and min(x1, x2) + 8 < x < max(x1, x2) - 8:
                    back(x - 4, my - 25, 8, 20)
            s.text((x1 + x2) / 2, my - 14, t, FS)
        elif item[0] == "self":
            _, x, sy, t = item
            s.rect(x - 5, sy + 14, BAR, 22, "#FFFFFF", STROKE, r=0, sw=1.6)
            s.line((x, sy), (x + 34, sy), (x + 34, sy + 20), (x + 9, sy + 20), color=INK, sw=1.8)
            s.head(x + 8, sy + 20, "l", INK, size=13)
            w = len(t) * FS * 0.52
            for k, lx in xs.items():
                if x + 42 < lx < x + 42 + w:
                    back(lx - 4, sy, 8, 21)
            s.text(x + 43, sy + 10, t, FS, anchor="start")
        elif item[0] == "head":
            head(item[1], item[2])
    for k, ny, t in notes:
        w, h, x = 268, 54, xs[k] - 30 - 268
        s.line((x + w, ny + h / 2), (xs[k], ny + h / 2), color="#444", sw=1.3, dash=True)
        s.add(f'<path d="M{x},{ny} H{x + w - 14} L{x + w},{ny + 14} V{ny + h} H{x} Z" fill="#fff" stroke="#444" stroke-width="1.5"/>')
        s.add(f'<path d="M{x + w - 14},{ny} V{ny + 14} H{x + w}" fill="none" stroke="#444" stroke-width="1.5"/>')
        s.text(x + w / 2, ny + h / 2, t, 16)
    s.save(name, width, bottom + 16)


# --- analysis (thesis 2.6): the objects are the classes of figure 2.4, the calls are their operations ---------------
draw("2.5-analysis-seq-ask",
     {"s": (60, "Оюутан", "actor", 0), "c": (275, ":Conversation", "box", 160), "f": (505, ":FaqItem", "box", 130),
      "k": (710, ":Chunk", "box", 130), "g": (910, "«actor»\nGemini", "box", 130),
      "m": (1110, ":Message", "box", 140)},
     [("call", "s", "c", "ask(question)"),
      ("call", "c", "f", "findSimilar(question)"),
      ("frag", "alt", "FAQ-д олдсон", 150, 1035),
      ("ret", "f", "c", "багшийн хариулт"),
      ("else", "Шинэ асуулт"),
      ("ret", "f", "c", "олдсонгүй", True),
      ("call", "c", "k", "search(question)"),
      ("ret", "k", "c", "хамгийн ойр 5 хэсэг (файл, хуудас)", True),
      ("frag", "alt", "Хэсэг хамааралтай", 170, 1018),
      ("call", "c", "g", "generate(question, chunks)"),
      ("ret", "g", "c", "хариулт", True),
      ("else", "Хамааралгүй"),
      ("self", "c", "хариулт = «Материалд олдсонгүй»"),
      ("end",),
      ("end",),
      ("new", "c", "m", "«create» (хариулт)"),
      ("self", "m", "getCitations()"),
      ("ret", "m", "c", "хариулт + эх сурвалж (файл, хуудас)", True),
      ("ret", "c", "s", "хариулт + эх сурвалж", True)],
     width=1295)

draw("2.6-analysis-seq-material",
     {"t": (105, "Багш", "actor", 0), "m": (315, ":Material", "box", 140), "k": (560, ":Chunk", "box", 130),
      "g": (755, "«actor»\nGemini", "box", 130), "d": (965, ":AiDraft", "box", 140)},
     [("call", "t", "m", "upload()"),
      ("self", "m", "process()"),
      ("frag", "loop", "хэсэг бүрд", 218, 650),
      ("new", "m", "k", "«create»"),
      ("stop", "k"),
      ("end",),
      ("ret", "m", "t", "төлөв = бэлэн", True),
      ("call", "t", "m", "generateDrafts()"),
      ("call", "m", "g", "generate(материалын текст)"),
      ("ret", "g", "m", "хураангуй, нэр томьёо, сорил", True),
      ("frag", "loop", "ноорог бүрд", 218, 1060),
      ("new", "m", "d", "«create» (төлөв = хянагдаагүй)"),
      ("stop", "d"),
      ("end",),
      ("ret", "m", "t", "ноорог бэлэн", True),
      ("frag", "loop", "ноорог бүрд", 10, 1060),
      ("frag", "alt", "Зөв", 24, 1043),
      ("call", "t", "d", "approve()"),
      ("ret", "d", "t", "төлөв = батлагдсан", True),
      ("else", "Буруу"),
      ("call", "t", "d", "reject()"),
      ("ret", "d", "t", "төлөв = татгалзсан", True),
      ("end",),
      ("end",),
      ("note", "d", "Зөвхөн батлагдсан ноорог\nоюутанд харагдана")],
     width=1075)

# --- design (thesis 3.5.1): the technical layers -----------------------------------------------------------------------
draw("3.4-answer-sequence",
     {"s": (60, "Оюутан", "actor", 0), "ui": (260, "Веб", "box", 130), "api": (490, "Сервер", "box", 130),
      "db": (840, "Өгөгдлийн сан", "box", 170), "g": (1070, "«actor»\nGemini", "box", 130)},
     [("call", "s", "ui", "Асуулт бичих"),
      ("call", "ui", "api", "Асуулт илгээх"),
      ("self", "api", "Асуултыг вектор болгох"),
      ("call", "api", "db", "Батлагдсан агуулга, FAQ, кэш хайх"),
      ("frag", "alt", "Бэлэн хариулт олдсон", 345, 1155),
      ("ret", "db", "api", "Бэлэн хариулт"),
      ("else", "Шинэ асуулт"),
      ("ret", "db", "api", "Олдсонгүй", True),
      ("call", "api", "db", "Материалаас хэсэг хайх (hybrid)"),
      ("ret", "db", "api", "5 хүртэлх хэсэг (файл, хуудас)", True),
      ("frag", "alt", "Материалд хамааралтай", 365, 1140),
      ("call", "api", "g", "Асуулт + дугаарласан хэсгүүд"),
      ("ret", "g", "api", "Хариулт (урсгалаар)", True),
      ("self", "api", "Ишлэл үүсгэх ([n] → файл, хуудас)"),
      ("call", "api", "db", "Хариултыг кэшэд хадгалах"),
      ("stop", "db"),
      ("else", "Материалд хамааралгүй"),
      ("self", "api", "«Материалд олдсонгүй» хариу бэлтгэх"),
      ("end",),
      ("end",),
      ("call", "api", "db", "Чатын түүхэнд хадгалах"),
      ("stop", "db"),
      ("ret", "api", "ui", "Хариулт + ишлэл (SSE)", True),
      ("ret", "ui", "s", "Хариулт харуулах", True)],
     width=1175)

# --- not in the thesis, used by docs/uml.md ------------------------------------------------------------------------------
draw("3.6-draft-review-sequence",
     {"t": (105, "Багш", "actor", 0), "ui": (315, "Веб", "box", 130), "api": (560, "Сервер", "box", 130),
      "db": (900, "Өгөгдлийн сан", "box", 170), "g": (1130, "«actor»\nGemini", "box", 130)},
     [("call", "t", "ui", "«AI ноорог үүсгэх»"),
      ("call", "ui", "api", "Ноорог үүсгэх хүсэлт"),
      ("self", "api", "Өдрийн хязгаар шалгах"),
      ("ret", "api", "ui", "Ажил эхэлсэн (202)"),
      ("call", "api", "db", "Материалын текст, өмнөх ноорог"),
      ("ret", "db", "api", "Текст, байгаа зүйлс", True),
      ("call", "api", "g", "Текст + JSON схем"),
      ("ret", "g", "api", "Хураангуй, нэр томьёо, сорил (JSON)", True),
      ("self", "api", "Хуудас, 4 сонголт, давхардал шалгах"),
      ("call", "api", "db", "Шинэ ноорог хадгалах (хянагдаагүй)"),
      ("stop", "db"),
      ("ret", "api", "ui", "Дууссан (нэмсэн тоо)", True),
      ("frag", "loop", "ноорог бүрд", 10, 1010),
      ("frag", "alt", "Зөв", 24, 995),
      ("call", "t", "ui", "Батлах"),
      ("call", "ui", "api", "Батлах (засаж болно)"),
      ("call", "api", "db", "Төлөв = батлагдсан"),
      ("stop", "db"), ("stop", "api"),
      ("else", "Буруу"),
      ("call", "t", "ui", "Татгалзах"),
      ("call", "ui", "api", "Татгалзах"),
      ("call", "api", "db", "Төлөв = татгалзсан"),
      ("stop", "db"), ("stop", "api"),
      ("end",),
      ("end",)],
     width=1220)
