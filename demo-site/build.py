"""Build the static demo site (for Vercel) from static/ without editing it.

Usage:  python demo-site/build.py
Output: demo-site/takmeel-assist/   (deploy with: npx vercel deploy demo-site/takmeel-assist --prod)
"""
import shutil
from pathlib import Path

HERE = Path(__file__).parent
STATIC = HERE.parent / "static"
OUT = HERE / "takmeel-assist"

if OUT.exists():
    for p in OUT.iterdir():
        if p.name != ".vercel":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
(OUT / "static").mkdir(parents=True, exist_ok=True)

app = (STATIC / "app.html").read_text(encoding="utf-8")
app = app.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<script src="/demo.js"></script>', 1)
(OUT / "index.html").write_text(app, encoding="utf-8")

dash = (STATIC / "dashboard.html").read_text(encoding="utf-8")
dash = dash.replace("if(/[?&]demo=1/.test(location.search)) demo(); else connect();", "demo();")
(OUT / "dashboard.html").write_text(dash, encoding="utf-8")

shutil.copy(STATIC / "icon.svg", OUT / "static" / "icon.svg")
shutil.copy(STATIC / "manifest.json", OUT / "manifest.json")
shutil.copy(HERE / "demo.js", OUT / "demo.js")
(OUT / "vercel.json").write_text('{"cleanUrls": true, "headers": [{"source": "/(.*)", "headers": [{"key": "Cache-Control", "value": "no-cache"}]}]}\n', encoding="utf-8")
print("built", OUT)
