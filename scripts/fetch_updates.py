"""Build site/us-trade-rules/updates.json.

Usage: python3 scripts/fetch_updates.py site/us-trade-rules/updates.json

Four things feed the page:
1. Federal Register documents that match WATCHES, published automatically. Documents filed for
   the next issue are read too, so they appear the day before publication.
2. CBP news releases about Withhold Release Orders and Findings, published automatically.
3. Items approved by email (GitHub issues labeled rule-include, see review_decision.py).
4. Hand-written entries in scripts/curated.json. These replace an automatic entry with the
   same document number or title.

A document that matches a search but fails its title filter is written to near_misses.json.
review_queue.py emails those for a decision, so a filter can no longer drop a document silently.
Standard library only.
"""
import datetime
import email.utils
import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

import rule_sources as rs

API = "https://www.federalregister.gov/api/v1/documents.json"
INSPECTION = "https://www.federalregister.gov/api/v1/public-inspection-documents/current.json"
CBP_FORCED_LABOR = "https://www.cbp.gov/rss/trade/forced-labor"
SINCE = "2026-06-01"
FIELDS = ["title", "type", "document_number", "html_url", "publication_date", "comments_close_on",
          "effective_on", "proclamation_number", "executive_order_number", "signing_date"]
CBP, USTR, FCC, BIS = ("u-s-customs-and-border-protection", "trade-representative-office-of-united-states",
                       "federal-communications-commission", "industry-and-security-bureau")

# Each search is tagged with the rule it belongs to on the page. The first search that accepts a
# document decides its rule. title_any keeps a document whose title has one of these phrases.
# An empty title_any publishes nothing by itself and sends every match for review.
WATCHES = [
    {"rule": "cbp", "term": "USCBP-2026-1387"},
    {"rule": "cbp", "term": "USCBP-2026-1058"},
    {"rule": "cbp", "term": '"importers of record"', "agency": CBP, "title_any": ["Importer", "Import Disclosures"]},
    {"rule": "cbp", "term": '"Executive Order 14411"', "agency": CBP},
    {"rule": "eo14411", "term": '"Executive Order 14411"'},
    {"rule": "eo14415", "term": '"Executive Order 14415"'},
    {"rule": "fcc", "term": '"Covered List"', "agency": FCC,
     "title_any": ["Covered", "Communications Supply Chain", "Importation and Marketing"]},
    {"rule": "fcc", "term": '"information and communications technology and services"', "agency": BIS, "title_any": []},
    {"rule": "critical", "term": '"critical minerals" "section 232"', "title_any": ["Critical Mineral"]},
    {"rule": "critical", "term": '"critical minerals"', "agency": USTR, "title_any": ["Critical Mineral"]},
    # Every Section 232 action, whatever the product.
    {"rule": "s232", "term": '"section 232"',
     "title_any": ["Section 232", "Adjusting Imports", "Adjust Imports", "Tariff Regime", "Tariff Adjustments",
                   "Polysilicon", "Presidential Proclamation"]},
    # Every Section 301 action, whatever the subject.
    {"rule": "s301", "term": '"section 301"', "agency": USTR, "title_any": ["Section 301"]},
    {"rule": "forcedlabor", "term": '"forced labor"', "agency": CBP,
     "title_any": ["Forced Labor", "Withhold Release", "Finding"]},
    {"rule": "forcedlabor", "term": '"Forced Labor Prevention Act"', "agency": "homeland-security-department",
     "title_any": ["Forced Labor"]},
    {"rule": "forcedlabor", "term": '"forced labor"', "agency": "labor-department", "title_any": ["Forced Labor"]},
    {"rule": "conflict", "term": '"conflict minerals"', "agency": "securities-and-exchange-commission",
     "title_any": ["Conflict Minerals", "Form SD", "Specialized Disclosure"]},
    # Wide nets. They publish nothing by themselves.
    {"rule": None, "term": "imports duties", "types": ["PRESDOCU"], "title_any": []},
    {"rule": None, "term": "", "agency": CBP, "types": ["RULE", "PRORULE"], "title_any": []},
    {"rule": "eo14415", "term": '"supply chain"', "agency": "defense-acquisition-regulations-system", "title_any": []},
]

TYPES = {"Rule": "Rule", "Proposed Rule": "Proposed rule", "Notice": "Notice",
         "Presidential Document": "Presidential document"}

# USTR issues one notice per economy in the same investigation. More than three on one day become one row.
PER_ECONOMY = re.compile(r"Investigations? of (?:the )?Acts, Policies, and Practices of (.+?) (?:Relating|Related) to (.+)$", re.I)


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def search(watch):
    params = [("conditions[publication_date][gte]", SINCE), ("order", "newest"), ("per_page", "100")]
    if watch["term"]:
        params.append(("conditions[term]", watch["term"]))
    if watch.get("agency"):
        params.append(("conditions[agencies][]", watch["agency"]))
    params += [("conditions[type][]", t) for t in watch.get("types", [])]
    params += [("fields[]", f) for f in FIELDS]
    return json.loads(rs.get(API + "?" + urllib.parse.urlencode(params))).get("results") or []


def accepts(watch, title):
    wanted = watch.get("title_any")
    return wanted is None or any(w.lower() in title.lower() for w in wanted)


def to_entry(doc, rule, today):
    parts = []
    if doc.get("proclamation_number"):
        parts.append(f"Proclamation {doc['proclamation_number']}" +
                     (f", signed {long_date(doc['signing_date'])}." if doc.get("signing_date") else "."))
    elif doc.get("executive_order_number") and doc.get("signing_date"):
        parts.append(f"Signed {long_date(doc['signing_date'])}.")
    if doc["publication_date"] > today:
        parts.append(f"Scheduled for publication {long_date(doc['publication_date'])}.")
    if doc.get("effective_on"):
        verb = "In effect since" if doc["effective_on"] <= today else "Applies"
        parts.append(f"{verb} {long_date(doc['effective_on'])}.")
    # The Federal Register sometimes gives the publication date here for notices that take applications.
    if doc.get("comments_close_on") and doc["comments_close_on"] > doc["publication_date"]:
        verb = "Comments closed" if doc["comments_close_on"] < today else "Comments close"
        parts.append(f"{verb} {long_date(doc['comments_close_on'])}.")
    return {"date": doc["publication_date"], "rule": rule,
            "type": TYPES.get(doc.get("type"), doc.get("type") or "Document"),
            "title": " ".join(doc["title"].split()), "summary": " ".join(parts),
            "url": doc["html_url"], "doc": doc["document_number"], "auto": True}


def group_by_economy(entries):
    groups = {}
    for e in entries.values():
        m = PER_ECONOMY.search(e["title"]) if e["rule"] == "s301" else None
        if m:
            groups.setdefault((e["date"], e["title"][:e["title"].find(m.group(0))], m.group(2)), []).append(e)
    for (date, lead, subject), members in groups.items():
        if len(members) <= 3:
            continue
        for e in members:
            del entries[e["doc"]]
        first = min(members, key=lambda e: e["doc"])
        doc = "s301-group-" + date
        entries[doc] = {**first, "doc": doc, "summary": "",
                        "title": f"{lead.strip()} Investigations of {len(members)} Economies Relating to {subject}"}
    return entries


def inspection_entries(docs, today):
    """Documents filed for the next issue. Only their titles can be searched."""
    out = {}
    for d in docs:
        title = " ".join((d.get("title") or "").split())
        rule = rs.rule_for(title)
        if not rule or rs.IGNORE.search(title) or not d.get("publication_date"):
            continue
        out[d["document_number"]] = to_entry({**d, "title": title}, rule, today)
    return out


def cbp_releases(xml_text):
    """Withhold Release Orders and Findings from CBP's forced labor news feed."""
    out = {}
    for item in ET.fromstring(xml_text).iter("item"):
        title = rs.plain(item.findtext("title"))
        if not re.search(r"withhold release order|\bfinding\b", title, re.I):
            continue
        date = email.utils.parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        link = (item.findtext("link") or "").strip()
        if date < SINCE:
            continue
        doc = "cbp-release-" + link.rstrip("/").rsplit("/", 1)[-1]
        out[doc] = {"date": date, "rule": "forcedlabor", "type": "Withhold Release Order", "title": title,
                    "summary": "", "url": link, "doc": doc, "auto": True}
    return out


def approved_entries(found):
    """Entries Leonardo approved by email. The issue itself is the record."""
    out = {}
    for issue in found:
        e = rs.unpack(issue.get("body"))
        if e and e.get("kind") != "source" and e.get("rule") and str(e.get("url", "")).startswith("https://"):
            out[e["doc"]] = {**{k: e.get(k, "") for k in ("date", "rule", "type", "title", "summary", "url", "doc")},
                             "auto": True}
    return out


def build(results, extra, curated, previous, today, failed):
    """Merge everything. results is a list of (watch, docs)."""
    first_seen = {e["doc"]: e.get("added") for e in previous if e.get("doc")}
    entries, misses = {}, {}
    for watch, docs in results:
        for doc in docs:
            title = doc["title"]
            if rs.IGNORE.search(title):
                continue
            if accepts(watch, title):
                entries.setdefault(doc["document_number"], to_entry(doc, watch["rule"], today))
            else:
                misses.setdefault(doc["document_number"], to_entry(doc, watch["rule"] or rs.rule_for(title), today))
    for doc, e in extra.items():
        entries.setdefault(doc, e)
    entries = group_by_economy(entries)
    # When a source fails, keep what it found last time.
    if failed:
        for e in previous:
            if e.get("auto"):
                entries.setdefault(e["doc"], e)
    # Titles that need neutral wording wait for a decision.
    for doc in [d for d, e in entries.items() if rs.HOLD.search(e["title"]) and d not in extra]:
        misses[doc] = entries.pop(doc)
    # A hand-written entry also replaces an automatic one with the same title, because a
    # presidential document can appear under a second document number.
    titles = {e["title"].strip().lower() for e in curated}
    covers = {d for e in curated for d in e.get("covers", [])}
    entries = {k: v for k, v in entries.items() if v["title"].strip().lower() not in titles and k not in covers}
    for e in curated:
        entries[e["doc"]] = {k: v for k, v in e.items() if k != "covers"}
    for doc, e in entries.items():
        e["added"] = first_seen.get(doc) or today
    misses = [e for d, e in misses.items() if d not in entries and d not in covers]
    return sorted(entries.values(), key=lambda e: e["date"], reverse=True), misses


def main(out_path):
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "curated.json")) as f:
        curated = json.load(f)
    previous = []
    if os.path.exists(out_path):
        try:
            with open(out_path) as f:
                previous = json.load(f).get("entries", [])
        except ValueError:
            previous = []
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    failed, results, extra = [], [], {}
    for watch in WATCHES:
        try:
            results.append((watch, search(watch)))
        except Exception as err:
            print(f"Search failed for {watch['term']}: {err}", file=sys.stderr)
            failed.append("Federal Register search")
    for name, step in [
        ("Federal Register public inspection",
         lambda: inspection_entries(json.loads(rs.get(INSPECTION)).get("results") or [], today)),
        ("CBP forced labor releases", lambda: cbp_releases(rs.get(CBP_FORCED_LABOR))),
        ("Approved items", lambda: approved_entries(rs.issues(rs.INCLUDE_LABEL))),
    ]:
        try:
            got = step()
            if name != "Approved items":  # Hold the same titles back here as in the searches.
                got = {k: v for k, v in got.items() if not rs.HOLD.search(v["title"])}
            extra.update(got)
        except Exception as err:
            print(f"{name} failed: {err}", file=sys.stderr)
            failed.append(name)
    entries, misses = build(results, extra, curated, previous, today, failed)
    with open(out_path, "w") as f:
        json.dump({"generated": today, "entries": entries}, f, indent=1)
    with open(os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "near_misses.json"), "w") as f:
        json.dump({"misses": misses, "failed": sorted(set(failed)), "entries": entries}, f)
    print(f"Wrote {len(entries)} entries to {out_path}; {len(misses)} near misses; failed: {sorted(set(failed)) or 'none'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "site/us-trade-rules/updates.json")
