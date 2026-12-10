"""Build a standalone HTML copy of the deck (for offline presenting and PDF export).

Usage:  python slides/build.py
Output: slides/takmeel-assist.html  (open in a browser; arrow keys to move, P to print / save as PDF)
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
PROJECT = ROOT / "project"

deck = json.loads((PROJECT / "deck.json").read_text(encoding="utf-8"))
css = (PROJECT / "deck.css").read_text(encoding="utf-8")
fonts = "\n".join(
    f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values() if "href" in f
)

assets_file = PROJECT / "assets.json"  # uploaded asset id -> local image path
assets = json.loads(assets_file.read_text(encoding="utf-8")) if assets_file.exists() else {}

sections = []
for sid in deck["order"]:
    html = (PROJECT / "slides" / f"{sid}.html").read_text(encoding="utf-8")
    html = re.sub(r"<aside>.*?</aside>", "", html, flags=re.S)  # speaker notes stay out of the page
    html = re.sub(r"/_blob/([0-9a-f]{32})", lambda m: assets.get(m.group(1), m.group(0)), html)
    sections.append(html.strip())

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{deck["title"]}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
{fonts}
<style>
{css}
@page {{ size: 1920px 1080px; margin: 0; }}
html, body {{ margin: 0; padding: 0; background: #E4E4E7; }}
section {{
  box-sizing: border-box;
  width: 1920px; height: 1080px;
  position: relative; overflow: hidden;
  margin: 0 auto 24px;
  break-after: page; page-break-after: always;
}}
section * {{ box-sizing: border-box; }}
@media print {{
  html, body {{ background: none; }}
  section {{ margin: 0; }}
  .in {{ animation: none !important; }}
}}
body.present {{ overflow: hidden; background: #18181B; }}
body.present section {{ display: none; position: absolute; top: 50%; left: 50%; margin: 0; transform-origin: center; }}
body.present section.on {{ display: flex; }}
</style>
</head>
<body>
{chr(10).join(sections)}
<script>
// Click or press F to present full-window; arrows / space to move; Esc to leave.
const S = [...document.querySelectorAll('section')]; let i = 0;
function fit() {{ const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  S.forEach(s => s.style.transform = document.body.classList.contains('present') ? `translate(-50%,-50%) scale(${{k}})` : ''); }}
function show(n) {{ i = Math.max(0, Math.min(S.length - 1, n)); S.forEach((s, j) => s.classList.toggle('on', j === i)); fit(); }}
addEventListener('keydown', e => {{
  if (e.key === 'f' || e.key === 'F') {{ document.body.classList.add('present'); show(i); }}
  else if (e.key === 'Escape') {{ document.body.classList.remove('present'); fit(); }}
  else if (['ArrowRight', 'PageDown', ' '].includes(e.key)) show(i + 1);
  else if (['ArrowLeft', 'PageUp'].includes(e.key)) show(i - 1);
}});
addEventListener('resize', fit);
</script>
</body>
</html>
"""
out = ROOT / "takmeel-assist.html"
out.write_text(page, encoding="utf-8")
print(f"wrote {out} ({len(sections)} slides)")
