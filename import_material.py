#!/usr/bin/env python3
"""Pull Julian's approved copy, photos, reviews and FAQs from the apply page
(~/jv-apply/index.html, live at apply.jackedvegans.com) into src/data/material.json.

Every word is taken as-is from that page (Julian published his edits there on
2026-12-10). Re-run this after he changes the apply page:  python3 import_material.py
"""
import json, re, shutil
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
APPLY = Path.home() / "jv-apply"
OUT = ROOT / "src" / "data" / "material.json"
ASSETS = ROOT / "src" / "assets" / "m"

soup = BeautifulSoup((APPLY / "index.html").read_text(), "html.parser")
for el in soup.find_all(attrs={"hidden": True}):
    el.decompose()
secs = [s for s in soup.find_all("section") if not s.find_parent("section")]


def by_heading(text):
    for s in secs:
        if text.lower() in s.get_text(" ", strip=True).lower():
            return s
    raise SystemExit(f"section not found: {text}")


def txt(el):
    return el.get_text(" ", strip=True) if el else ""


def inner(el):
    return el.decode_contents().strip() if el else ""


def asset(src):
    """Local apply-page assets get copied into the site; remote (Cloudinary) URLs stay as they are."""
    src = src.split("?")[0]
    if src.startswith("http"):
        return src
    f = APPLY / src
    dest = ASSETS / f.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(f, dest)
    return f"/assets/m/{f.name}"


m = {}

s = by_heading("Client Results. You're Next")
m["results"] = [{"img": asset(a.img["src"]), "alt": a.img.get("alt", ""), "tag": txt(a.select_one(".tag")),
                 "title": txt(a.h3), "facts": txt(a.p)} for a in s.select("article.rc")]

s = by_heading("Everything a Vegan Needs To Get Fit")
ph = s.select(".phase")
m["solution"] = {"kicker": txt(ph[0].select_one(".num")), "title": txt(ph[0].h3), "intro": txt(ph[0].p),
                 "familiar": [{"t": txt(li.b), "d": txt(li.span)} for li in ph[0].select(".col.bad li")],
                 "get": [txt(li) for li in ph[0].select(".col.good li")]}
m["even_if"] = {"kicker": txt(ph[1].select_one(".num")), "title": txt(ph[1].h3),
                "items": [{"t": txt(li.b), "d": txt(li.span)} for li in ph[1].select("li")]}

s = by_heading("Meet The Coaches")
m["coaches_head"] = {"kicker": txt(s.select_one(".kicker")), "lead": txt(s.select_one(".lead"))}
m["coaches"] = []
for a in s.select("article.coach"):
    paras = []
    for p in a.select(".coach-body > p"):
        paras += [re.sub(r"\s+", " ", x).strip() for x in re.split(r"<br\s*/?>\s*<br\s*/?>", inner(p))]
    m["coaches"].append({"name": txt(a.h3), "role": txt(a.select_one(".role")), "img": asset(a.img["src"]),
                         "pos": (re.search(r"object-position:([^;\"]+)", a.img.get("style", "")) or [None, ""])[1],
                         "bio": [p for p in paras if p], "quote": txt(a.blockquote).strip('"“”')})

s = by_heading("5 Pillars of")
m["pillars_head"] = {"kicker": txt(s.select_one(".kicker")), "title": txt(s.h2), "lead": txt(s.select_one(".lead"))}
m["pillars"] = [{"n": txt(p.select_one(".n")), "t": txt(p.h3), "d": txt(p.p)} for p in s.select(".pillar")]

s = by_heading("What's Included in")
m["included_head"] = {"kicker": txt(s.select_one(".kicker")), "title": txt(s.h2), "lead": txt(s.select_one(".lead"))}
m["included"] = [{"ic": txt(i.select_one(".ic")), "t": txt(i.h3), "d": txt(i.p)} for i in s.select(".inc-item")]

s = by_heading("Client Result")
for x in secs:
    if x.select_one("#ba"):
        s = x
m["before_after"] = [asset(i["src"]) for i in s.select("#ba img")]
m["videos"] = []
for f in s.select("figure.vid"):
    b = f.select_one("button.vfac")
    name = txt(f.select_one(".vq span"))
    q = f.select_one(".vq")
    q.span.decompose()
    src = b["data-src"]
    vid = {"quote": txt(q).strip("“”\""), "name": name, "thumb": asset(b.img["src"])}
    if "vimeo" in src:
        vid["vimeo"] = src.rsplit("/", 1)[1]
    else:
        vid["yt"] = re.search(r"embed/([\w-]+)", src).group(1)
    m["videos"].append(vid)
m["reviews"] = [{"title": txt(f.h3), "text": txt(f.blockquote).strip('"“”'),
                 "name": txt(f.figcaption).replace("· Trustpilot", "").strip()} for f in s.select("figure.q")]

s = by_heading("Check Out Our In Person Vegan Retreats")
b = s.select_one("button.vfac")
m["retreat"] = {"title": txt(s.h2), "yt": re.search(r"embed/([\w-]+)", b["data-src"]).group(1), "thumb": asset(b.img["src"])}

s = by_heading("in 48 Hours")
m["journey_head"] = {"kicker": txt(s.select_one(".kicker")), "title": txt(s.h2), "lead": txt(s.select_one(".lead"))}
m["journey"] = [{"when": txt(x.select_one(".when")), "t": txt(x.h3), "d": txt(x.p)} for x in s.select(".step")]
fast = s.select_one(".fast")
m["journey_fast"] = {"t": txt(fast.b), "d": txt(fast.b.find_next_sibling("span"))}

s = by_heading("Book a free 20 min call")
for x in secs:
    if x.get("id") == "apply":
        s = x
m["call"] = {"kicker": txt(s.select_one(".kicker")) or "Free Consultation", "title": "Book a free 20 min call",
             "paras": [txt(p) for p in s.find_all("p") if len(txt(p)) > 40]}

s = by_heading("Fit Check")
m["fit_head"] = {"kicker": txt(s.select_one(".kicker")), "title": txt(s.h2), "lead": txt(s.select_one(".lead"))}
m["fit"] = {"yes_t": txt(s.select_one(".col.good h4")), "yes": [txt(li) for li in s.select(".col.good li")],
            "no_t": txt(s.select_one(".col.bad h4")), "no": [txt(li) for li in s.select(".col.bad li")],
            "close": txt(s.select(".lead")[-1])}

s = by_heading("Frequently Asked Questions")
m["faq_head"] = {"kicker": txt(s.select_one(".kicker")), "title": txt(s.h2)}
m["faq"] = [{"q": txt(d.summary), "a": txt(d.p)} for d in s.select("details")]

s = [x for x in secs if "final" in (x.get("class") or [])][0]
m["final"] = {"line": txt(s.find(["h2", "p"])), "button": txt(s.select_one("a")).replace("→", "").strip()}

hero = soup.select_one(".hero, header.hero, section.hero") or soup
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(m, ensure_ascii=False, indent=1))
print({k: (len(v) if isinstance(v, list) else "·") for k, v in m.items()})
