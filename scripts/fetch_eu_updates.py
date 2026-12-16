"""Build site/eu-supply-chain-rules/updates.json from EUR-Lex.

Usage: python3 scripts/fetch_eu_updates.py site/eu-supply-chain-rules/updates.json

The script asks the EU Publications Office (the CELLAR SPARQL endpoint behind
EUR-Lex) for acts adopted since SINCE that amend, implement, or are based on
each regulation in WATCHES. It adds the hand-written entries in
scripts/curated_eu.json, which cover guidance, notices, and anything EUR-Lex
does not link back to the base act. A hand-written entry replaces the automatic
entry with the same CELEX number. Standard library only.
"""
import datetime
import html
import json
import re
import os
import sys
import urllib.parse
import urllib.request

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
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def issue_details(issue_id):
    """Headline and first sentence of the first real item in one issue."""
    page = get(NEWS_ISSUE + issue_id)
    page = re.sub(r"(?is)<(script|style|head|nav|footer)\b.*?</\1>", " ", page)
    heads = [text(h) for h in re.findall(r"(?is)<h[1-4][^>]*>(.*?)</h[1-4]>", page)]
    heads = [h for h in heads if h and not GENERIC.match(h) and len(h) > 8
             and not h.lower().startswith(("dear", "read the online", "eu environment"))]
    title, summary = (heads[0] if heads else ""), ""
    # The summary is the first real paragraph after the headline.
    rest = page
    for m in re.finditer(r"(?is)<h[1-4][^>]*>(.*?)</h[1-4]>", page):
        if text(m.group(1)) == title:
            rest = page[m.end():]
            break
    paras = [text(p) for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", rest)]
    paras = [p for p in paras if len(p) > 40 and not p.lower().startswith(
        ("dear subscriber", "we are pleased", "you are receiving", "read the online", "©"))]
    if paras:
        first = re.split(r"(?<=[.!?])\s", paras[0])[0]
        summary = first if len(first) <= 220 else first[:217].rsplit(" ", 1)[0] + "..."
    return title, summary, text(page)


def commission_news(previous):
    """EUDR announcements from the Commission archive, newest first."""
    known = {e["doc"]: e for e in previous if e.get("doc", "").startswith("eudr-news-")}
    page = get(NEWS_ARCHIVE)
    ids = list(dict.fromkeys(re.findall(r"newsletter-archives/(\d{4,})", page)))
    entries = dict(known)
    dates = [(m.start(), f"{m.group(3)}-{m.group(2)}-{m.group(1)}")
             for m in re.finditer(r"\b(\d{2})[/.](\d{2})[/.](\d{4})\b", page)]
    if not ids or not dates:
        print("Commission archive: no issues found. Page start:", text(page)[:500], file=sys.stderr)
    for i, issue_id in enumerate(ids):
        doc = "eudr-news-" + issue_id
        if doc in known:
            continue
        # Each issue takes the listed date nearest to its first link.
        start = page.find("newsletter-archives/" + issue_id)
        end = page.find("newsletter-archives/" + ids[i + 1]) if i + 1 < len(ids) else len(page)
        chunk = page[max(0, start - 1500):end]
        near = sorted(dates, key=lambda d: abs(d[0] - start))
        if not near or abs(near[0][0] - start) > 3000:
            continue
        date = near[0][1]
        if date < SINCE:
            continue
        label = next((t for t in (text(a) for a in re.findall(
            r"(?is)<a[^>]+newsletter-archives/%s[^>]*>(.*?)</a>" % issue_id, chunk)) if t), "")
        try:
            title, summary, body = issue_details(issue_id)
        except Exception as err:
            print(f"Commission issue {issue_id} failed: {err}", file=sys.stderr)
            title, summary, body = "", "", ""
        title = title or label or "EU Deforestation Regulation update"
        is_it = bool(IT_WORDS.search(title + " " + body[:4000]))
        entries[doc] = {
            "date": date, "rule": "eudr",
            "type": "Information System" if is_it else "Commission update",
            "title": title, "summary": summary,
            "url": NEWS_ISSUE + issue_id, "doc": doc, "auto": True}
        print(f"Commission EUDR update {date}: {title} [{entries[doc]['type']}]")
    return entries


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
    try:
        entries = to_entries(query())
    except Exception as err:  # A failed query must not empty the page.
        print(f"EUR-Lex query failed: {err}", file=sys.stderr)
        # Keep the automatic entries from the last good run.
        entries = {e["doc"]: e for e in previous if e.get("auto")}
    for e in entries.values():
        e["auto"] = True
    try:
        entries.update(commission_news(previous))
    except Exception as err:  # Keep what earlier runs found.
        print(f"Commission EUDR updates failed: {err}", file=sys.stderr)
        entries.update({e["doc"]: e for e in previous if e.get("doc", "").startswith("eudr-news-")})
    for e in curated:
        entries[e["doc"]] = dict(e)
    for doc, e in entries.items():
        e["added"] = first_seen.get(doc) or today
    out = sorted(entries.values(), key=lambda e: e["date"], reverse=True)
    with open(out_path, "w") as f:
        json.dump({"generated": today, "entries": out}, f, indent=1, ensure_ascii=False)
    print(f"Wrote {len(out)} entries to {out_path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/eu-supply-chain-rules/updates.json")
