"""Shared settings for the US rules page: which topics it covers and how to recognize them.

Used by fetch_updates.py (what publishes automatically) and review_queue.py (what is
emailed for a decision). Standard library only.
"""
import datetime
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; sourcemap-pages/1.0; +https://sourcemap.com; info@sourcemap.com)"
REPO = os.environ.get("GITHUB_REPOSITORY") or "amerigo/sourcemap-pages"
BOT = "github-actions[bot]"
REVIEW_LABEL = "rule-review"
INCLUDE_LABEL = "rule-include"

# The first pattern that matches decides the rule. Keep the narrow rules above the broad ones.
RULE_PATTERNS = [
    ("eo14411", r"\b14411\b|strengthening customs enforcement"),
    ("cbp", r"importers? of record|\biors?\b|\bc-?tpat\b|import disclosures|supply chain visibility"),
    ("forcedlabor", r"forced labou?r|withhold release|\bwros?\b|uflpa|uyghur|\b1307\b|child labor"),
    ("eo14415", r"\b14415\b|defense supply chain|\b4872\b|252\.225-7052"),
    ("conflict", r"conflict minerals?|\bform sd\b|specialized disclosure"),
    ("fcc", r"covered list|\bicts\b|information and communications technology and services|equipment authorization"),
    ("critical", r"critical minerals?"),
    ("s232", r"section 232|adjust(ing)? imports|tariff regime|national security investigation"),
    ("s301", r"section 301|excess (manufacturing )?capacity"),
]

# The page is public. Titles that name these go to Leonardo for neutral wording, never straight to the page.
HOLD = re.compile(r"\bchina|\bchinese|xinjiang|xuar|xpcc|uyghur|uflpa", re.I)

# Routine notices that match a search but never belong on the page.
IGNORE = re.compile(r"foreign-trade zone|information collection|sunshine act|archaeological|"
                    r"user fee airport|commercial gauger|cruising licenses|quota bulletin", re.I)


# Every item names and links its source. Only these sites can publish without a decision: official
# bodies first, then independent ones Leonardo approved. Vendors of supply chain software and their
# blogs are never a source, so a new site has to be added here by hand.
SOURCES = [
    (r"(^|\.)federalregister\.gov$", "Federal Register"),
    (r"(^|\.)govinfo\.gov$", "US Government Publishing Office"),
    (r"(^|\.)cbp\.gov$|^content\.govdelivery\.com$", "US Customs and Border Protection"),
    (r"(^|\.)whitehouse\.gov$", "The White House"),
    (r"(^|\.)ustr\.gov$", "US Trade Representative"),
    (r"(^|\.)fcc\.gov$", "Federal Communications Commission"),
    (r"(^|\.)dhs\.gov$", "Department of Homeland Security"),
    (r"(^|\.)dol\.gov$", "Department of Labor"),
    (r"(^|\.)sec\.gov$", "Securities and Exchange Commission"),
    (r"(^|\.)uscourts\.gov$|(^|\.)courtlistener\.com$", "Court records"),
    (r"^financialservices\.house\.gov$", "House Financial Services Committee"),
    (r"^www\.presidency\.ucsb\.edu$", "The American Presidency Project"),
    (r"^www\.nftc\.org$", "National Foreign Trade Council"),
    (r"\.gov$|\.mil$", "US government"),
    (r"^eur-lex\.europa\.eu$", "EUR-Lex"),
    (r"(^|\.)consilium\.europa\.eu$", "Council of the European Union"),
    (r"(^|\.)europarl\.europa\.eu$", "European Parliament"),
    (r"(^|\.)curia\.europa\.eu$", "Court of Justice of the European Union"),
    (r"^echa\.europa\.eu$", "European Chemicals Agency"),
    (r"^ted\.europa\.eu$", "Tenders Electronic Daily"),
    (r"(^|\.)ec\.europa\.eu$|^commission\.europa\.eu$", "European Commission"),
    (r"\.europa\.eu$", "European Union"),
    (r"^efi\.int$|^www\.efi\.int$|^mailchi\.mp/efi/", "European Forest Institute"),
    (r"(^|\.)wri\.org$", "World Resources Institute"),
]


def source_name(url):
    """The name of an approved source, or None."""
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https":
        return None
    for pattern, name in SOURCES:
        if re.search(pattern, host) or ("/" in pattern and re.search(pattern, host + parts.path)):
            return name
    return None


def item_id(doc):
    """A stable name for an item, used in links that open it: ?item=..."""
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"^https?://", "", doc.lower())).strip("-")[-80:].strip("-")


def finish(entries, details):
    """Add the hand-checked text in details.json, the source name and the link name to every entry.
    Returns the entries that may publish, and those whose source needs a decision."""
    ok, held = [], []
    for e in entries:
        text = dict(details.get(e["doc"], {}))
        # Text written before publication gives way to the agency's own summary once that exists.
        if not text.pop("until_published", False) or e["summary"].startswith("Scheduled for publication"):
            e.update(text)
        e["id"] = item_id(e["doc"])
        name = source_name(e["url"])
        # An item Leonardo approved by email publishes with its address as the source name.
        if not name and not e.get("approved"):
            held.append(e)
            continue
        e["source"] = name or re.sub(r"^www\.", "", urllib.parse.urlsplit(e["url"]).hostname or "")
        ok.append(e)
    return ok, held


def details():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "details.json")
    with open(path) as f:
        return json.load(f)


def shorten(text, limit=420):
    """Whole sentences up to the limit."""
    out = ""
    for s in re.split(r"(?<=[a-z0-9)][.!?])\s+(?=[A-Z])", " ".join((text or "").split())):
        if out and len(out) + len(s) + 1 > limit:
            break
        out = (out + " " + s).strip()
    return out if len(out) <= limit else out[:limit - 3].rsplit(" ", 1)[0] + "..."


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def approved(found, page):
    """Entries Leonardo approved by email for one page. The issue itself is the record."""
    out = {}
    for issue in found:
        e = unpack(issue.get("body"))
        if (e and e.get("kind") != "source" and e.get("page", "us") == page and e.get("rule")
                and str(e.get("url", "")).startswith("https://")):
            out[e["doc"]] = {**{k: e.get(k, "") for k in ("date", "rule", "type", "title", "summary", "url", "doc")}, "auto": True, "approved": True}
    return out


def rule_for(text):
    for rule, pattern in RULE_PATTERNS:
        if re.search(pattern, text, re.I):
            return rule
    return None


def get(url, timeout=40, headers=None, tries=2):
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "replace")
        except Exception:
            if n == tries - 1:
                raise
            time.sleep(5)


def plain(fragment):
    fragment = re.sub(r"(?is)<!\[CDATA\[(.*?)\]\]>", r"\1", fragment or "")
    # Feeds escape their HTML, so unescape before and after removing the tags.
    text = re.sub(r"<[^>]+>", " ", html.unescape(re.sub(r"(?is)<(script|style).*?</\1>", " ", fragment)))
    return " ".join(html.unescape(text).split())


def github(method, path, body=None):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "sourcemap-pages"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com/repos/" + REPO + path, method=method, headers=headers,
                                 data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else {}


def issues(label):
    """Every issue with this label that the workflow opened. Anyone can open an issue on a public
    repository, so issues from other accounts are never read."""
    out, page = [], 1
    while True:
        batch = github("GET", f"/issues?labels={urllib.parse.quote(label)}&state=all&per_page=100&page={page}")
        out += [i for i in batch if i["user"]["login"] == BOT and "pull_request" not in i]
        if len(batch) < 100:
            return out
        page += 1


DATA = re.compile(r"<!-- entry\n(.*?)\n-->", re.S)


def pack(entry):
    # "--" would close the HTML comment early.
    return "<!-- entry\n" + json.dumps(entry).replace("--", "\\u002d\\u002d") + "\n-->"


def unpack(body):
    m = DATA.search((body or "").replace("\r\n", "\n"))
    try:
        return json.loads(m.group(1)) if m else None
    except ValueError:
        return None
