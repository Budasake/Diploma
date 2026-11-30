# Re-exporting diagram images

Mermaid blocks in `docs/architecture.md` and `docs/uml.md` carry a `<!-- file: NAME -->` marker = the image name.

```bash
# 1. build a page that renders the blocks you changed (tech = architecture.md colours, uml = thesis blue theme)
python3 docs/diagrams/tools/export_md.py docs/architecture.md tech 09-answer-router,07-login-sequence /tmp/exp/page.html
# 2. serve that folder and save the images into the right diagrams folder (docs/diagrams or docs/diagrams/uml)
cd /tmp/exp && python3 /path/to/Diploma/docs/diagrams/tools/saver.py /path/to/Diploma/docs/diagrams
# 3. open http://127.0.0.1:8765/page.html in a browser — it writes NAME.svg and NAME.png (3×) and stops
```

Hand-drawn figures: `python3 docs/diagrams/uml/src/usecase.py` / `architecture.py` write the SVG; convert to PNG
in a browser the same way (draw the SVG on a canvas at 3×). `saver.py` only accepts `.png` / `.svg` names.
