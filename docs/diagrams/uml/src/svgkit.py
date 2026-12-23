"""Tiny SVG helpers shared by the hand-drawn thesis figures (one look: Arial, blue UML theme).

Font sizes are chosen for the printed page: a figure W px wide shown at f·\\textwidth (455 pt) prints a
font of s px at s / W · 455 · f pt — keep the main text ≥ 7 pt.
Export a figure to PNG + thesis JPG with:  ./export.sh NAME   (NAME = file name without .svg)
"""

from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent
LINE = "#333"
FONT = "Arial, Helvetica, sans-serif"

# panel colours (fill, stroke, title colour) — same palette as the architecture figure
PALETTE = {
    "pink": ("#FDE2E4", "#E07A86", "#8E2A3A"),
    "yellow": ("#FFF4CC", "#D9B23C", "#7A5A00"),
    "green": ("#DFF3E3", "#3E9B57", "#22663A"),
    "teal": ("#E6F4F1", "#2E8B7A", "#1E5E52"),
    "orange": ("#FDE7D6", "#E08A4A", "#8A4512"),
    "purple": ("#F1E8FB", "#9B7BD8", "#4B2A8A"),
    "blue": ("#E3F0FB", "#4A90D9", "#1F4E79"),
    "grey": ("#F2F2F2", "#999999", "#333333"),
}


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


_NARROW = {**dict.fromkeys("ijl|'", 0.222), **dict.fromkeys("tfI :;,.!/[]", 0.278), **dict.fromkeys("r()-", 0.333),
           **dict.fromkeys("ckszvxyJ", 0.5), **dict.fromkeys("+<>=", 0.584), **dict.fromkeys("ABEKPSVXY", 0.667),
           **dict.fromkeys("CDHNRUw", 0.722), **dict.fromkeys("GOQ", 0.778), **dict.fromkeys("mM", 0.833), "W": 0.944}


def text_width(t, size, bold=False):
    """width of Latin text in Arial (character widths / em; everything not listed is 0.556)."""
    return sum(_NARROW.get(ch, 0.556) for ch in t) * size * (1.07 if bold else 1)


class Svg:
    def __init__(self):
        self.o = []

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, s, size=18, weight="normal", anchor="middle", color="#111", style="normal", lh=None):
        """multi-line text centred vertically on y."""
        lines = str(s).split("\n")
        lh = lh or size * 1.22
        y0 = y - (len(lines) - 1) * lh / 2 + size * 0.36
        for i, line in enumerate(lines):
            self.o.append(
                f'<text x="{x:.1f}" y="{y0 + i * lh:.1f}" font-size="{size}" font-weight="{weight}" '
                f'font-style="{style}" fill="{color}" text-anchor="{anchor}">{esc(line)}</text>'
            )

    def rect(self, x, y, w, h, fill="#fff", stroke="#888", r=8, sw=1.8, dash=False):
        d = ' stroke-dasharray="7 5"' if dash else ""
        self.o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" '
                      f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def line(self, *pts, color=LINE, sw=1.8, dash=False):
        d = ' stroke-dasharray="7 5"' if dash else ""
        self.o.append('<polyline points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts) +
                      f'" fill="none" stroke="{color}" stroke-width="{sw}"{d}/>')

    def head(self, x, y, d, color=LINE, filled=True, size=14):
        """arrow head with its tip at (x, y), arriving in direction d: r, l, u, d."""
        dx, dy = {"r": (1, 0), "l": (-1, 0), "u": (0, -1), "d": (0, 1)}[d]
        a = (x - dx * size - dy * size * 0.5, y - dy * size + dx * size * 0.5)
        b = (x - dx * size + dy * size * 0.5, y - dy * size - dx * size * 0.5)
        if filled:
            self.o.append(f'<polygon points="{a[0]:.1f},{a[1]:.1f} {x:.1f},{y:.1f} {b[0]:.1f},{b[1]:.1f}" fill="{color}"/>')
        else:
            self.o.append(f'<polyline points="{a[0]:.1f},{a[1]:.1f} {x:.1f},{y:.1f} {b[0]:.1f},{b[1]:.1f}" '
                          f'fill="none" stroke="{color}" stroke-width="1.8"/>')

    def arrow(self, *pts, color=LINE, sw=1.8, dash=False, filled=True):
        self.line(*pts, color=color, sw=sw, dash=dash)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        d = ("r" if x2 > x1 else "l") if abs(x2 - x1) > abs(y2 - y1) else ("d" if y2 > y1 else "u")
        self.head(x2, y2, d, color, filled)

    def save(self, name, w, h):
        path = OUT_DIR / f"{name}.svg"
        path.write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 {w:.0f} {h:.0f}" '
            f'font-family="{FONT}"><rect width="{w:.0f}" height="{h:.0f}" fill="#fff"/>' + "".join(self.o) + "</svg>",
            encoding="utf-8",
        )
        print(f"{name} {w:.0f} {h:.0f}")


class Activity(Svg):
    """UML activity diagram shapes in the Visual Paradigm look (used by 2.7 and 3.8): action, decision / merge
    diamond, initial and final node, control flow, «act» frame. Shapes return their edge points t, b, l, r."""

    FILL, STROKE, INK = "#86D3F4", "#1B3B57", "#1B1B1B"

    def act(self, x, y, label, w=190, h=60, size=17):
        self.rect(x - w / 2, y - h / 2, w, h, self.FILL, self.STROKE, r=16, sw=1.8)
        self.text(x, y, label, size)
        return {"t": (x, y - h / 2), "b": (x, y + h / 2), "l": (x - w / 2, y), "r": (x + w / 2, y)}

    def dec(self, x, y, d=40):
        """decision (one flow in, several guarded flows out) or merge (several in, one out)."""
        p = {"t": (x, y - d / 2), "r": (x + d / 2, y), "b": (x, y + d / 2), "l": (x - d / 2, y)}
        self.add('<polygon points="' + " ".join(f"{a},{b}" for a, b in p.values()) +
                 f'" fill="{self.FILL}" stroke="{self.STROKE}" stroke-width="1.8"/>')
        return p

    def label(self, x, y, t, anchor="middle", size=15):
        self.text(x, y, t, size, anchor=anchor, color=self.INK)

    def initial(self, x, y):
        self.add(f'<circle cx="{x}" cy="{y}" r="12" fill="{self.INK}"/>')
        return (x, y + 12)

    def final(self, x, y):
        self.add(f'<circle cx="{x}" cy="{y}" r="13" fill="#fff" stroke="{self.INK}" stroke-width="2"/>')
        self.add(f'<circle cx="{x}" cy="{y}" r="7.5" fill="{self.INK}"/>')
        return (x - 13, y)

    def flow(self, *pts):
        self.arrow(*pts, color=self.INK, sw=1.6, filled=False)

    def wire(self, *pts):
        self.line(*pts, color=self.INK, sw=1.6)

    def frame(self, w, h, title, tab):
        self.rect(8, 8, w - 16, h - 16, "none", "#555", r=0, sw=1.4)
        self.add(f'<polygon points="8,8 {tab},8 {tab},30 {tab - 12},42 8,42" fill="#fff" stroke="#555" stroke-width="1.4"/>')
        self.text(18, 25, "act", 16, "bold", anchor="start")
        self.text(56, 25, f"[{title}]", 16, anchor="start")
