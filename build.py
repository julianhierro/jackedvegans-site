#!/usr/bin/env python3
"""Static build for www.jackedvegans.com.

  python3 build.py            -> dist/ for production (indexable)
  python3 build.py --preview  -> dist/ with noindex everywhere (for the preview URL)

SEO: every page keeps its old URL and its Yoast <head> (title, description,
canonical, OG, schema) taken verbatim from _source/*.json.
"""
import json, re, sys, shutil, html, os, urllib.parse, math
import blocks
from pathlib import Path

ROOT = Path(__file__).parent
SRC, DIST, SOURCE = ROOT / "src", ROOT / "dist", ROOT / "_source"
PREVIEW = "--preview" in sys.argv
# GitHub project-pages preview lives under /jackedvegans-site/, so root links get a prefix there
BASE = "/jackedvegans-site" if PREVIEW else ""
SITE = "https://www.jackedvegans.com"
# "Apply for coaching" = the apply page (apply.jackedvegans.com), same as the Instagram bio button
APPLY = "https://apply.jackedvegans.com/?utm_source=jackedvegans.com&utm_medium=site"
GA = "G-N7XNH6RT7W"

pages_json = {p["slug"]: p for p in json.load(open(SOURCE / "pages.json"))}
posts_json = json.load(open(SOURCE / "posts.json"))

CHALLENGE = "https://challenge.jackedvegans.com/?utm_source=jackedvegans.com&utm_medium=site"
NAV = [("Coaching", "/coaching/"), ("Transformations", "/transformations/"), ("7-Day Challenge", CHALLENGE),
       ("Diet Generator", "/diet-generator/"), ("Blog", "/blog/"), ("About Us", "/about-us/")]
FOOT_NAV = NAV + [("Free Tools", "/free-tools/"), ("Store", "/store/"), ("Contact Us", "/contact-us/")]


def clean_yoast(head: str) -> str:
    head = head.replace("\n<!-- / Yoast SEO plugin. -->", "")
    head = re.sub(r"<!--.*?-->", "", head, flags=re.S)
    if PREVIEW:
        head = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex, nofollow">', head)
    return head.strip()


def override(head, title=None, desc=None):
    """SEO title/description for a page, applied to <title>, og and twitter tags alike."""
    if title:
        t = html.escape(title, quote=True)
        head = re.sub(r"<title>.*?</title>", f"<title>{t}</title>", head, flags=re.S)
        head = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*', lambda m: m.group(1) + t, head)
        head = re.sub(r'("@type":"WebPage"[^{}]*?"name":")[^"]*', lambda m: m.group(1) + title.replace('"', '\\"'), head)
    if desc:
        d = html.escape(desc, quote=True)
        if 'name="description"' in head:
            head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + d, head)
        else:
            head = head.replace("</title>", f'</title>\n<meta name="description" content="{d}">', 1)
        head = re.sub(r'(<meta (?:property="og:description"|name="twitter:description") content=")[^"]*', lambda m: m.group(1) + d, head)
    return head


def new_head(path, title, desc, image="/wp-content/uploads/2023/07/jacked-vegans-slider-2.jpg"):
    """<head> SEO tags for pages that never existed on WordPress."""
    t, d, url = html.escape(title, quote=True), html.escape(desc, quote=True), SITE + path
    robots = "noindex, nofollow" if PREVIEW else "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
    return f"""<title>{t}</title>
<meta name="description" content="{d}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:locale" content="en_US"><meta property="og:type" content="website">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}">
<meta property="og:url" content="{url}"><meta property="og:site_name" content="Jacked Vegans">
<meta property="og:image" content="{SITE}{image}"><meta name="twitter:card" content="summary_large_image">"""


def crumbs_ld(trail):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(trail)]}


def crumbs_html(trail, dark=False):
    parts = [f'<a href="{u}">{html.escape(n)}</a>' for n, u in trail[:-1]] + [f"<b>{html.escape(trail[-1][0])}</b>"]
    return f'<nav class="crumbs{" crumbs--dark" if dark else ""} wrap" aria-label="Breadcrumb">' + "<span>/</span>".join(parts) + "</nav>"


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
  <div><h4>Quick Links</h4><ul>{''.join(f'<li><a href="{h}">{t}</a></li>' for t, h in FOOT_NAV)}</ul></div>
  <div><h4>Contacts</h4><ul><li><a href="mailto:julian@jackedvegans.com">julian@jackedvegans.com</a></li><li><a href="/privacy-policy/">Privacy Policy</a></li></ul></div>
  <div class="foot__base"><span>© 2026 | JACKED VEGANS | ALL RIGHTS RESERVED</span></div>
</div></footer>"""

SCRIPTS = """<script>
document.addEventListener('click',e=>{const v=e.target.closest('.vid[data-yt],.vid[data-vimeo]');if(!v||v.classList.contains('playing'))return;
const src=v.dataset.yt?`https://www.youtube-nocookie.com/embed/${v.dataset.yt}?autoplay=1&rel=0`:`https://player.vimeo.com/video/${v.dataset.vimeo}?autoplay=1`;
v.classList.add('playing');v.innerHTML=`<iframe src="${src}" allow="autoplay; fullscreen; picture-in-picture" allowfullscreen></iframe>`;});
(()=>{const g=[...document.querySelectorAll('.bam .ba__i img')];if(!g.length)return;let i=0;
const lb=document.createElement('div');lb.className='lb';lb.innerHTML='<button class="lb__x" aria-label="Close">×</button><button class="lb__p" aria-label="Previous">‹</button><img alt=""><button class="lb__n" aria-label="Next">›</button>';document.body.append(lb);
const im=lb.querySelector('img'),show=n=>{i=(n+g.length)%g.length;const k=i,big=g[i].src.replace('w_600','w_1200');im.src=g[i].src;im.alt=g[i].alt;lb.classList.add('open');if(big!==g[i].src){const p=new Image();p.onload=()=>{if(i===k)im.src=big};p.src=big}};
g.forEach((x,n)=>x.parentElement.addEventListener('click',()=>show(n)));
lb.addEventListener('click',e=>{if(e.target===lb||e.target.closest('.lb__x'))lb.classList.remove('open');if(e.target.closest('.lb__p'))show(i-1);if(e.target.closest('.lb__n'))show(i+1)});
addEventListener('keydown',e=>{if(!lb.classList.contains('open'))return;if(e.key==='Escape')lb.classList.remove('open');if(e.key==='ArrowLeft')show(i-1);if(e.key==='ArrowRight')show(i+1)})})();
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


_fid = [0]


def form_html(key, mods=""):
    fields, button = FORMS[key]
    _fid[0] += 1  # several forms can sit on one page; keep label/input ids unique
    fields = fields.replace('for="f-', f'for="f{_fid[0]}-').replace('id="f-', f'id="f{_fid[0]}-')
    cls = " ".join(f"form--{m}" for m in mods.split(",") if m)
    btn = f'<button class="btn" type="submit">{button}</button>'
    if "inline" in mods:  # button sits in the same row as the fields
        fields = fields[: fields.rfind("</div>")] + btn + "</div>"
        btn = ""
    return (f'<form class="form {cls}" data-jvform="{key}" novalidate>{fields}{HP}'
            f'{btn}<p class="form__msg" role="status" aria-live="polite"></p></form>')


def ways_html():
    """7-Day Challenge + Diet Generator + latest posts. Words come from those pages."""
    posts = load_posts()[:3]
    def mini_item(p):
        img = f'<img src="{p["cover"]}" alt="" loading="lazy">' if p["cover"] else "<span></span>"
        return f'<a href="/{p["slug"]}/">{img}<span>{html.escape(p["title"])}</span></a>'
    mini = "".join(mini_item(p) for p in posts)
    return f"""<div class="ways">
  <a class="way way--challenge" href="{CHALLENGE}">
    <div><span class="eyebrow" style="color:#7dd68f">New: 7-Day High Protein Vegan Challenge</span>
    <q>Give me 7 days and I'll build you a <span class="hl">high protein</span> plant-based diet you'll love eating</q></div>
    <img src="/assets/challenge-stack.webp" alt="7-Day High Protein Vegan Challenge" loading="lazy">
    <span class="btn">Get the challenge →</span>
  </a>
  <a class="way way--calc" href="/diet-generator/"><span class="eyebrow" style="color:#d9f2de">Free Tools</span><h3>Vegan Calorie Calculator</h3><span class="btn">Go to our calculator</span></a>
  <div class="way way--blog"><h3>Read Blog</h3><div class="mini-posts">{mini}</div><a class="btn" href="/blog/">Read Blog</a></div>
</div>"""


POPUP = """<div class="pop" id="pop" role="dialog" aria-modal="true" aria-label="Free 7-day mini-course">
  <div class="pop__box"><button class="pop__x" type="button" aria-label="Close">×</button>
    <div class="pop__img"></div>
    <div class="pop__body"><span class="eyebrow">Free 7-day mini-course</span>
      <h3>Unlock the Secrets to a Powerful Vegan Body Now</h3>
      <p>Transform your body with our free 7-day mini-course, exclusively designed for plant-based warriors.</p>
      {{FORM:mini-course}}</div></div></div>
<script>
(() => {
  const pop = document.getElementById("pop"), KEY = "jv_pop_seen";
  if (!pop) return;
  const seen = () => localStorage.getItem(KEY) || sessionStorage.getItem(KEY);
  const open = () => { if (seen() || document.querySelector("form.is-done")) return; pop.classList.add("open"); sessionStorage.setItem(KEY, 1); };
  const close = () => pop.classList.remove("open");
  pop.addEventListener("click", (e) => { if (e.target === pop || e.target.closest(".pop__x")) close(); });
  document.addEventListener("keydown", (e) => e.key === "Escape" && close());
  setTimeout(open, 12000);                                   // after 12 seconds
  addEventListener("scroll", function s() { if (scrollY > document.body.scrollHeight * 0.45) { open(); removeEventListener("scroll", s); } }, { passive: true });
  document.addEventListener("mouseout", (e) => { if (!e.relatedTarget && e.clientY < 5) open(); }); // leaving the page (desktop)
  pop.addEventListener("submit", () => localStorage.setItem(KEY, 1));
})();
</script>"""

STICKY = """<div class="stickybar" id="stickybar"><span>Free 7-day mini-course</span><a class="btn" href="#mini-course">Sign Up</a></div>
<script>(() => { const b = document.getElementById("stickybar"), t = document.getElementById("mini-course"); if (!b || !t) return;
new IntersectionObserver(([e]) => b.classList.toggle("show", !e.isIntersecting && scrollY > 400)).observe(t);
addEventListener("scroll", () => { if (scrollY < 400) b.classList.remove("show"); }, { passive: true }); })();</script>"""


ORG_LD = json.dumps({
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "Organization", "@id": SITE + "/#organization", "name": "Jacked Vegans", "alternateName": "Jacked Vegans Academy",
         "url": SITE + "/", "logo": SITE + "/wp-content/uploads/2023/08/jackedvegans-logo-seo.png",
         "description": "Jacked Vegans is a health and fitness coaching program designed to help vegans shred fat, build muscle, tone up, and look better naked.",
         "founder": {"@id": SITE + "/#julian"},
         "sameAs": ["https://www.instagram.com/julianhierro/", "https://www.facebook.com/julianhierro89/",
                    "https://www.youtube.com/channel/UCjEVXgzd5PWkgWkxkTauHqQ"],
         "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "url": SITE + "/contact-us/"}},
        {"@type": "Person", "@id": SITE + "/#julian", "name": "Julian Hierro", "jobTitle": "CEO of Jacked Vegans Academy",
         "worksFor": {"@id": SITE + "/#organization"}, "url": SITE + "/about-us/", "sameAs": ["https://www.instagram.com/julianhierro/"]},
        {"@type": "Service", "@id": SITE + "/coaching/#service", "name": "Vegan Fitness Coaching", "serviceType": "1:1 plant-based fitness and nutrition coaching",
         "provider": {"@id": SITE + "/#organization"}, "url": SITE + "/coaching/", "areaServed": "Worldwide",
         "description": "Our coaching is built on five key pillars: Nutrition, Training, Accountability, Sustainability and Lifestyle Change."},
    ],
}, ensure_ascii=False)


def page(path, seo_head, body, extra_head="", crumbs=None, ld=None):
    for _ in range(3):  # includes may contain includes
        body = re.sub(r"\{\{INCLUDE:([\w.-]+)\}\}", lambda m: (SRC / "pages" / m.group(1)).read_text(), body)
    extra_ld = list(ld or []) + blocks.page_ld(body)
    if crumbs:
        extra_ld.append(crumbs_ld(crumbs))
    show_crumbs = crumbs and "{{NOCRUMBS}}" not in body
    body = body.replace("{{NOCRUMBS}}", "")
    page_ld = (f'<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": extra_ld}, ensure_ascii=False)}</script>'
               if extra_ld else "")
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
<script type="application/ld+json">{ORG_LD}</script>
{page_ld}
{ga()}
</head>
<body>
{header(path)}
<main>
{crumbs_html(crumbs, dark=True) if show_crumbs else ""}
{body}
</main>
{FOOTER}
{SCRIPTS}
</body>
</html>
"""
    doc = re.sub(r"\{\{M:(\w+)(?::([\w,-]+))?\}\}", lambda m: blocks.BLOCKS[m.group(1)](m.group(2) or ""), doc)
    doc = re.sub(r"\{\{POSTS:([\w,-]+)\}\}", lambda m: posts_grid(m.group(1).split(",")), doc)
    doc = doc.replace("{{CALC_FAQ}}", blocks.faq_html(CALC_FAQ))
    doc = doc.replace("{{POPUP}}", POPUP).replace("{{STICKY}}", STICKY)
    if "{{WAYS}}" in doc:
        doc = doc.replace("{{WAYS}}", ways_html())
    doc = re.sub(r"\{\{FORM:([a-z-]+)(?::([a-z,]+))?\}\}", lambda m: form_html(m.group(1), m.group(2) or ""), doc)
    doc = doc.replace("{{APPLY}}", APPLY).replace("{{CHALLENGE}}", CHALLENGE).replace("{{V}}", VERSION)
    if "data-jvform" in doc:
        doc = doc.replace("</body>", f'<script src="/assets/forms.js?v={VERSION}" defer></script>\n</body>')
    if BASE:
        doc = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{BASE}/', doc)
    out = DIST / path.strip("/") / "index.html" if path != "/" else DIST / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    return out


VERSION = str(int(os.path.getmtime(SRC / "assets/site.css")))

# Diet Generator FAQ. Written for the calculator page (Dec 2026); answers describe the generator's own formulas.
CALC_FAQ = [
    ("How many calories should I eat on a vegan diet?",
     "It depends on your bodyweight, height, age, gender and how active you are. The generator works out the calories you burn in a day, then subtracts calories if you want to lose fat or adds calories if you want to gain muscle."),
    ("How much protein do I need on a vegan diet?",
     "The generator sets protein from your bodyweight and body fat: 1 gram per pound of bodyweight when you're lean, stepping down to 0.6 grams per pound at higher body fat. Our 24 favorite plant-based protein sources make that easy to hit."),
    ("How fast will I lose weight?",
     "When you pick Lose, your calories are set to lose about 1% of your bodyweight per week. For a fat loss phase, aim to lose 5% to 10% of your bodyweight."),
    ("How fast should I gain weight to build muscle?",
     "When you pick Gain, your calories are set to gain about 0.5% of your bodyweight per week. For a muscle gain phase, aim to gain 5% to 10% of your total bodyweight."),
    ("What if my carbs come out below 100 grams?",
     "If carbs are below 100, please choose a higher activity level."),
    ("I don't know my body fat percentage. What should I enter?",
     "Tap the body in the reference pictures that looks most like yours and use that number. It doesn't have to be exact."),
    ("Can I use kilograms and centimeters?",
     "Yes. Switch the units to Metric in the first step and enter your weight in kilograms and your height in centimeters."),
]


def posts_grid(slugs):
    by = {p["slug"]: p for p in load_posts()}
    return '<div class="posts">' + "".join(post_card(by[s], "h3") for s in slugs if s in by) + "</div>"


def calc_ld():
    return [{"@type": "WebApplication", "@id": SITE + "/diet-generator/#app", "name": "Jacked Vegans Diet Generator (Vegan Calorie Calculator)",
             "url": SITE + "/diet-generator/", "applicationCategory": "HealthApplication", "operatingSystem": "Any",
             "description": "This vegan calorie calculator will tell you how many calories, how much protein, carbs and fats you need to accomplish your goals.",
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": {"@id": SITE + "/#organization"}},
            blocks.faq_ld(CALC_FAQ)]


# ------------------------------------------------------------------ pages
# (slug in WordPress, url path, fragment file, extra head)
# (slug in WordPress, url path, fragment file, breadcrumb name, SEO title override, extra JSON-LD)
PAGES = [
    ("jacked-vegans", "/", "home.html", None, None, None),
    ("coaching", "/coaching/", "coaching.html", "Vegan Fitness Coaching", None, None),
    ("about-us", "/about-us/", "about-us.html", "About Us", None, None),
    ("diet-generator", "/diet-generator/", "diet-generator.html", "Diet Generator",
     "Vegan Calorie Calculator: Free Macro & Diet Generator | Jacked Vegans", "calc"),
    ("free-tools", "/free-tools/", "free-tools.html", "Free Tools", None, None),
    ("contact-us", "/contact-us/", "contact-us.html", "Contact Us", None, None),
    ("privacy-policy", "/privacy-policy/", "privacy-policy.html", "Privacy Policy", None, None),
]
# Pages that never existed on WordPress: (path, fragment, breadcrumb, title, description, share image)
NEW_PAGES = [
    ("/transformations/", "transformations.html", "Transformations",
     "Vegan Before and After Transformations | Jacked Vegans",
     "Client Results. You're Next! Jacked Vegans client before and after photos, video testimonials and Trustpilot reviews from vegans who lost fat and built muscle on a plant-based diet.",
     "/wp-content/uploads/2023/06/jackedvengas-clients-transformations.jpg"),
    ("/media-team/", "media-team.html", "Media Team",
     "Jacked Vegans Media Team",
     "Jacked Vegans Media Team.",
     "/wp-content/uploads/2023/07/jacked-vegans-slider-2.jpg"),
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
"/calculator/": "/diet-generator/", "/privacy-policy-2/": "/privacy-policy/",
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
    shutil.rmtree(DIST / "assets" / "data", ignore_errors=True)
    if (ROOT / "wp-content").exists():
        copy_images(ROOT / "wp-content", DIST / "wp-content")
    for f in (SRC / "static").glob("*") if (SRC / "static").exists() else []:
        shutil.copy(f, DIST / f.name)

    built = []
    for slug, path, frag, crumb, title, ld in PAGES:
        seo = override(clean_yoast(pages_json[slug]["yoast_head"]), title)
        page(path, seo, (SRC / "pages" / frag).read_text(),
             crumbs=[("Home", "/"), (crumb, path)] if crumb else None, ld=calc_ld() if ld == "calc" else None)
        built.append(path)
    for path, frag, crumb, title, desc, img in NEW_PAGES:
        page(path, new_head(path, title, desc, img), (SRC / "pages" / frag).read_text(), crumbs=[("Home", "/"), (crumb, path)])
        built.append(path)
    for v, name in (("a", "Split-screen squeeze"), ("b", "Course syllabus"), ("c", "Proof first + popup"),
                    ("b1", "Syllabus, dark timeline"), ("b2", "Syllabus, sticky form"), ("b3", "Syllabus, inbox preview")):
        page(f"/home-{v}/", f'<title>Home option {v.upper()}: {name} | Jacked Vegans</title><meta name="robots" content="noindex, nofollow">',
             (SRC / "pages" / f"home-{v}.html").read_text())
    built += build_blog()
    built += build_store()
    build_redirects()
    build_meta(built)
    print(f"built {len(built)} pages, {len(REDIRECTS)} redirects{' (preview/noindex)' if PREVIEW else ''}")


# ------------------------------------------------------------------ images
CACHE = ROOT / ".imgcache"


def copy_images(src, dst):
    """Copy wp-content, shrinking heavy photos (same path and format, so every old URL still works)."""
    from PIL import Image
    n = saved = 0
    for f in src.rglob("*"):
        if f.is_dir():
            continue
        out = dst / f.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix.lower() not in (".jpg", ".jpeg", ".png") or f.stat().st_size < 180_000:
            shutil.copy(f, out)
            continue
        c = CACHE / f.relative_to(src)
        if not c.exists() or c.stat().st_mtime < f.stat().st_mtime:
            c.parent.mkdir(parents=True, exist_ok=True)
            im = Image.open(f)
            im.thumbnail((1600, 1600))
            if f.suffix.lower() == ".png":
                if im.mode in ("RGBA", "LA", "P"):
                    im.save(c, optimize=True)
                else:
                    im.save(c, optimize=True)
            else:
                im.convert("RGB").save(c, quality=80, optimize=True, progressive=True)
            if c.stat().st_size >= f.stat().st_size:
                shutil.copy(f, c)
        shutil.copy(c, out)
        n += 1
        saved += f.stat().st_size - c.stat().st_size
    print(f"images: {n} heavy files shrunk, {saved / 1e6:.1f} MB saved")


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


def add_toc(h):
    """Give every <h2> an id and return the list for the table of contents."""
    toc, seen = [], set()
    def sub(m):
        text = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if not text:
            return m.group(0)
        i = slugify(text)[:60] or "s"
        while i in seen:
            i += "-2"
        seen.add(i)
        toc.append((i, text))
        return f'<h2{m.group(1)} id="{i}">{m.group(2)}</h2>'
    h = re.sub(r"<h2([^>]*)>(.*?)</h2>", lambda m: sub(m) if "id=" not in m.group(1) else m.group(0), h, flags=re.S)
    return h, toc


def build_blog():
    posts = load_posts()
    out = ["/blog/"]
    page("/blog/", clean_yoast(pages_json["blog"]["yoast_head"]), listing("Blog", posts), crumbs=[("Home", "/"), ("Blog", "/blog/")])
    for p in posts:
        cover = (f'<div class="article-cover"><img src="{p["cover"]}" alt="{html.escape(p["cover_alt"] or p["title"])}" fetchpriority="high"></div>'
                 if p["cover"] else "")
        # related: same category first, then newest
        same = [q for q in posts if q["slug"] != p["slug"] and set(q["categories"]) & set(p["categories"])]
        related = (same + [q for q in posts if q["slug"] != p["slug"] and q not in same])[:3]
        ig = '<script async src="https://www.instagram.com/embed.js"></script>' if p["instagram"] else ""
        tags = "".join(f'<a class="badge" style="background:var(--green-l);color:var(--green-d);text-decoration:none" href="/tag/{slugify(t)}/">{html.escape(t)}</a> '
                       for t in p["tags"])
        by = (" · " + html.escape(p["author"])) if p["author"] else ""
        # WordPress posts used <h1> for section headings; one H1 per page is the title
        body_html = re.sub(r"<(/?)h1\b", r"<\1h2", p["html"])
        body_html, toc = add_toc(body_html)
        words = len(re.sub(r"<[^>]+>", " ", p["html"]).split())
        mins = max(1, math.ceil(words / 230))
        toc_html = (f'<details class="toc" open><summary>In this article</summary><ol>{"".join(f"<li><a href=#{i}>{html.escape(t)}</a></li>" for i, t in toc)}</ol></details>'
                    if len(toc) >= 3 else "")
        body = f"""<article>
<header class="article-hero"><div class="wrap narrow"><span class="eyebrow"><a href="/blog/" style="color:inherit;text-decoration:none">Blog</a></span>
<h1>{html.escape(p["title"])}</h1><p class="article-meta">{fmt_date(p["date"])}{by} · {mins} min read</p></div></header>
<div class="wrap narrow">{cover}
{toc_html}
<div class="prose" style="padding:40px 0 0">{body_html}</div>
<p class="mt">{tags}</p>
<aside class="calc-cta"><div><span class="eyebrow">Free Tools · Diet Generator</span><h3>Vegan Calorie Calculator</h3>
<p>This vegan calorie calculator will tell you how many calories, how much protein, carbs and fats you need to accomplish your goals.</p></div>
<a class="btn" href="/diet-generator/">Go to our calculator</a></aside>
<div class="cta-box"><h3>Unlock the Secrets to a Powerful Vegan Body Now</h3><p>Transform your body with our free 7-day mini-course, exclusively designed for plant-based warriors.</p>
<div class="cta-form">{{{{FORM:mini-course}}}}</div></div>
<aside class="author"><img src="/assets/m/julian-hierro.webp" alt="Julian Hierro" width="120" height="120" loading="lazy">
<div><span class="eyebrow">Founder &amp; CEO · Vegan for the Animals</span><h3>Julian Hierro</h3>
<p>I’m Julian, founder of Jacked Vegans Academy, and I’m here to tell you that the journey to building your best body doesn’t have to come at the cost of your values.</p>
<a href="/about-us/">About Us</a> · <a href="/coaching/">Vegan Fitness Coaching</a></div></aside>
</div></article>
<section class="sec"><div class="wrap"><h2>Read Blog</h2><div class="posts">{"".join(post_card(q, "h3") for q in related)}</div></div></section>{ig}"""
        page(f"/{p['slug']}/", clean_yoast(p["yoast_head"]), body,
             crumbs=[("Home", "/"), ("Blog", "/blog/"), (html.unescape(p["title"]), f"/{p['slug']}/")])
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
    page("/store/", clean_yoast(pages_json["store"]["yoast_head"]), crumbs=[("Home", "/"), ("Store", "/store/")], body=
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
        bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai",
                "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot", "Bingbot"]
        rules = "".join(f"User-agent: {b}\nAllow: /\n\n" for b in bots)
        (DIST / "robots.txt").write_text(f"User-agent: *\nDisallow: /home-a/\nDisallow: /home-b/\nDisallow: /home-c/\nDisallow: /home-b1/\nDisallow: /home-b2/\nDisallow: /home-b3/\n\n{rules}Sitemap: {SITE}/sitemap.xml\n")
        (DIST / "CNAME").write_text("www.jackedvegans.com\n")
    write_llms_txt()
    import datetime
    today = datetime.date.today().isoformat()
    mod = {f"/{p['slug']}/": (p.get("modified") or p["date"])[:10] for p in load_posts()}
    urls = "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{mod.get(p, today)}</lastmod></url>" for p in sorted(set(paths)))
    (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>')
    # Yoast's old sitemap addresses -> same new sitemap (Search Console may still have them)
    for old in ("sitemap_index.xml", "post-sitemap.xml", "page-sitemap.xml", "product-sitemap.xml"):
        shutil.copy(DIST / "sitemap.xml", DIST / old)
    page("/404/", '<title>Page not found | Jacked Vegans</title><meta name="robots" content="noindex">',
         '<section class="phero"><div class="wrap"><span class="eyebrow">404</span><h1>Jacked Vegans</h1>'
         '<p class="mt"><a class="btn" href="/">Jacked Vegans</a> <a class="btn" href="/blog/">Blog</a> <a class="btn" href="/coaching/">Coaching</a></p></div></section>')
    shutil.move(DIST / "404" / "index.html", DIST / "404.html")
    (DIST / "404").rmdir()



def write_llms_txt():
    """Plain-text map of the site for AI assistants (llmstxt.org). Wording comes from the site's own pages."""
    posts = load_posts()
    lines = [
        "# Jacked Vegans",
        "",
        "> Jacked Vegans is a health and fitness coaching program designed to help vegans shred fat, build muscle, tone up, and look better naked.",
        "",
        "Jacked Vegans Academy is one of the fastest growing vegan fitness program in the world. Vegans join the Jacked Vegans Academy for its powerful online community, science-based principles, easy-to-follow programs, and innovative 1-on-1 coaching.",
        "Founder and CEO: Julian Hierro. Coaches: Eileen R. and Gigo (Gilian) (OmTwiins), Amber Richards, Marshall Fent, Will Brooks, Kyma Ganzer.",
        "",
        "## Coaching",
        f"- [Vegan Fitness Coaching]({SITE}/coaching/): 1:1 coaching built on five pillars (Nutrition, Training, Accountability, Sustainability, Lifestyle Change), with a personalized nutrition plan, a tailored training program with demo videos, daily check-ins, 1:1 messaging with your coach, weekly group calls and a VIP community of over 300 Jacked Vegans.",
        f"- [About Us]({SITE}/about-us/): the team and what Jacked Vegans stands for.",
        f"- [Transformations]({SITE}/transformations/): client before and after photos, video testimonials and Trustpilot reviews (Kyma, Chris, Liz, Ramien and more).",
        "- [Apply for coaching](https://apply.jackedvegans.com/): book a free 20 min call.",
        "",
        "## Free resources",
        f"- [Free 7-day mini-course]({SITE}/): Should You Bulk? Or Should You Cut?; Set Up Your Diet To Become A Fat Burning Machine; My Favorite 24 Plant-based Protein Sources; Keto? Fasting? South Beach? Detoxes? What should YOU do?; Supplements that Actually Matter; 1610+ Grams Of Protein Julian's Sample Meal Plan.",
        f"- [Diet Generator]({SITE}/diet-generator/): free vegan calorie and macro calculator (protein, carbs, fats, calories and a per-meal split).",
        "",
        "## Programs and products",
        "- [7-Day High Protein Vegan Challenge](https://challenge.jackedvegans.com/): a 7-day challenge that shows you exactly how much protein and how many calories your body needs, then helps you build delicious vegan meals that hit those numbers.",
        f"- [Store]({SITE}/store/): Jacked Vegans High Protein Cookbook; Unlock Your Body's Potential To Build Muscle And Lose Fat Eating Nothing But Plants.",
        "",
        "## Blog",
    ] + [f"- [{p['title']}]({SITE}/{p['slug']}/)" for p in posts]
    (DIST / "llms.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build()
