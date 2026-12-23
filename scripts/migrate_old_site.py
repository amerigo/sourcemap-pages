#!/usr/bin/env python3
"""Moves content from the old Framer site into this site.

Reads the folder made by scripts/export_old_site.sh and writes, for each old piece:
  content/posts/<date>-<slug>.html      the full text, cleaned of Framer markup
  static/assets/images/posts/*.webp     the key image and the images inside the text
  static/assets/images/thumbs/<slug>.webp
  a line in static/_redirects           old address -> new address

Usage:
  python3 scripts/migrate_old_site.py EXPORT_DIR --only urls.txt   pieces listed in urls.txt
  python3 scripts/migrate_old_site.py EXPORT_DIR --all             every piece
  add --dry-run to list what would happen without writing anything.
"""
import argparse, difflib, html, os, re, sys, urllib.parse as U
from datetime import datetime
from bs4 import BeautifulSoup, NavigableString, Comment
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLD = "https://www.sourcemap.com"
TYPES = [("/blog/category/", None), ("/blog/", "blog"), ("/company/news/", "news"),
         ("/customer-stories/", "story"), ("/events/", "event"), ("/webinars-videos-podcasts/", "webinar")]
KEEP = {"p", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "a", "strong", "em", "u", "blockquote", "br", "img",
        "table", "thead", "tbody", "tr", "th", "td", "code", "pre", "sup", "sub", "figure", "figcaption"}
RENAME = {"h1": "h2", "b": "strong", "i": "em"}
VIDEO_HOSTS = ("youtube.com", "youtube-nocookie.com", "youtu.be", "vimeo.com", "sproutvideo.com", "vids.io")


def kind_of(path):
    for prefix, kind in TYPES:
        if path.startswith(prefix) and len(path) > len(prefix):
            return kind
    return None


def slugify(text, limit=64):
    s = U.unquote(text).lower()
    s = re.sub(r"[’'‘]", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if len(s) > limit:
        s = s[:limit].rsplit("-", 1)[0]
    return s


REGULATORY = r"eudr|euflr|eubr|ppwr|csddd|cs3d|cbam|dpp|cbp|ctpat|uflpa|fcc|feoc|pfas|lksg|forced.labou?r|deforestation|regulation|directive|tariff|section.232|section.301|executive.order|eo.14\d+|de.minimis|modern.slavery|due.diligence.act|omnibus|customs|detention|entity.list|\bact\b|\blaws?\b|\brul(e|es|ing)\b|guidance|commission|parliament|trilogue"
INDUSTRY = r"industry|industries|seafood|construction|automotive|\bauto\b|retail|leather|luxury|beauty|furniture|homegoods|pharma|life.sciences|electronics|cocoa|chocolate|fashion|apparel|solar|batter(y|ies).supply"


def topic(text):
    t = text.lower().replace("-", " ")
    if re.search(REGULATORY, t):
        return "regulatory"
    if re.search(INDUSTRY, t):
        return "industry"
    return "insights"


def norm(t):
    return re.sub(r"[^a-z0-9 ]", "", t.lower())


class Images:
    """Copies images out of the export, as webp, once each."""

    def __init__(self, export, dry):
        self.src = os.path.join(export, "files")
        self.dst = os.path.join(ROOT, "static/assets/images/posts")
        self.dry, self.done = dry, {}

    def local(self, url):
        m = re.search(r"framerusercontent\.com/(?:images|assets)/([A-Za-z0-9._%-]+)", url or "")
        if not m:
            return None
        return os.path.join(self.src, m.group(1))

    def put(self, url, max_w=1600):
        """Returns (site path, width, height) or None."""
        f = self.local(url)
        if not f or not os.path.exists(f):
            return None
        if f in self.done:
            return self.done[f]
        base, ext = os.path.splitext(os.path.basename(f))
        try:
            if ext.lower() in (".svg", ".gif"):
                out, size = base + ext.lower(), (None, None)
                if not self.dry:
                    os.makedirs(self.dst, exist_ok=True)
                    with open(f, "rb") as a, open(os.path.join(self.dst, out), "wb") as b:
                        b.write(a.read())
            else:
                im = Image.open(f)
                im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
                if im.width > max_w:
                    im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
                out, size = base + ".webp", im.size
                if not self.dry:
                    os.makedirs(self.dst, exist_ok=True)
                    im.save(os.path.join(self.dst, out), "WEBP", quality=82, method=4)
        except Exception as e:  # an unreadable image is skipped, not fatal
            print(f"  image skipped: {os.path.basename(f)} ({e})", file=sys.stderr)
            return None
        self.done[f] = (f"/assets/images/posts/{out}", size[0], size[1])
        return self.done[f]

    def thumb(self, url, slug):
        f = self.local(url)
        if not f or not os.path.exists(f) or f.lower().endswith((".svg", ".gif")):
            return None
        out = os.path.join(ROOT, "static/assets/images/thumbs", slug + ".webp")
        try:
            im = Image.open(f).convert("RGB")
            w, h = im.size
            scale = max(480 / w, 320 / h)
            im = im.resize((max(480, round(w * scale)), max(320, round(h * scale))), Image.LANCZOS)
            left, top = (im.width - 480) // 2, (im.height - 320) // 2
            im = im.crop((left, top, left + 480, top + 320))
            if not self.dry:
                im.save(out, "WEBP", quality=80, method=4)
        except Exception:
            return None
        return f"/assets/images/thumbs/{slug}.webp"


def clean_href(href, page_url):
    href = html.unescape(href or "").strip()
    if not href or href.startswith(("mailto:", "tel:", "#")):
        return href
    full = U.urljoin(page_url, href)
    u = U.urlparse(full)
    if u.netloc in ("www.sourcemap.com", "sourcemap.com"):
        return (u.path or "/") + ("#" + u.fragment if u.fragment else "")
    return full


def render(node, page_url, images, title):
    """Turns Framer's markup into plain HTML: allowed tags only, no classes or styles."""
    if isinstance(node, Comment):
        return ""
    if isinstance(node, NavigableString):
        return html.escape(str(node), quote=False)
    name = RENAME.get(node.name, node.name)
    inner = "".join(render(c, page_url, images, title) for c in node.children)
    if name == "img":
        got = images.put(node.get("src", ""))
        if not got:
            return ""
        src, w, h = got
        dims = f' width="{w}" height="{h}"' if w else ""
        return f'<img src="{src}" alt="{html.escape(node.get("alt") or "", quote=True)}"{dims} loading="lazy" decoding="async">'
    if name == "iframe":
        src = html.unescape(node.get("src", ""))
        if any(h in src for h in VIDEO_HOSTS):
            return video(src, title)
        return ""
    if name == "a":
        href = clean_href(node.get("href"), page_url)
        if not href or not inner.strip():
            return inner
        rel = ' rel="noopener"' if href.startswith("http") else ""
        return f'<a href="{html.escape(href, quote=True)}"{rel}>{inner}</a>'
    if name == "br":
        return "<br>"
    if name in KEEP:
        if name in ("p", "h2", "h3", "h4", "h5", "h6", "li", "blockquote") and not re.sub(r"<br>|\s|&nbsp;|\xa0", "", inner):
            return ""
        attrs = ""
        if name in ("td", "th"):
            for a in ("colspan", "rowspan"):
                if node.get(a):
                    attrs += f' {a}="{html.escape(node[a], quote=True)}"'
        block = name in ("p", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "blockquote", "table", "figure", "pre")
        return f"<{name}{attrs}>{inner.strip() if block else inner}</{name}>" + ("\n" if block else "")
    return inner


def video(src, title):
    """The site's click-to-load player: nothing loads from the video host until the visitor presses play."""
    t = html.escape(title, quote=True)
    m = re.search(r"(?:youtube(?:-nocookie)?\.com/embed/|youtu\.be/)([A-Za-z0-9_-]{6,})", src)
    if m:
        embed, watch, host = f"https://www.youtube-nocookie.com/embed/{m.group(1)}", f"https://www.youtube.com/watch?v={m.group(1)}", "YouTube"
    else:
        embed = watch = src.split("?")[0]
        host = "Vimeo" if "vimeo" in src else "SproutVideo"
    return (f'<div class="video" data-src="{embed}" data-title="{t}">\n'
            f'  <button type="button" class="play"><svg aria-hidden="true" focusable="false" width="28" height="28" viewBox="0 0 24 24"><path d="M8 5v14l11-7z" fill="currentColor"/></svg><span>Play the video: {t}</span></button>\n'
            f'  <p>The video plays from {host}, which may store data in your browser. <a href="{watch}" rel="noopener">Watch it on {host}</a> instead.</p>\n'
            f'</div>\n')


DEFAULT_OG = set()  # filled in main(): sharing images used by many pages are site defaults


def fix_headings(body):
    """Headings start at h2 and never skip a level (the page title is the h1)."""
    used = sorted({int(n) for n in re.findall(r"<h([2-6])>", body)})
    rank = {n: i + 2 for i, n in enumerate(used)}
    prev = [1]

    def sub(m):
        if m.group(1):  # closing tag
            return f"</h{prev[0]}>"
        level = min(rank[int(m.group(2))], prev[0] + 1)
        prev[0] = level
        return f"<h{level}>"
    return re.sub(r"<(/)?h([2-6])>", sub, body)


def extract(path, page_url, images):
    soup = BeautifulSoup(open(path, encoding="utf8").read(), "html.parser")
    for hidden in soup.select(".ssr-variant.hidden-1vlggtl, .ssr-variant[class*=hidden]"):
        pass  # Framer repeats each block per screen size; the longest copy is chosen below
    title = (soup.title.string or "").strip() if soup.title else ""
    title = re.sub(r"\s*[|–-]\s*Sourcemap\s*$", "", title).replace("\xa0", " ").strip()
    desc = soup.find("meta", attrs={"name": "description"})
    desc = re.sub(r"\s+", " ", (desc.get("content") or "")).strip() if desc else ""
    og = soup.find("meta", attrs={"property": "og:image"})
    og = (og.get("content") or "").split("?")[0] if og else ""
    date = None
    d = soup.find(attrs={"data-framer-name": "Date"})
    if d:
        m = re.search(r"[A-Z][a-z]{2} \d{1,2}, \d{4}", d.get_text(" ", strip=True))
        if m:
            date = datetime.strptime(m.group(0), "%b %d, %Y").strftime("%Y-%m-%d")
    blocks = [b for b in soup.find_all(attrs={"data-framer-name": "Content", "data-framer-component-type": "RichTextContainer"})]
    blocks = [b for b in blocks if "Related Resources" not in b.get_text(" ", strip=True)[:40]]
    body = max(blocks, key=lambda b: len(b.get_text())) if blocks else None
    out = render(body, page_url, images, title) if body else ""
    out = fix_headings(re.sub(r"\n{2,}", "\n", out).strip())
    # A video placed outside the text (webinar pages).
    if 'class="video"' not in out:
        for fr in soup.find_all("iframe"):
            src = html.unescape(fr.get("src", ""))
            if any(h in src for h in VIDEO_HOSTS):
                out = video(src, title) + out
                break
    out = re.sub(r"<(h[2-6])><strong>(.*?)</strong></\1>", r"<\1>\2</\1>", out)
    plain = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r'<div class="video".*?</div>', " ", out, flags=re.S)))).strip()
    if not desc or desc.startswith("About Sourcemap.") or len(desc) < 30:  # the old site's default description
        first = re.split(r"(?<=[.?!])\s", plain)
        desc = ""
        for sentence in first:
            if len(desc) + len(sentence) > 200 and desc:
                break
            desc = (desc + " " + sentence).strip()
        desc = desc[:240]
    words = len(plain.split())
    # The key image is the large picture shown between the title and the text. The old site's sharing
    # image is used only when it is the piece's own (many pieces share the site-wide default).
    key = ""
    if body:
        for im in body.find_all_previous("img"):
            src = (im.get("src") or "").split("?")[0]
            if "framerusercontent.com/images/" in src and int(re.sub(r"\D", "", str(im.get("width") or "0")) or 0) >= 600:
                key = src
                break
            if im.find_parent(attrs={"data-framer-name": "Date"}) or len(key) > 0:
                break
    if not key and og and os.path.basename(og) not in DEFAULT_OG:
        key = og
    og = key
    return dict(title=title, description=desc, og=og, date=date, body=out, words=words)


def existing_posts():
    posts = {}
    d = os.path.join(ROOT, "content/posts")
    for f in sorted(os.listdir(d)):
        if f.endswith(".html"):
            head = open(os.path.join(d, f), encoding="utf8").read().split("---", 2)
            meta = dict(l.split(":", 1) for l in head[1].strip().splitlines() if ":" in l)
            posts[f[:-5]] = {k.strip(): v.strip() for k, v in meta.items()}
    return posts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--only")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--skip", default="", help="comma-separated words; old addresses containing one are left alone")
    a = ap.parse_args()
    rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(a.export, "pages.tsv"), encoding="utf8")][1:]
    pages = {}
    for f, code, url in rows:
        p = U.urlparse(url).path
        if code == "200" and kind_of(p):
            pages[U.unquote(p).rstrip("/")] = (os.path.join(a.export, f), url, p.rstrip("/"))
    counts = {}
    for f, code, url in rows:
        m = re.search(r'property="og:image" content="([^"?]+)', open(os.path.join(a.export, f), encoding="utf8").read(200000))
        if m:
            counts[os.path.basename(m.group(1))] = counts.get(os.path.basename(m.group(1)), 0) + 1
    DEFAULT_OG.update(k for k, v in counts.items() if v >= 5)
    if a.only:
        want = [U.unquote(U.urlparse(l.strip()).path).rstrip("/") for l in open(a.only, encoding="utf8") if l.strip()]
        want = [w for w in want if kind_of(w)]
    elif a.all:
        want = sorted(pages)
    else:
        ap.error("give --only FILE or --all")

    red_path = os.path.join(ROOT, "static/_redirects")
    red = open(red_path, encoding="utf8").read()
    mapped = {}
    for l in red.splitlines():
        parts = l.split()
        if len(parts) >= 2 and parts[1].startswith("/posts/"):
            mapped[U.unquote(parts[0]).rstrip("/")] = parts[1].strip("/").split("/")[1]
    posts = existing_posts()
    images = Images(a.export, a.dry_run)
    new_rules, report = [], []
    for key in want:
        if key not in pages:
            report.append(("MISSING", key, "", 0))
            continue
        if any(w and w in key.lower() for w in a.skip.split(",")):
            report.append(("SKIPPED", key, "", 0))
            continue
        f, url, rawpath = pages[key]
        kind = kind_of(key)
        x = extract(f, url, images)
        if not x["date"]:
            report.append(("NO DATE", key, "", x["words"]))
            continue
        slug = mapped.get(key)
        if not slug:  # the same piece may already be here under another old address
            best = max(posts, key=lambda s: difflib.SequenceMatcher(None, norm(posts[s].get("title", "")), norm(x["title"])).ratio(), default=None)
            same_numbers = best and re.findall(r"\d+", posts[best].get("title", "")) == re.findall(r"\d+", x["title"])
            if best and same_numbers and difflib.SequenceMatcher(None, norm(posts[best].get("title", "")), norm(x["title"])).ratio() > 0.9:
                slug = best  # a title that differs only by a year or a number is a different piece
        state = "UPDATED" if slug else "NEW"
        if not slug:
            slug = f'{x["date"]}-{slugify(key.rsplit("/", 1)[1])}'
        old = posts.get(slug, {})
        if kind == "blog":
            tags = old.get("tags") or f'articles, {topic(key + " " + x["title"])}'
        else:
            tags = old.get("tags") or {"news": "news", "story": "testimonials", "event": "events", "webinar": "events"}[kind]
        hero = images.put(x["og"]) if x["og"] else None
        thumb = images.thumb(x["og"], slug) if x["og"] else None
        body = x["body"] or (f"<p>{html.escape(x['description'], quote=False)}</p>" if x["description"] else "")
        # Never replace a post that is already here with a shorter text from the old site.
        have = os.path.join(ROOT, "content/posts", slug + ".html")
        if os.path.exists(have):
            current = open(have, encoding="utf8").read().split("---", 2)[2].strip()
            if len(re.sub(r"<[^>]+>", " ", current).split()) > x["words"]:
                body, state = current, "KEPT"
        meta = [("title", old.get("title") or x["title"]), ("description", x["description"] if (old.get("description") or "").startswith("About Sourcemap.") else (old.get("description") or x["description"] or x["title"])),
                ("date", old.get("date") or x["date"]), ("tags", tags)]
        src = old.get("source") or ("Webinar" if kind == "webinar" else "")
        if src:
            meta.append(("source", src))
        img = thumb or old.get("image")
        if img:
            meta.append(("image", img))
        if hero and hero[1]:
            meta += [("hero", hero[0]), ("hero_w", str(hero[1])), ("hero_h", str(hero[2]))]
        meta.append(("old_url", rawpath))
        text = "---\n" + "\n".join(f"{k}: {re.sub(chr(10), ' ', v)}" for k, v in meta) + "\n---\n" + body + "\n"
        if not a.dry_run:
            open(os.path.join(ROOT, "content/posts", slug + ".html"), "w", encoding="utf8").write(text)
        if key not in mapped:
            new_rules.append(f"{rawpath}  /posts/{slug}/  301")
            mapped[key] = slug
        posts[slug] = dict(meta)
        report.append((state, key, slug, x["words"]))
    if new_rules and not a.dry_run:
        marker = "# Posts\n"
        assert marker in red
        red = red.replace(marker, marker + "\n".join(new_rules) + "\n", 1)
        open(red_path, "w", encoding="utf8").write(red)
    for state, key, slug, words in report:
        print(f"{state:8} {words:5}w  {key[:62]:62} -> {slug[:50]}")
    print(f"{len(report)} pieces, {len(new_rules)} new redirects, {len(images.done)} images")


if __name__ == "__main__":
    main()
