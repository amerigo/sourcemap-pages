"""Build site/eu-supply-chain-rules/updates.json from EUR-Lex.

Usage: python3 scripts/fetch_eu_updates.py site/eu-supply-chain-rules/updates.json

The script asks the EU Publications Office (the CELLAR SPARQL endpoint behind
EUR-Lex) for acts adopted since SINCE that amend, implement, or are based on
each regulation in WATCHES. It adds the hand-written entries in
scripts/curated_eu.json, which cover guidance, notices, and anything EUR-Lex
does not link back to the base act. A hand-written entry replaces the automatic
entry with the same CELEX number. Official news that names a rule in its headline is added from the
sources in eu_sources.py, and items approved by email are added too. Anything that needs a decision is
written to near_misses_eu.json for review_queue.py. Standard library only.
"""
import datetime
import html
import json
import re
import os
import sys
import urllib.parse
import urllib.request

import eu_sources as es
import rule_sources as rs

ENDPOINT = "https://publications.europa.eu/webapi/rdf/sparql"
SINCE = "2026-06-01"

# The French page at site/fr/eu-supply-chain-rules/ reads the same file. It uses title_fr where
# present, and the hand-written entries in curated_eu.json carry title_fr and summary_fr.

# CELEX number of each base act, tagged with the rule it belongs to on the page.
WATCHES = {
    "32023R1115": "eudr",
    "32024R3015": "euflr",
    "32024L1760": "csddd",
    "32023R1542": "battery",
    "32024R1781": "espr",
    "32023R0956": "cbam",
    "32025R0040": "ppwr",
    "32006R1907": "reach",
    "32017R0821": "cmr",
}

QUERY = """PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?base ?celex ?date ?title ?title_fr WHERE {
  VALUES ?base { %s }
  ?baseWork cdm:resource_legal_id_celex ?base .
  { ?act cdm:resource_legal_amends_resource_legal ?baseWork }
  UNION { ?act cdm:resource_legal_based_on_resource_legal ?baseWork }
  UNION { ?act cdm:resource_legal_implements_resource_legal ?baseWork }
  ?act cdm:resource_legal_id_celex ?celex .
  ?act cdm:work_date_document ?date .
  FILTER(?date >= "%s"^^xsd:date)
  OPTIONAL {
    ?expr cdm:expression_belongs_to_work ?act ;
          cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> ;
          cdm:expression_title ?title .
  }
  OPTIONAL {
    ?exprFr cdm:expression_belongs_to_work ?act ;
          cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/FRA> ;
          cdm:expression_title ?title_fr .
  }
}
ORDER BY DESC(?date)
LIMIT 300"""

# The letter in a CELEX number after the year gives the kind of act.
TYPES = {"R": "Regulation", "L": "Directive", "D": "Decision", "C": "Notice", "H": "Recommendation"}


def query():
    values = " ".join(f'"{c}"^^xsd:string' for c in WATCHES)
    body = urllib.parse.urlencode({"query": QUERY % (values, SINCE),
                                   "format": "application/sparql-results+json"}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={
        "User-Agent": "sourcemap-pages", "Accept": "application/sparql-results+json",
        "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)["results"]["bindings"]


# Routine items that say nothing about what companies must do.
SKIP_TITLES = (
    "summary of european commission decisions on authorisations",
    "council decision of",  # board appointments and similar
    "list of authorisation decisions taken by the eea efta states",
)


def kind(celex, title):
    t = title.lower()
    if "delegated" in t:
        return "Delegated act"
    if "implementing" in t:
        return "Implementing act"
    if t.startswith("commission notice"):
        return "Guidance" if "guid" in t else "Notice"
    if t.startswith("report from the commission"):
        return "Commission report"
    if t.startswith("list of"):
        return "Notice"
    return TYPES.get(celex[5:6], "Act") if len(celex) > 5 and celex[0] == "3" else "Notice"


def to_entries(rows):
    entries = {}
    for row in rows:
        celex = row["celex"]["value"]
        base = row["base"]["value"]
        # Corrigenda and consolidated versions are left out. The base act itself is not news.
        # Corrigenda, consolidated versions, and EEA texts are left out. The base act itself is not news.
        if celex == base or celex[0] in "0E" or "R(" in celex:
            continue
        title = " ".join(row.get("title", {}).get("value", celex).split())
        if "#" in title:  # Some titles have a short title after a separator.
            title = title.split("#")[0].strip()
        if title.lower().startswith(SKIP_TITLES):
            continue
        entries.setdefault(celex, {
            "date": row["date"]["value"][:10], "rule": WATCHES[base], "type": kind(celex, title),
            "title": title, "summary": "",
            "url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:" + celex, "doc": celex})
        # The French page shows the official French title when EUR-Lex has one.
        title_fr = " ".join(row.get("title_fr", {}).get("value", "").split()).split("#")[0].strip()
        if title_fr and not entries[celex].get("title_fr"):
            entries[celex]["title_fr"] = title_fr
    return entries


# The Commission's EUDR announcements ("EU Deforestation Regulation updates", newsroom
# service 7236). These cover what EUR-Lex does not: Information System (TRACES) releases
# for developers, guidance, FAQ and repository notices. The archive's first page lists
# the latest ten issues; older ones stay in updates.json from earlier runs.
NEWS_ARCHIVE = "https://ec.europa.eu/newsroom/env/newsletter-archives/view/service/7236"
NEWS_ISSUE = "https://ec.europa.eu/newsroom/env/newsletter-archives/"
GENERIC = re.compile(r"^(eu )?deforestation regulation update[s]?\b", re.I)
IT_WORDS = re.compile(r"information system|traces|\bapi\b|release|acceptance|"
                      r"production server|web service|repositor|gui\b", re.I)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "sourcemap-pages"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def text(fragment):
    t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())
    return re.sub(r"\s+([.,;:)])", r"\1", t)


SKIP_TEXT = re.compile(r"^(disclaimer|subscribe|unsubscribe|visit our sites|read more|close|"
                       r"print as pdf|translate this page|accept and continue|eu environment|"
                       r"dear subscribers?|newsletter|view online)\b", re.I)
DATE_TEXT = re.compile(r"^\d{1,2}[/.]\d{1,2}[/.]\d{4}$")


MONTH_ONLY = re.compile(r"^(january|february|march|april|may|june|july|august|september|"
                        r"october|november|december) \d{4}$", re.I)


def clean_title(t):
    """Drop the generic newsletter prefix, keep what follows it."""
    t = re.sub(r"\s*\(\d{1,2}[/.]\d{1,2}[/.]\d{4}\)\s*$", "", t)
    m = GENERIC.match(t)
    if m:
        t = re.sub(r"^[\s\-\u2013:]+", "", t[m.end():])
    return t


def candidates(fragment):
    """Short text pieces that could be an item headline, in document order."""
    out = []
    for piece in re.split(r"(?i)<(?:br|/?p|/?div|/?li|/?td|/?tr|/?h\d|/?span|/?a)\b[^>]*>", fragment):
        t = clean_title(text(piece))
        if (8 < len(t) <= 160 and t[0].isupper() and not SKIP_TEXT.match(t)
                and not MONTH_ONLY.match(t) and not DATE_TEXT.match(t)
                and not t.endswith(":") and "©" not in t
                and not t.lower().startswith("eu deforestation regulation updates")):
            out.append(t)
    return out


def issue_details(issue_id):
    """Headline (the first bold line that is not boilerplate) and first sentence."""
    page = get(NEWS_ISSUE + issue_id)
    page = re.sub(r"(?is)<(script|style|head|nav|footer|header)\b.*?</\1>", " ", page)
    bold = [text(b) for b in re.findall(r"(?is)<(?:strong|b|h[1-4])\b[^>]*>(.*?)</(?:strong|b|h[1-4])>", page)]
    bold = [clean_title(t) for t in bold if clean_title(t) in candidates(t)]
    title = bold[0] if bold else ""
    rest = page
    if title:
        # Paragraphs after the headline.
        idx = [mm.end() for mm in re.finditer(r"(?is)<(?:strong|b|h[1-4])\b[^>]*>(.*?)</(?:strong|b|h[1-4])>", page)
               if text(mm.group(1)) == title]
        rest = page[idx[0]:] if idx else page
    summary = ""
    paras = [text(p) for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", rest)]
    paras = [p for p in paras if len(p) > 40 and not SKIP_TEXT.match(p)
             and p != title and not re.search(r"following development|machine translation|"
                                              r"do not hesitate|disseminate|unsubscribe|select language|further detailed information|"
                                              r"can be found on the commission website", p, re.I)]
    if paras:
        first = re.split(r"(?<=[.!?])\s", paras[0])[0]
        summary = first if len(first) <= 220 else first[:217].rsplit(" ", 1)[0] + "..."
    return title, summary


def commission_news(previous):
    """EUDR announcements from the Commission archive, newest first."""
    known = {e["doc"]: e for e in previous if e.get("doc", "").startswith("eudr-news-")}
    page = get(NEWS_ARCHIVE)
    ids = list(dict.fromkeys(re.findall(r"newsletter-archives/(\d{4,})", page)))
    dates = [(m.start(), f"{m.group(3)}-{m.group(2)}-{m.group(1)}")
             for m in re.finditer(r"\b(\d{2})[/.](\d{2})[/.](\d{4})\b", page)]
    if not ids or not dates:
        print("Commission archive: no issues found. Page start:", text(page)[:500], file=sys.stderr)
    firsts = [page.find("newsletter-archives/" + i) for i in ids]
    # Issues still on the archive's first page are read again each run; older ones are kept.
    entries = {d: e for d, e in known.items() if d[len("eudr-news-"):] not in ids}
    for i, issue_id in enumerate(ids):
        doc = "eudr-news-" + issue_id
        start = firsts[i]
        near = sorted(dates, key=lambda d: abs(d[0] - start))
        if not near or abs(near[0][0] - start) > 3000:
            continue
        date = near[0][1]
        if date < SINCE:
            continue
        # The archive's own headline: the text from this item's link up to the next item's link.
        lo = page.rfind("<", 0, start)
        hi = page.rfind("<", 0, firsts[i + 1]) if i + 1 < len(ids) else min(len(page), start + 3000)
        listed = candidates(page[lo:hi])
        try:
            title, summary = issue_details(issue_id)
        except Exception as err:
            print(f"Commission issue {issue_id} failed: {err}", file=sys.stderr)
            title, summary = "", ""
        # A bold line that is a whole sentence reads badly as a title; the archive headline is better.
        # The archive headline wins when it says something specific.
        if listed and (not title or title.endswith(".") or len(listed[0]) >= 25):
            title = listed[0]
        title = title or "EU Deforestation Regulation update"
        is_it = bool(IT_WORDS.search(title + " " + summary))
        entries[doc] = {
            "date": date, "rule": "eudr",
            "type": "Information System" if is_it else "Commission update",
            "title": title, "summary": summary,
            "url": NEWS_ISSUE + issue_id, "doc": doc, "auto": True}
        print(f"Commission EUDR update {date}: {title} | {summary} [{entries[doc]['type']}]")
    return entries


CELLAR = "https://publications.europa.eu/resource/celex/"
APPLIES = re.compile(r"(?:It|This (?:Regulation|Decision|Directive)) shall apply (?:from|as from|as of) (\d{1,2} [A-Z][a-z]+ 20\d\d)")
FORCE = re.compile(r"This (?:Regulation|Decision|Directive) shall enter into force on (the (?:day|\w+ day) following that of its publication|\d{1,2} [A-Z][a-z]+ 20\d\d)")
FORCE_TEXT = {"the day following that of its publication": "Enters into force the day after publication in the Official Journal.",
              "the third day following that of its publication": "Enters into force 3 days after publication in the Official Journal.",
              "the twentieth day following that of its publication": "Enters into force 20 days after publication in the Official Journal."}


def act_text(celex):
    """The English text of an act from the Publications Office, as plain text."""
    return rs.plain(rs.get(CELLAR + celex, headers={"Accept": "application/xhtml+xml", "Accept-Language": "eng"}))


def act_dates(body):
    """When an act applies, read from its final article. Nothing is stated when the text is not clear."""
    applies, force = set(APPLIES.findall(body)), set(FORCE.findall(body))
    # Any other date in the final article covers part of the act only.
    partly = " Some provisions apply from other dates." if re.search(r"[Pp]oints?[^.]{0,120} shall apply from \d", body) else ""
    day = lambda t: rs.long_date(datetime.datetime.strptime(t, "%d %B %Y").date().isoformat())
    if len(applies) == 1:
        return f"Applies from {day(applies.pop())}." + partly
    if len(force) == 1 and not applies:
        t = force.pop()
        said = FORCE_TEXT.get(t) or (f"In force from {day(t)}." if t[0].isdigit() else "")
        return said and said + partly
    return ""


def add_act_dates(entries, previous, details, today):
    """Acts arrive from EUR-Lex with a title only. Add the application date, once per act."""
    before = {e["doc"]: e for e in previous}
    for doc, e in entries.items():
        if e["summary"] or doc in details or not re.match(r"3\d{4}[RLD]\d+$", doc):
            continue
        old = before.get(doc, {})
        if old.get("read"):
            e["summary"], e["read"] = old["summary"], old["read"]
            continue
        try:
            e["summary"], e["read"] = act_dates(act_text(doc)), today
        except Exception as err:  # Tried again at the next run.
            print(f"No text for {doc}: {err}", file=sys.stderr)


SOURCE_DATES = {}  # The dates each source returned, so review_queue.py can tell when one goes quiet.


def add_sources(entries, curated, covers, previous, review, failed, today):
    """Official news, other acts that cite a tracked regulation, consultations, and approved items."""
    found = []
    for feed in es.FEEDS:
        try:
            dates, got = es.items(feed, rs.get(feed["url"]), es.SINCE)
            SOURCE_DATES[feed["name"]] = [min(dates), max(dates)] if dates else []
            found += got
            print(f"{feed['name']}: {len(got)} matching of {len(dates)}")
        except Exception as err:
            print(f"{feed['name']} failed: {err}", file=sys.stderr)
            failed.append(feed["name"])
    for name, step in [("EUR-Lex citations", lambda: es.citing(WATCHES, ENDPOINT, es.SINCE)),
                       ("Have your say consultations", lambda: es.consultations(today))]:
        try:
            got = step()
            found += [e for d, e in got.items() if d not in entries]
            print(f"{name}: {len(got)} matching")
        except Exception as err:
            print(f"{name} failed: {err}", file=sys.stderr)
            failed.append(name)
    kept = list(entries.values()) + curated
    # Official items first, so a blog post never displaces the notice it describes.
    for e in sorted(found, key=lambda e: (not e["publish"], e["kind"] == "analysis", e["date"])):
        if e["doc"] in covers or any(e["doc"] == k["doc"] or e["url"] == k["url"] or es.same_story(e, k) for k in kept):
            continue
        kept.append(e)
        if e["publish"] and not rs.HOLD.search(e["title"] + " " + e["summary"]):
            entries[e["doc"]] = {**{k: e[k] for k in ("date", "rule", "type", "title", "summary", "url", "doc")}, "auto": True}
        else:
            review.append(e)
    try:
        entries.update(rs.approved(rs.issues(rs.INCLUDE_LABEL), "eu"))
    except Exception as err:
        print(f"Approved items failed: {err}", file=sys.stderr)
        failed.append("Approved items")
    # News feeds list only recent items, so keep what earlier runs published.
    for e in previous:
        if e.get("auto") and (e["type"].endswith(" news") or e["type"] == es.RESOURCE) and e["doc"] not in covers:
            entries.setdefault(e["doc"], e)
        elif e.get("auto") and failed:
            entries.setdefault(e["doc"], e)


def main(out_path):
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "curated_eu.json")) as f:
        curated = json.load(f)
    previous = []
    if os.path.exists(out_path):
        try:
            with open(out_path) as f:
                previous = json.load(f).get("entries", [])
        except ValueError:
            previous = []
    first_seen = {e["doc"]: e.get("added") for e in previous if e.get("doc")}
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    failed, review = [], []
    try:
        entries = to_entries(query())
    except Exception as err:  # A failed query must not empty the page.
        print(f"EUR-Lex query failed: {err}", file=sys.stderr)
        failed.append("EUR-Lex search")
        # Keep the automatic entries from the last good run.
        entries = {e["doc"]: e for e in previous if e.get("auto")}
    for e in entries.values():
        e["auto"] = True
    try:
        entries.update(commission_news(previous))
    except Exception as err:  # Keep what earlier runs found.
        print(f"Commission EUDR updates failed: {err}", file=sys.stderr)
        failed.append("Commission EUDR newsletter")
        entries.update({e["doc"]: e for e in previous if e.get("doc", "").startswith("eudr-news-")})
    covers = {d for e in curated for d in e.get("covers", [])}
    add_sources(entries, curated, covers, previous, review, failed, today)
    for doc in covers:
        entries.pop(doc, None)
    for e in curated:
        entries[e["doc"]] = {k: v for k, v in e.items() if k != "covers"}
    details = rs.details()
    add_act_dates(entries, previous, details, today)
    for doc, e in entries.items():
        e["added"] = first_seen.get(doc) or today
    out = sorted(entries.values(), key=lambda e: e["date"], reverse=True)
    out, held = rs.finish(out, details)
    review += [{**e, "kind": "official", "official": [], "source": "EU feed", "why": "Its site is not on the list of approved sources."} for e in held]
    with open(out_path, "w") as f:
        json.dump({"generated": today, "entries": out}, f, indent=1, ensure_ascii=False)
    review = [e for e in review if e["doc"] not in entries and e["doc"] not in covers]
    with open(os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "near_misses_eu.json"), "w") as f:
        json.dump({"misses": review, "failed": failed, "entries": out, "dates": SOURCE_DATES}, f)
    print(f"Wrote {len(out)} entries to {out_path}; {len(review)} for review; failed: {failed or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/eu-supply-chain-rules/updates.json")
