"""Make a browsable local copy. No server, external fonts or changes to deployment URLs."""
import os
import re
import shutil
from pathlib import Path
from build import PUBLIC, ROOT

DEST = ROOT/'preview'
if DEST.exists():
    shutil.rmtree(DEST)
shutil.copytree(PUBLIC,DEST)
for page in DEST.rglob('*.html'):
    def link(match):
        lead, path = match.groups()
        path,_,fragment = path.partition('#')
        p = DEST / path.lstrip('/')
        if p.is_dir():
            p = p/'index.html'
        return lead+os.path.relpath(p, page.parent)+('#'+fragment if fragment else '')
    html = re.sub(r'((?:href|src|poster)=")(/[^"]*)', link, page.read_text())
    html = html.replace('content="0; url=/research/', 'content="0; url='+os.path.relpath(DEST/'research/index.html',page.parent))
    page.write_text(html)
for css in DEST.glob('site*.css'):
    css.write_text(css.read_text().replace('url(/fonts/','url(fonts/'))

# Fixed-size live viewports for comparing layouts locally, without an HTTP service.
for name, width, height in [('desktop',1440,900), ('tablet',820,1180), ('mobile',390,844)]:
    path = DEST/(name+'.html')
    path.write_text(f"""<!doctype html>
<html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Miguel Rosas · {width} × {height}</title>
<style>body{{background:#a9b09a;margin:0;display:grid;justify-items:center}}iframe{{display:block;width:{width}px;height:{height}px;border:0;background:#f6f6ef;transform-origin:top center}}main{{display:flex;justify-content:center;overflow:hidden}}</style>
<main><iframe title="Miguel Rosas" src="es/index.html"></iframe></main>
<script>
function resize() {{
 const k = Math.min(1, innerWidth/{width}, innerHeight/{height})
 const main = document.querySelector('main')
 main.style.width = {width}*k + 'px'
 main.style.height = {height}*k + 'px'
 const frame = document.querySelector('iframe')
 frame.style.flexShrink = '0'
 frame.style.transform = 'scale('+k+')'
}}
resize()
addEventListener('resize',resize)
</script></html>""")
