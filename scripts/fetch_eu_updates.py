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
import json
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
