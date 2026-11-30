#!/usr/bin/env python3
"""Static build for www.jackedvegans.com.

  python3 build.py            -> dist/ for production (indexable)
  python3 build.py --preview  -> dist/ with noindex everywhere (for the preview URL)

SEO: every page keeps its old URL and its Yoast <head> (title, description,
canonical, OG, schema) taken verbatim from _source/*.json.
"""
import json, re, sys, shutil, html, os, urllib.parse
from pathlib import Path

ROOT = Path(__file__).parent
SRC, DIST, SOURCE = ROOT / "src", ROOT / "dist", ROOT / "_source"
PREVIEW = "--preview" in sys.argv
# GitHub project-pages preview lives under /jackedvegans-site/, so root links get a prefix there
BASE = "/jackedvegans-site" if PREVIEW else ""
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


HP = '<div class="hp" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>'


def field(name, label, typ="text", req=True, auto=""):
    star = "*" if req else ""
    r = " required" if req else ""
    a = f' autocomplete="{auto}"' if auto else ""
    if typ == "textarea":
        return f'<div class="field"><label for="f-{name}">{label}{star}</label><textarea id="f-{name}" name="{name}"{r}></textarea></div>'
    return f'<div class="field"><label for="f-{name}">{label}{star}</label><input id="f-{name}" name="{name}" type="{typ}"{r}{a}></div>'


# Field labels and button text are taken from the forms on the old site.
FORMS = {
    "mini-course": ('<div class="row">' + field("firstName", "First Name", auto="given-name") + field("email", "Email", "email", auto="email") + "</div>", "Sign Up"),
    "updates": ('<div class="row">' + field("firstName", "First Name", auto="given-name") + field("email", "Email", "email", auto="email") + "</div>", "Sign Up"),
    "contact": ('<div class="row">' + field("name", "Name", auto="name") + field("email", "Email", "email", auto="email") + "</div>"
                + '<div class="row">' + field("phone", "Phone number", "tel", auto="tel") + field("age", "Age", "number", req=False) + "</div>"
                + field("message", "Your message", "textarea"), "Send a message"),
}


def form_html(key):
    fields, button = FORMS[key]
    return (f'<form class="form" data-jvform="{key}" novalidate>{fields}{HP}'
            f'<button class="btn" type="submit">{button}</button><p class="form__msg" role="status" aria-live="polite"></p></form>')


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
{extra_head}
<link rel="stylesheet" href="/assets/site.css?v={VERSION}">
{ga()}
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
    doc = re.sub(r"\{\{FORM:([a-z-]+)\}\}", lambda m: form_html(m.group(1)), doc)
    if "data-jvform" in doc:
        doc = doc.replace("</body>", f'<script src="/assets/forms.js?v={VERSION}" defer></script>\n</body>')
    if BASE:
        doc = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{BASE}/', doc)
    out = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    return out


VERSION = str(int(os.path.getmtime(SRC / "assets/site.css")))

# ------------------------------------------------------------------ pages
# (slug in WordPress, url path, fragment file, extra head)
PAGES = [
    ("jacked-vegans", "/", "home.html", ""),
    ("coaching", "/coaching/", "coaching.html", ""),
    ("about-us", "/about-us/", "about-us.html", ""),
    ("diet-generator", "/diet-generator/", "diet-generator.html", ""),
    ("free-tools", "/free-tools/", "free-tools.html", ""),
    ("contact-us", "/contact-us/", "contact-us.html", ""),
    ("privacy-policy", "/privacy-policy/", "privacy-policy.html", ""),
]

# Old URLs with no real content (theme demo pages, WooCommerce plumbing) -> closest real page.
REDIRECTS = {
    "/help-faqs/": "/contact-us/", "/event-offer/": "/", "/coming-soon/": "/", "/wishlist/": "/store/",
    "/cart/": "/store/", "/checkout/": "/store/", "/my-account/": "/store/", "/login-customizer/": "/",
    "/blog-sidebar/": "/blog/", "/blog-full-width/": "/blog/", "/class-timetable/": "/coaching/",
    "/class/": "/coaching/", "/project/": "/coaching/", "/cms-sidebar-menu/": "/", "/footer/": "/",
    "/category/cardio-fitness/": "/blog/", "/category/gains-muscle/": "/blog/", "/category/martial-arts/": "/blog/",
    "/category/running/": "/blog/", "/category/supple-yoga/": "/blog/",
    # links inside old posts that were already broken on WordPress
    "/transformations/": "/coaching/", "/calculator/": "/diet-generator/", "/privacy-policy-2/": "/privacy-policy/",
    "/blog/healthy-no-bake-vegan-protein-bars/": "/blog/", "/blog/vegan-raspberry-chia-pudding/": "/blog/",
}
for u in open(SOURCE / "all-urls.txt").read().split():
    path = u.replace(SITE, "")
    for prefix, target in (("/class/", "/coaching/"), ("/project/", "/coaching/"), ("/events/", "/"),
                           ("/cms-sidebar-menu/", "/"), ("/footer/", "/")):
        if path.startswith(prefix):
            REDIRECTS.setdefault(path, target)

# Store: checkout links get filled in once the products are on our Stripe checkout.
# Until then Buy goes to the contact page.
CHECKOUT = {}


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
    built += build_blog()
    built += build_store()
    build_redirects()
    build_meta(built)
    print(f"built {len(built)} pages, {len(REDIRECTS)} redirects{' (preview/noindex)' if PREVIEW else ''}")


# ------------------------------------------------------------------ blog
def fmt_date(iso):
    import datetime
    d = datetime.date.fromisoformat(iso[:10])
    return d.strftime("%B %-d, %Y")


def load_posts():
    posts = [json.load(open(f)) for f in (SRC / "posts").glob("*.json")]
    return sorted(posts, key=lambda p: p["date"], reverse=True)


def post_card(p, h="h2"):
    img = f'<img src="{p["cover"]}" alt="{html.escape(p["cover_alt"] or p["title"])}" loading="lazy">' if p["cover"] else ""
    ex = p["excerpt"]
    ex = (ex[:170].rsplit(" ", 1)[0] + "…") if len(ex) > 170 else ex
    return (f'<a class="pcard" href="/{p["slug"]}/">{img}<div><time datetime="{p["date"][:10]}">{fmt_date(p["date"])}</time>'
            f'<{h}>{html.escape(p["title"])}</{h}><p>{html.escape(ex)}</p></div></a>')


def listing(title, posts, eyebrow="Jacked Vegans"):
    cards = "\n".join(post_card(p) for p in posts)
    return (f'<section class="phero"><div class="wrap"><span class="eyebrow">{eyebrow}</span><h1>{html.escape(title)}</h1></div></section>'
            f'<section class="sec"><div class="wrap"><div class="posts">{cards}</div></div></section>')


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def build_blog():
    posts = load_posts()
    out = ["/blog/"]
    page("/blog/", clean_yoast(pages_json["blog"]["yoast_head"]), listing("Blog", posts))
    for p in posts:
        cover = (f'<div class="article-cover"><img src="{p["cover"]}" alt="{html.escape(p["cover_alt"] or p["title"])}" fetchpriority="high"></div>'
                 if p["cover"] else "")
        related = [q for q in posts if q["slug"] != p["slug"]][:3]
        ig = '<script async src="https://www.instagram.com/embed.js"></script>' if p["instagram"] else ""
        tags = "".join(f'<a class="badge" style="background:var(--green-l);color:var(--green-d);text-decoration:none" href="/tag/{slugify(t)}/">{html.escape(t)}</a> '
                       for t in p["tags"])
        by = (" · " + html.escape(p["author"])) if p["author"] else ""
        body = f"""<article>
<header class="article-hero"><div class="wrap narrow"><span class="eyebrow"><a href="/blog/" style="color:inherit;text-decoration:none">Blog</a></span>
<h1>{html.escape(p["title"])}</h1><p class="article-meta">{fmt_date(p["date"])}{by}</p></div></header>
<div class="wrap narrow">{cover}
<div class="prose" style="padding:48px 0 0">{p["html"]}</div>
<p class="mt">{tags}</p>
<div class="cta-box"><h3>Unlock the Secrets to a Powerful Vegan Body Now</h3><p>Transform your body with our free 7-day mini-course, exclusively designed for plant-based warriors.</p>
<div class="cta-form">{{{{FORM:mini-course}}}}</div></div>
</div></article>
<section class="sec"><div class="wrap"><h2>Read Blog</h2><div class="posts">{"".join(post_card(q, "h3") for q in related)}</div></div></section>{ig}"""
        page(f"/{p['slug']}/", clean_yoast(p["yoast_head"]), body)
        out.append(f"/{p['slug']}/")
    # category / tag archives that have posts (they are in the old sitemap)
    for kind, fname, key in (("category", "categories.json", "categories"), ("tag", "tags.json", "tags")):
        for t in json.load(open(SOURCE / fname)):
            name = html.unescape(t["name"])
            items = [p for p in posts if name in p[key]]
            if not t["count"] or not items:
                continue
            path = f"/{kind}/{t['slug']}/"
            page(path, clean_yoast(t["yoast_head"]), listing(name, items, "Blog"))
            out.append(path)
    return out


# ------------------------------------------------------------------ store
def urllib_path(u):
    return urllib.parse.urlparse(u).path


def clean_desc(h):
    from bs4 import BeautifulSoup
    s = BeautifulSoup(h, "html.parser")
    for el in s.find_all(True):
        el.attrs = {k: v for k, v in el.attrs.items() if k in ("href", "src", "alt")}
    for p_ in s.find_all("p"):
        if not p_.get_text(strip=True):
            p_.decompose()
    return str(s)


def build_store():
    prods = json.load(open(SOURCE / "products.json"))
    wp = {p["slug"]: p for p in json.load(open(SOURCE / "products-wp.json"))}
    cards, out = [], []
    for p in prods:
        name = html.unescape(p["name"])
        pr = p["prices"]
        reg, sale = int(pr["regular_price"]) / 100, int(pr["sale_price"] or pr["price"]) / 100
        off = round((1 - sale / reg) * 100) if reg > sale else 0
        price = f'<div class="price">{f"<s>${reg:.2f}</s>" if off else ""}<b>${sale:.2f}</b></div>'
        badge = f'<span class="badge">Sale {off}%</span>' if off else ""
        imgs = [urllib_path(i["src"]) for i in p["images"]]
        imgs = [i for i in imgs if (ROOT / i.lstrip("/")).exists()] or imgs[:1]
        path = f"/product/{p['slug']}/"
        cards.append(f'<a class="prod" href="{path}"><div class="prod__img"><img src="{imgs[0]}" alt="{html.escape(name)}" loading="lazy"></div>'
                     f'<div class="prod__body">{badge}<h2>{html.escape(name)}</h2>{price}<span class="btn" style="align-self:flex-start">View</span></div></a>')
        buy = CHECKOUT.get(p["slug"]) or "/contact-us/"
        thumbs = "".join(f'<img src="{i}" alt="{html.escape(name)}" loading="lazy">' for i in imgs[1:])
        body = f"""<section class="sec"><div class="wrap g2" style="align-items:start">
<div><div class="prod__img" style="border-radius:22px"><img src="{imgs[0]}" alt="{html.escape(name)}" fetchpriority="high"></div>
{f'<div class="thumbs">{thumbs}</div>' if thumbs else ""}</div>
<div><span class="eyebrow"><a href="/store/" style="color:inherit;text-decoration:none">Store</a></span>{badge}
<h1 style="font-size:clamp(32px,4vw,52px);margin-top:12px">{html.escape(name)}</h1>{price}
<p class="mt"><a class="btn" href="{buy}">Buy now</a></p>
<div class="prose mt">{clean_desc(p["description"])}</div></div></div></section>"""
        page(path, clean_yoast(wp[p["slug"]]["yoast_head"]), body)
        out.append(path)
    page("/store/", clean_yoast(pages_json["store"]["yoast_head"]),
         '<section class="phero"><div class="wrap"><span class="eyebrow">Jacked Vegans</span><h1>Store</h1></div></section>'
         f'<section class="sec"><div class="wrap"><div class="products">{"".join(cards)}</div></div></section>')
    return ["/store/"] + out


# ------------------------------------------------------------------ redirects, sitemap, robots, 404
def build_redirects():
    for old, new in REDIRECTS.items():
        out = DIST / old.strip("/") / "index.html"
        if out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        target = BASE + new
        out.write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Redirecting…</title>
<link rel="canonical" href="{SITE}{new}"><meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={target}"><script>location.replace({json.dumps(target)})</script></head>
<body><a href="{target}">Continue</a></body></html>""")


def build_meta(paths):
    if PREVIEW:
        (DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    else:
        (DIST / "robots.txt").write_text(f"User-agent: *\nDisallow:\n\nSitemap: {SITE}/sitemap.xml\n")
        (DIST / "CNAME").write_text("www.jackedvegans.com\n")
    urls = "".join(f"<url><loc>{SITE}{p}</loc></url>" for p in sorted(set(paths)))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    # Yoast's old sitemap addresses -> same new sitemap (Search Console may still have them)
    for old in ("sitemap_index.xml", "post-sitemap.xml", "page-sitemap.xml", "product-sitemap.xml"):
        shutil.copy(DIST / "sitemap.xml", DIST / old)
    page("/404/", '<title>Page not found | Jacked Vegans</title><meta name="robots" content="noindex">',
         '<section class="phero"><div class="wrap"><span class="eyebrow">404</span><h1>Jacked Vegans</h1>'
         '<p class="mt"><a class="btn" href="/">Jacked Vegans</a> <a class="btn" href="/blog/">Blog</a> <a class="btn" href="/coaching/">Coaching</a></p></div></section>')
    shutil.move(DIST / "404" / "index.html", DIST / "404.html")
    (DIST / "404").rmdir()


if __name__ == "__main__":
    build()
