#!/bin/sh
# Render docs/diagrams/uml/NAME.svg → NAME.png (3×, headless Chrome), thesis/Figures/uml/NAME.pdf (vector, used by
# the thesis) and thesis/Figures/uml/NAME.jpg (≤2000 px, q88; previews only).
# Usage: ./export.sh NAME [NAME…]   (run the matching .py first)
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"
THESIS="$DIR/../../../thesis/Figures/uml"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
for NAME in "$@"; do
  SVG="$DIR/$NAME.svg"
  W=$(grep -o 'width="[0-9]*"' "$SVG" | head -1 | tr -dc 0-9)
  H=$(grep -o 'height="[0-9]*"' "$SVG" | head -1 | tr -dc 0-9)
  "$CHROME" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=3 \
    --window-size="$W,$H" --screenshot="$DIR/$NAME.png" "file://$SVG" >/dev/null 2>&1
  TMP="$(mktemp -d)"
  { printf '<!DOCTYPE html><meta charset="utf-8"><style>@page{size:%spx %spx;margin:0}html,body{margin:0}svg{display:block}</style>' "$W" "$H"
    cat "$SVG"; } > "$TMP/page.html"
  "$CHROME" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$THESIS/$NAME.pdf" \
    "file://$TMP/page.html" >/dev/null 2>&1
  rm -rf "$TMP"
  uv run --no-project --python 3.12 --with pillow python -c "
from PIL import Image
im = Image.open('$DIR/$NAME.png').convert('RGB'); im.thumbnail((2000, 4000))
im.save('$THESIS/$NAME.jpg', quality=88); print('$NAME', im.size)"
done
