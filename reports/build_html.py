"""Convert CareGauge_Report.md to a styled, A4-friendly HTML file with charts embedded as base64."""
import base64
import re
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
md = (HERE / "CareGauge_Report.md").read_text(encoding="utf-8")
body = markdown.markdown(md, extensions=["tables"])


def embed(m):
    alt, src = m.group(1), m.group(2)
    data = base64.b64encode((HERE / src).read_bytes()).decode()
    return f'<figure><img alt="{alt}" src="data:image/png;base64,{data}"></figure>'


body = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>', embed, body)

CSS = """
@page { size: A4; margin: 16mm 15mm 16mm 15mm; }
:root { --ink:#1f2937; --muted:#6b7280; --teal:#0f766e; --line:#e5e7eb; --bg:#ffffff; }
html { background: var(--bg); }
body { font-family: "Segoe UI", Calibri, Arial, sans-serif; color: var(--ink); background: var(--bg);
       font-size: 10.5pt; line-height: 1.5; max-width: 180mm; margin: 0 auto; padding: 0 16px; }
h1 { font-size: 22pt; color: var(--teal); margin: 0 0 6px; line-height: 1.2; }
h2 { font-size: 15pt; color: var(--teal); border-bottom: 2px solid var(--teal); padding-bottom: 3px;
     margin: 22px 0 10px; break-after: avoid; }
h3 { font-size: 12pt; margin: 16px 0 6px; break-after: avoid; }
p { margin: 0 0 8px; }
ol, ul { margin: 0 0 8px; padding-left: 20px; }
li { margin-bottom: 5px; }
figure { margin: 8px 0 12px; break-inside: avoid; text-align: center; }
figure img { max-width: 100%; max-height: 118mm; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; margin: 6px 0 12px; break-inside: avoid; }
th, td { border-bottom: 1px solid var(--line); padding: 4px 6px; text-align: left; vertical-align: top; }
th { background: #f0fdfa; color: var(--teal); }
code { font-size: 8.5pt; background: #f3f4f6; padding: 0 3px; border-radius: 3px; }
em { color: var(--muted); }
h2#5-method-notes, h2#4-the-models, h2#3-detailed-analysis { break-before: page; }
@media screen { body { padding: 24px 16px 48px; } }
"""

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CareGauge Report</title><style>{CSS}</style></head>
<body>{body}</body></html>"""
html = html.replace("<h2>3. Detailed analysis</h2>", '<h2 id="3-detailed-analysis">3. Detailed analysis</h2>')
html = html.replace("<h2>4. The models</h2>", '<h2 id="4-the-models">4. The models</h2>')
html = html.replace("<h2>5. Method notes</h2>", '<h2 id="5-method-notes">5. Method notes</h2>')
(HERE / "CareGauge_Report.html").write_text(html, encoding="utf-8")
print("ok", len(html))
