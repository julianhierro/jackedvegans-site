#!/usr/bin/env python3
"""Static build for www.jackedvegans.com.

  python3 build.py            -> dist/ for production (indexable)
  python3 build.py --preview  -> dist/ with noindex everywhere (for the preview URL)

SEO: every page keeps its old URL and its Yoast <head> (title, description,
canonical, OG, schema) taken verbatim from _source/*.json.
"""
import json, re, sys, shutil, html, os
from pathlib import Path

ROOT = Path(__file__).parent
SRC, DIST, SOURCE = ROOT / "src", ROOT / "dist", ROOT / "_source"
PREVIEW = "--preview" in sys.argv
SITE = "https://www.jackedvegans.com"
APPLY = "https://api.leadconnectorhq.com/widget/booking/HoRjcPAhS8KSo8sbU95d"
GA = "G-N7XNH6RT7W"

pages_json = {p["slug"]: p for p in json.load(open(SOURCE / "pages.json"))}
posts_json = json.load(open(SOURCE / "posts.json"))

NAV = [("Coaching", "/coaching/"), ("Store", "/store/"), ("About Us", "/about-us/"),
       ("Blog", "/blog/"), ("Free Tools", "/free-tools/")]


def clean_yoast(head: str) -> str:
    head = head.replace("\n<!-- / Yoast SEO plugin. -->", "")
    head = re.sub(r"<!--.*?-->", "", head, flags=re.S)
    if PREVIEW:
        head = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex, nofollow">', head)
    return head.strip()


def header(path):
    links = "".join(
        f'<a href="{h}"{" aria-current=page" if path.startswith(h) else ""}>{t}</a>' for t, h in NAV)
    return f"""<header class="top"><div class="wrap">
  <a class="top__logo" href="/" aria-label="Jacked Vegans home"><img src="/wp-content/uploads/2023/03/logo-nuevo-JV-blanco.png" width="600" height="380" alt="Jacked Vegans"></a>
  <button class="top__burger" aria-label="Menu" onclick="this.nextElementSibling.classList.toggle('open')"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
  <nav>{links}<a class="btn" href="{APPLY}">Apply for coaching</a></nav>
</div></header>"""


FOOTER = f"""<footer class="foot"><div class="wrap">
  <div><img src="/wp-content/uploads/2023/03/logo-nuevo-JV-blanco.png" width="600" height="380" alt="Jacked Vegans" loading="lazy"></div>
  <div><h4>Quick Links</h4><ul>{''.join(f'<li><a href="{h}">{t}</a></li>' for t, h in NAV)}</ul></div>
  <div><h4>Contacts</h4><ul><li><a href="mailto:julian@jackedvegans.com">julian@jackedvegans.com</a></li><li><a href="/privacy-policy/">Privacy Policy</a></li></ul></div>
  <div class="foot__base"><span>© 2026 | JACKED VEGANS | ALL RIGHTS RESERVED</span></div>
</div></footer>"""

SCRIPTS = """<script>
document.addEventListener('click',e=>{const v=e.target.closest('.vid[data-yt],.vid[data-vimeo]');if(!v||v.classList.contains('playing'))return;
const src=v.dataset.yt?`https://www.youtube-nocookie.com/embed/${v.dataset.yt}?autoplay=1&rel=0`:`https://player.vimeo.com/video/${v.dataset.vimeo}?autoplay=1`;
v.classList.add('playing');v.innerHTML=`<iframe src="${src}" allow="autoplay; fullscreen; picture-in-picture" allowfullscreen></iframe>`;});
</script>"""


def ga():
    if PREVIEW:
        return ""
    return f"""<script async src="https://www.googletagmanager.com/gtag/js?id={GA}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag('js',new Date());gtag('config','{GA}');</script>"""


def page(path, seo_head, body, extra_head=""):
    doc = f"""<!doctype html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{seo_head}
<link rel="icon" href="/favicon.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css?v={VERSION}">
{extra_head}{ga()}
</head>
<body>
{header(path)}
<main>
{body}
</main>
{FOOTER}
{SCRIPTS}
</body>
</html>
"""
    doc = doc.replace("{{APPLY}}", APPLY)
    out = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    return out


VERSION = str(int(os.path.getmtime(SRC / "assets/site.css")))

# ------------------------------------------------------------------ pages
# (slug in WordPress, url path, fragment file, extra head)
PAGES = [
    ("jacked-vegans", "/", "home.html",
     '<script src="https://link.msgsndr.com/js/form_embed.js" defer></script>'),
]


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(SRC / "assets", DIST / "assets")
    if (ROOT / "wp-content").exists():
        shutil.copytree(ROOT / "wp-content", DIST / "wp-content")
    for f in (SRC / "static").glob("*") if (SRC / "static").exists() else []:
        shutil.copy(f, DIST / f.name)

    built = []
    for slug, path, frag, extra in PAGES:
        seo = clean_yoast(pages_json[slug]["yoast_head"])
        page(path, seo, (SRC / "pages" / frag).read_text(), extra)
        built.append(path)
    print(f"built {len(built)} pages{' (preview/noindex)' if PREVIEW else ''}")


if __name__ == "__main__":
    build()
