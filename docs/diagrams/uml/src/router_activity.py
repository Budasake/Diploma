"""Activity diagram of the answer router (thesis figure 3.6 section): the steps of table «Хариулт чиглүүлэгчийн
алхмууд» in the order of route_question() in backend/app/ai/router.py. Every decision has a guard on each outgoing
flow; all answers meet in one merge node.

Run:  python3 router_activity.py && ./export.sh 3.8-router-activity
"""

from svgkit import Activity

s = Activity()
W, H = 1010, 1445
X, OX, BUS = 330, 770, 960          # main column, answer column, right-hand bus
s.frame(W, H, "Хариулт чиглүүлэгч", 290)


def down(a, b, guard=None):
    s.flow(a, b)
    if guard:
        s.label(X + 12, (a[1] + b[1]) / 2 - 2, guard, anchor="start")


p = s.initial(X, 76)
a = s.act(X, 145, "Оюутны асуулт хүлээн авах", w=300)
down(p, a["t"])
prev, guard = a["b"], None


def step(y, yes, answer, no):
    """decision at y: [yes] → answer action on the right → bus; [no] continues down."""
    global prev, guard
    d = s.dec(X, y)
    down(prev, d["t"], guard)
    o = s.act(OX, y, answer, w=280)
    s.flow(d["r"], o["l"])
    s.label((d["r"][0] + o["l"][0]) / 2, y - 13, yes)
    s.wire(o["r"], (BUS, y))
    prev, guard = d["b"], no


def action(y, text):
    global prev, guard
    a = s.act(X, y, text, w=300)
    down(prev, a["t"], guard)
    prev, guard = a["b"], None


y_first = 235
step(y_first, "[мэндчилгээ, талархал]", "Бэлэн хариу өгөх", "[өөр асуулт]")
step(345, "[баталсан агуулга олдсон]", "Багшийн баталсан\nагуулгаар хариулах", "[олдоогүй]")
action(440, "Асуултын вектор тооцох")
step(530, "[FAQ-тай төстэй ≥ 0.75]", "Багшийн FAQ хариулт өгөх", "[< 0.75]")
step(640, "[кэштэй төстэй ≥ 0.92]", "Хадгалсан хариулт өгөх", "[< 0.92]")
action(735, "Hybrid хайлт хийх")
step(825, "[материалд хамааралгүй]", "«Материалд олдсонгүй»\nгэж хариулах", "[хамааралтай]")
step(935, "[өдрийн хязгаар дууссан]", "Хязгаар дууссаныг\nмэдэгдэх", "[хязгаарт багтсан]")
action(1040, "Gemini-ээр хариулт үүсгэх")
action(1135, "Ишлэл үүсгэх")
action(1230, "Хариултыг кэшэд хадгалах")

m = s.dec(X, 1315)
down(prev, m["t"])
s.wire((BUS, y_first), (BUS, 1315))
s.flow((BUS, 1315), m["r"])
send = s.act(X, 1390, "Хариултыг оюутанд илгээх", w=300, h=54)
s.flow(m["b"], send["t"])
s.flow(send["r"], s.final(X + 240, 1390))

s.save("3.8-router-activity", W, H)
