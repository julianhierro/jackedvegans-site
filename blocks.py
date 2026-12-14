"""Reusable page sections built from src/data/material.json (Julian's apply-page copy, verbatim).

In a page fragment write {{M:name}} or {{M:name:arg}}; build.py swaps in the HTML.
Sections that carry structured data (FAQ, reviews, videos) also add JSON-LD to the page.
"""
import html, json
from pathlib import Path

M = json.load(open(Path(__file__).parent / "src" / "data" / "material.json"))
e = html.escape
TEAM_INTRO = "Our team isn’t just made up of fitness enthusiasts"


def coaches():
    out = []
    for c in M["coaches"]:
        bio = [b for b in c["bio"] if not b.startswith(TEAM_INTRO)]
        bio = [b[:-2] if b.endswith(" I") else b for b in bio]  # a sentence Julian cut short on the apply page
        out.append({**c, "bio": bio})
    return out


def head(kicker, title, lead="", center=True, hl=None):
    t = e(title)
    if hl and hl in title:
        t = t.replace(e(hl), f'<span class="hl">{e(hl)}</span>')
    return (f'<div class="{"sec__head" if center else "head"}"><span class="kick">{e(kicker)}</span><h2>{t}</h2>'
            + (f'<p class="lead">{e(lead)}</p>' if lead else "") + "</div>")


def b_results(arg=""):
    cards = "".join(
        f'<article class="rc"><div class="rc__img"><img src="{r["img"]}" alt="{e(r["alt"])}" loading="lazy" width="700" height="520"></div>'
        f'<div class="rc__body"><span class="rc__tag">{e(r["tag"])}</span><h3>{e(r["title"])}</h3><p>{e(r["facts"])}</p></div></article>'
        for r in M["results"])
    more = '' if arg == "nolink" else '<p class="center mt"><a class="btn btn--dark" href="/transformations/">Client Results. You\'re Next!</a></p>'
    return f'<div class="results">{cards}</div>{more}'


def b_solution(arg=""):
    s, ev = M["solution"], M["even_if"]
    fam = "".join(f'<li><b>{e(i["t"])}</b><span>{e(i["d"])}</span></li>' for i in s["familiar"])
    get = "".join(f"<li>{e(i)}</li>" for i in s["get"])
    evi = "".join(f'<li><b>{e(i["t"])}</b><span>{e(i["d"])}</span></li>' for i in ev["items"])
    return f"""<div class="sol">
  <div class="sol__intro"><span class="kick">{e(s["kicker"])}</span><h2>{e(s["title"])}</h2><p class="lead">{e(s["intro"])}</p></div>
  <div class="sol__cols">
    <div class="sol__col sol__col--bad"><h3>Sound Familiar?</h3><ul>{fam}</ul></div>
    <div class="sol__col sol__col--good"><h3>What you get</h3><ul class="ticks">{get}</ul><a class="btn" href="{{{{APPLY}}}}">Apply for coaching</a></div>
  </div>
  <div class="sol__even"><span class="kick">{e(ev["kicker"])}</span><h3>{e(ev["title"])}</h3><ul>{evi}</ul></div>
</div>"""


def b_pillars(arg=""):
    h = M["pillars_head"]
    items = "".join(f'<div class="pil"><b>{e(p["n"])}</b><h3>{e(p["t"])}</h3><p>{e(p["d"])}</p></div>' for p in M["pillars"])
    return head(h["kicker"], h["title"], h["lead"], hl="Lasting Transformation") + f'<div class="pils">{items}</div>'


def b_included(arg=""):
    h = M["included_head"]
    items = "".join(f'<div class="inc"><span class="inc__ic" aria-hidden="true">{p["ic"]}</span><div><h3>{e(p["t"])}</h3><p>{e(p["d"])}</p></div></div>'
                    for p in M["included"])
    return head(h["kicker"], h["title"], h["lead"], hl="Your Coaching") + f'<div class="incs">{items}</div>'


def pos_attr(c):
    return f' style="object-position:{c["pos"]}"' if c["pos"] else ""


def b_coaches(arg=""):
    h = M["coaches_head"]
    cs = coaches()
    if arg == "cards":  # compact photo grid
        cards = "".join(
            f'<a class="hcoach{" hcoach--lead" if i == 0 else ""}" href="/about-us/#{c["name"].split()[0].lower()}">'
            f'<img src="{c["img"]}" alt="{e(c["name"])}" loading="lazy" width="400" height="500"{pos_attr(c)}>'
            f'<span><b>{e(c["name"])}</b><small>{e(c["role"])}</small></span></a>' for i, c in enumerate(cs))
        return head(h["kicker"], "Meet The Coaches", h["lead"], hl="Coaches") + f'<div class="hcoaches">{cards}</div>'
    if arg == "team":  # About page: Julian has his own section there
        cs = cs[1:]
    cards = ""
    for c in cs:
        pos = f' style="object-position:{c["pos"]}"' if c["pos"] else ""
        bio = "".join(f"<p>{e(b)}</p>" for b in c["bio"])
        q = f'<blockquote>“{e(c["quote"])}”</blockquote>' if c["quote"] else ""
        cards += (f'<article class="coachx" id="{c["name"].split()[0].lower()}"><img src="{c["img"]}" alt="{e(c["name"])}" loading="lazy" width="500" height="600"{pos}>'
                  f'<div><span class="kick">{e(c["role"])}</span><h3>{e(c["name"])}</h3>{bio}{q}</div></article>')
    return head(h["kicker"], "Meet The Coaches", h["lead"], hl="Coaches") + f'<div class="coachxs">{cards}</div>'


def vid_btn(v, label):
    if "vimeo" in v:
        return f'<button class="vid" data-vimeo="{v["vimeo"]}" aria-label="Play: {e(label)}"><img src="{v["thumb"]}" alt="" loading="lazy" width="800" height="450"></button>'
    return f'<button class="vid" data-yt="{v["yt"]}" aria-label="Play: {e(label)}"><img src="{v["thumb"]}" alt="" loading="lazy" width="800" height="450"></button>'


def b_videos(arg=""):
    items = "".join(f'<figure class="vq"><blockquote>“{e(v["quote"])}”<cite>{e(v["name"])}</cite></blockquote>{vid_btn(v, v["name"] + " testimonial")}</figure>'
                    for v in M["videos"])
    return f'<div class="vqs">{items}</div>'


def b_reviews(arg=""):
    items = "".join(f'<figure class="rv"><span class="stars" aria-label="5 stars">★★★★★</span><h3>{e(r["title"])}</h3>'
                    f'<blockquote>“{e(r["text"])}”</blockquote><figcaption>{e(r["name"])} <span>· Trustpilot</span></figcaption></figure>'
                    for r in M["reviews"])
    return f'<div class="rvs">{items}</div>'


def b_ba(arg=""):
    imgs = M["before_after"]
    n = int(arg) if arg.isdigit() else len(imgs)
    tiles = "".join(f'<button class="ba__i" type="button" aria-label="Open client transformation {i + 1}"><img src="{src}" alt="Jacked Vegans client before and after transformation {i + 1}" loading="lazy"></button>'
                    for i, src in enumerate(imgs[:n]))
    return f'<div class="bam">{tiles}</div>'


def b_retreat(arg=""):
    r = M["retreat"]
    return f'<div class="narrow center"><h2>{e(r["title"])}</h2>{vid_btn(r, "Jacked Vegans retreat video")}</div>'


def b_journey(arg=""):
    h, fa = M["journey_head"], M["journey_fast"]
    steps = "".join(f'<div class="jstep"><b>{i + 1}</b><div><span class="kick">{e(s["when"])}</span><h3>{e(s["t"])}</h3><p>{e(s["d"])}</p></div></div>'
                    for i, s in enumerate(M["journey"]))
    return (head(h["kicker"], h["title"], h["lead"], hl="in 48 Hours") + f'<div class="jsteps">{steps}</div>'
            f'<div class="jfast"><span aria-hidden="true">⚡</span><div><b>{e(fa["t"])}</b><span>{e(fa["d"])}</span></div></div>')


def b_call(arg=""):
    c = M["call"]
    ps = "".join(f"<p>{e(p)}</p>" for p in c["paras"])
    return (f'<div class="callbox"><div><span class="kick">{e(c["kicker"])}</span><h2>{e(c["title"])}</h2>{ps}</div>'
            f'<div class="callbox__cta"><a class="btn" href="{{{{APPLY}}}}">{e(M["final"]["button"])} →</a></div></div>')


def b_fit(arg=""):
    h, f = M["fit_head"], M["fit"]
    yes = "".join(f"<li>{e(i)}</li>" for i in f["yes"])
    no = "".join(f"<li>{e(i)}</li>" for i in f["no"])
    return (head(h["kicker"], h["title"], h["lead"], hl="For You?") +
            f'<div class="fit"><div class="fit__c fit__c--yes"><h3>{e(f["yes_t"])}</h3><ul>{yes}</ul></div>'
            f'<div class="fit__c fit__c--no"><h3>{e(f["no_t"])}</h3><ul>{no}</ul></div></div><p class="lead center" style="margin:26px auto 0">{e(f["close"])}</p>')


def faq_html(items):
    return "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in items)


def faq_ld(items):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def b_faq(arg=""):
    h = M["faq_head"]
    items = [(x["q"], x["a"]) for x in M["faq"]]
    return head(h["kicker"], h["title"]) + f'<div class="faq">{faq_html(items)}</div>'


def b_final(arg=""):
    f = M["final"]
    return f'<div class="narrow center"><h2>{e(f["line"])}</h2><p class="mt"><a class="btn" href="{{{{APPLY}}}}">{e(f["button"])} →</a></p></div>'


BLOCKS = {k[2:]: v for k, v in globals().items() if k.startswith("b_")}


def page_ld(doc):
    """Extra structured data for the blocks a page uses."""
    out = []
    if "{{M:faq" in doc:
        out.append(faq_ld([(x["q"], x["a"]) for x in M["faq"]]))
    return out
