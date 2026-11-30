#!/usr/bin/env python3
"""One-time import: _source/posts.json -> src/posts/<slug>.json (clean HTML) + mirror every image
at its original /wp-content/uploads/ path. Text is copied verbatim; only WordPress/Elementor wrapper
markup, inline styles and empty paragraphs are removed."""
import json, re, html, os, urllib.request, urllib.parse
from pathlib import Path
from bs4 import BeautifulSoup, Comment

ROOT = Path(__file__).parent
OUT = ROOT / "src/posts"
OUT.mkdir(parents=True, exist_ok=True)
SITE = "https://www.jackedvegans.com"
images = set()


def local(url):
    """Mirror an uploads image; return the root-relative path (or the original URL if external)."""
    if not url:
        return url
    u = url.replace("http://", "https://").replace("https://jackedvegans.com", SITE)
    if u.startswith("/wp-content/"):
        u = SITE + u
    if not u.startswith(SITE + "/wp-content/uploads/"):
        return url
    path = urllib.parse.urlparse(u).path
    images.add(path)
    return path


def clean(content):
    s = BeautifulSoup(content, "html.parser")
    for c in s.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()
    # Elementor video widgets -> youtube facade
    for el in s.select("[data-settings]"):
        m = re.search(r'youtu(?:\.be/|be\.com/watch\?v=)([\w-]{11})', html.unescape(el["data-settings"]).replace("\\/", "/"))
        if m:
            b = s.new_tag("button", attrs={"class": "vid", "data-yt": m.group(1), "aria-label": "Play video"})
            b.append(s.new_tag("img", src=f"https://i.ytimg.com/vi/{m.group(1)}/hqdefault.jpg", alt="", loading="lazy"))
            el.replace_with(b)
    for sc in s.find_all(["script", "style", "noscript"]):
        sc.decompose()
    # youtube iframes -> facade (faster page, same video)
    for f in s.find_all("iframe"):
        src = f.get("src") or f.get("data-lazy-src") or f.get("data-src") or ""
        m = re.search(r'youtube(?:-nocookie)?\.com/embed/([\w-]{11})', src)
        if m:
            b = s.new_tag("button", attrs={"class": "vid", "data-yt": m.group(1), "aria-label": f.get("title") or "Play video"})
            b.append(s.new_tag("img", src=f"https://i.ytimg.com/vi/{m.group(1)}/hqdefault.jpg", alt="", loading="lazy"))
            f.replace_with(b)
        else:
            f.attrs = {k: v for k, v in f.attrs.items() if k in ("src", "width", "height", "title", "allow", "allowfullscreen")}
            f["src"] = src
            f["loading"] = "lazy"
    for img in s.find_all("img"):
        src = img.get("data-lazy-src") or img.get("data-src") or img.get("src")
        keep = {"src": local(src), "alt": img.get("alt", ""), "loading": "lazy"}
        for k in ("width", "height"):
            if img.get(k):
                keep[k] = img[k]
        img.attrs = keep
    for a in s.find_all("a"):
        href = a.get("href", "")
        if href.startswith(SITE) or href.startswith("https://jackedvegans.com"):
            p = urllib.parse.urlparse(href)
            if p.path.startswith("/wp-content/uploads/"):
                href = local(href)
            else:
                href = p.path + (("?" + p.query) if p.query else "") + (("#" + p.fragment) if p.fragment else "")
        attrs = {"href": href}
        if a.get("target") == "_blank":
            attrs["target"] = "_blank"
            attrs["rel"] = "noopener"
        if a.get("rel") and "nofollow" in a.get("rel"):
            attrs["rel"] = "nofollow noopener"
        a.attrs = attrs
    # strip wrapper divs / spans and presentational attributes
    for el in s.find_all(["div", "section", "span"]):
        if el.name == "div" and "vid" in (el.get("class") or []):
            continue
        el.unwrap()
    for el in s.find_all(True):
        if el.name in ("img", "a", "iframe", "button"):
            continue
        if el.name == "blockquote" and "instagram-media" in (el.get("class") or []):
            el.attrs = {"class": "instagram-media", **({"data-instgrm-permalink": el["data-instgrm-permalink"]} if el.get("data-instgrm-permalink") else {})}
            continue
        el.attrs = {k: v for k, v in el.attrs.items() if k in ("colspan", "rowspan")}
    for p in s.find_all("p"):
        if not p.get_text(strip=True) and not p.find(["img", "iframe", "button"]):
            p.decompose()
    out = str(s)
    out = re.sub(r"\n\s*\n+", "\n", out).strip()
    return out


for p in json.load(open(ROOT / "_source/posts.json")):
    emb = p.get("_embedded", {})
    fm = (emb.get("wp:featuredmedia") or [{}])[0]
    cover = local(fm.get("source_url")) if fm.get("source_url") else None
    terms = [t for group in emb.get("wp:term", []) for t in group]
    author = (emb.get("author") or [{}])[0].get("name", "")
    rec = {
        "slug": p["slug"],
        "title": html.unescape(p["title"]["rendered"]),
        "date": p["date"],
        "modified": p["modified"],
        "author": author,
        "excerpt": BeautifulSoup(p["excerpt"]["rendered"], "html.parser").get_text(" ", strip=True),
        "cover": cover,
        "cover_alt": fm.get("alt_text", ""),
        "categories": [t["name"] for t in terms if t.get("taxonomy") == "category"],
        "tags": [t["name"] for t in terms if t.get("taxonomy") == "post_tag"],
        "html": clean(p["content"]["rendered"]),
        "instagram": "instagram-media" in p["content"]["rendered"],
        "yoast_head": p["yoast_head"],
    }
    (OUT / f"{p['slug']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))

failed = []
for path in sorted(images):
    dest = ROOT / path.lstrip("/")
    if dest.exists() and dest.stat().st_size:
        continue
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(SITE + urllib.parse.quote(path), headers={"User-Agent": "Mozilla/5.0"})
        dest.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    except Exception as e:
        failed.append((path, str(e)))
print(f"posts done, {len(images)} images, {len(failed)} failed")
for f in failed:
    print("FAILED", *f)
