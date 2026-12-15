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
