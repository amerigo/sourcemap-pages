"""Print the source text behind entries that say too little, so their text in details.json can be written and checked.

Usage: python3 scripts/source_text.py site/<page>/updates.json [...]
"""
import json
import re
import sys

import fetch_eu_updates as eu
import rule_sources as rs

for path in sys.argv[1:]:
    with open(path) as f:
        entries = json.load(f)["entries"]
    details = rs.details()
    for e in entries:
        if e["doc"] in details or len(e["summary"]) >= 130 or e["date"] < "2026-06-01":
            continue
        print("\n=====", e["doc"], "|", e["title"], "|", e["summary"])
        try:
            if re.match(r"[35]\d{4}[A-Z]{1,2}\d+$", e["doc"]):
                text = eu.act_text(e["doc"])
                i = max(text.find("HAS ADOPTED THIS"), text.find("HAVE ADOPTED THIS"), 0)
                print(text[:1500] if not i else text[text.find("Whereas"):][:900] + " [...] " + text[i:i + 900], "[...]", text[-900:])
                continue
            m = re.search(r"presscorner/detail/en/(\w+?)_(\d+)_(\d+)", e["url"])
            if m:
                data = json.loads(rs.get(f"https://ec.europa.eu/commission/presscorner/api/documents?reference={m[1].upper()}/{m[2]}/{m[3]}&language=en"))
                print(rs.plain(data["docuLanguageResource"]["htmlContent"])[:3000])
                continue
            page = rs.get(e["url"])
            paras = [rs.plain(p) for p in re.findall(r"(?is)<(?:p|li|h2)\b[^>]*>(.*?)</(?:p|li|h2)>", page)]
            print(" ".join(p for p in paras if len(p) > 40)[:2200])
        except Exception as err:
            print("NOT READ:", err)
