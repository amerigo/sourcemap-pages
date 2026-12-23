"""Tests for the US rules feed. The December 2026 items that the page missed are the first cases.

Usage: python3 scripts/test_feeds.py
"""
import re

import fetch_updates as fu
import review_decision as rd
import review_queue as rq
import rule_sources as rs

TODAY = "2026-12-22"


def doc(n, title, date="2026-12-16", kind="Notice", **more):
    return {"document_number": n, "title": title, "publication_date": date, "type": kind, "html_url": "https://www.federalregister.gov/d/" + n, **more}


def watch(rule, term):
    return next(w for w in fu.WATCHES if w["rule"] == rule and w["term"] == term)


def rss(*items):
    return "<rss><channel>" + "".join(
        f"<item><title>{t}</title><link>{l}</link><pubDate>Wed, 16 Dec 2026 08:28:00 +0000</pubDate><description>{d}</description></item>"
        for t, l, d in items) + "</channel></rss>"


s232, s301 = watch("s232", '"section 232"'), watch("s301", '"section 301"')
wide = next(w for w in fu.WATCHES if w["rule"] is None and w.get("types") == ["PRESDOCU"])
econ = [doc(f"2026-245{n}", f"Notice of Determination and Request for Comments Concerning Proposed Action in the Section 301 Investigation of Acts, Policies, and Practices of {c} Relating to Structural Excess Capacity and Production in Manufacturing Sectors", "2026-12-03")
        for n, c in enumerate(["Japan", "India", "China", "Korea"], 10)]
entries, misses = fu.build([
    (s232, [doc("1", "Notice of Clarifications to the Harmonized Tariff Schedule of the United States for Duties Imposed by Presidential Proclamation 11052"),
            doc("2", "Notice of Request for Public Comments on Section 232 National Security Investigation of Imports of Batteries and Their Derivatives"),
            doc("3", "Adjusting Imports of Robotics, Industrial Machinery, and Their Parts and Components Into the United States", kind="Presidential Document", proclamation_number=11077, signing_date="2026-10-28"),
            doc("4", "Foreign-Trade Zone (FTZ) 265, Notification of Proposed Production Activity"),
            doc("5", "A new kind of notice nobody planned for")]),
    (s301, econ + [doc("6", "Notice of Determination in the Section 301 Investigation of Acts, Policies, and Practices of Mexico Relating to Structural Excess Capacity and Production in Manufacturing Sectors"),
                   doc("7", "Notice of Product Exclusion Extensions: China's Acts Under Section 301")]),
    (wide, [doc("8", "Imposing Additional Duties With Respect to Dairy", kind="Presidential Document")]),
], fu.cbp_releases(rss(("CBP modifies Withhold Release Order on Giant Manufacturing Co. Ltd.", "https://www.cbp.gov/newsroom/national-media-release/giant", ""),
                       ("Counterfeit watches seized", "https://www.cbp.gov/x", ""))), [], [], TODAY, [])
docs, missed = {e["doc"] for e in entries}, {e["doc"] for e in misses}

assert {"1", "2", "3", "6", "cbp-release-giant"} <= docs, docs
assert "4" not in docs | missed, "Foreign-trade zone notices are noise"
assert {"5", "7", "8"} <= missed, "A filtered document must be raised for review, never dropped"
group = [e for e in entries if e["doc"].startswith("s301-group")]
assert len(group) == 1 and "4 Economies" in group[0]["title"] and not rs.HOLD.search(group[0]["title"]), group
assert not any(rs.HOLD.search(e["title"]) for e in entries), "Titles that name a jurisdiction wait for neutral wording"
assert next(e for e in entries if e["doc"] == "3")["summary"].startswith("Proclamation 11077, signed October 28, 2026.")

# A failed search keeps what the last run found.
kept, _ = fu.build([], {}, [], entries, TODAY, ["Federal Register search"])
assert len(kept) == len(entries)

# The next issue's documents appear a day early.
early = fu.inspection_entries([doc("9", "Section 232 National Security Investigation of Imports of Paper", "2026-12-23")], TODAY)
assert "Scheduled for publication December 23, 2026." in early["9"]["summary"]

# Headlines from the feeds reach the right rule.
for text, rule in [
    ("CSMS # 70652318 - Flexibility for the Interim Final Rule for Heightened Requirements for Foreign Importers of Record", "cbp"),
    ("CBP Intends to Issue a Temporary Final Rule to Delay a Mandate on Foreign IORs", "cbp"),
    ("Commerce Orders RETN Service Shutdown; FCC Adds It To Covered List", "fcc"),
    ("ADJUSTING IMPORTS OF ANTHRACITE COAL INTO THE UNITED STATES", "s232"),
    ("U.S. Commerce Department Launches National Security Investigation into Battery Imports", "s232"),
    ("U.S. Challenges Mexico's Trade Practices Over Excess Manufacturing Capacity", "s301"),
    ("Notice Regarding the Uyghur Forced Labor Prevention Act Entity List", "forcedlabor"),
    ("CBP officers seize counterfeit goods", None),
]:
    assert rs.rule_for(text) == rule, (text, rs.rule_for(text))

dates, found = rq.feed_items(rq.FEEDS[0], rss(("CSMS # 1 - Foreign Importer of Record: Updated CATAIRs", "http://content.govdelivery.com/a?x=1", "")), "2026-12-14")
assert dates == ["2026-12-16"] and found[0]["url"] == "https://content.govdelivery.com/a"

dates, found = rq.opinion_items("26-156 Freestyle World, Inc. v. United States 12/18/2026 26-01088 Eaton 1581(i) 26-154 Mosaic Co. v. United States 12/17/2026 Consol. 21-00116 Stanceu 1581(c)", "2026-12-14")
assert len(dates) == 2 and [f["doc"] for f in found] == ["cit-26-156"], (dates, found)

# Emails can be decided on, and the entry survives the round trip.
e = {**found[0], "title": "A -- B --> C"}
title, body = rq.issue_text(e)
assert rs.unpack(body)["title"] == "A -- B --> C" and body.count("-->") == 2  # The visible title and the end of the data block.
for text, want in [("include\n\nLeonardo\n> skip", ("include", "")), ("Include: Applies January 1.", ("include", "Applies January 1.")),
                   ("`skip`", ("skip", "")), ("title: Neutral title", ("title", "Neutral title")), ("including this is odd", (None, "")), ("what is this?", (None, ""))]:
    assert rd.parse(text) == want, (text, rd.parse(text))

# A source that stays down for a day is a problem. A quiet source is too.
state = {}
assert rq.health(state, "x", TODAY, "2026-12-21T00:00:00", error="timeout") is None
assert rq.health(state, "x", TODAY, "2026-12-22T01:00:00", error="timeout")
assert rq.health(state, "x", TODAY, "2026-12-22T02:00:00", dates=["2026-12-21"], quiet=7) is None and "failing_since" not in state["x"]
assert rq.health(state, "x", TODAY, "2026-12-22T02:00:00", dates=["2026-12-01"], quiet=7)
print("Feed tests passed.")

# ---------- EU page ----------
import eu_sources as es

for text, rule in [
    ("Simplification: Council greenlights law to cut red tape for small packaging producers", "ppwr"),
    ("Commission welcomes political agreement on the strengthening of the Carbon Border Adjustment Mechanism", "cbam"),
    ("Commission adopts Circular Economy Act proposal", "espr"),
    ("Commission seeks input to build more circular textile sector", "espr"),
    ("EUDR in Practice: technical knowledge and tools in one place", "eudr"),
    ("EU bans battery black mass exports to non-OECD countries", "battery"),
    ("New rules reach the plenary", None),
]:
    assert es.rule_for(text) == rule, (text, es.rule_for(text))
council = '<rss><item><link>https://x/a</link><title>Council adopts packaging rules</title><description>D</description><a10:updated>2026-12-17T10:00:00+01:00</a10:updated></item></rss>'
dates, found = es.items(es.FEEDS[5], council, es.SINCE)
assert dates == ["2026-12-17"] and found[0]["publish"], found
forest = rss(("EUDR in Practice: technical knowledge and tools in one place", "https://mailchi.mp/efi/eudr-practice", "x"))
assert es.items(es.FEEDS[10], forest, es.SINCE)[1][0]["type"] == es.RESOURCE and not es.items(es.FEEDS[10], forest, es.SINCE)[1][0]["publish"]
a = {"rule": "eudr", "date": "2026-12-11", "title": "Opening of new EUDR Repositories as trade facilitation tools"}
assert es.same_story(a, {**a, "title": "Commission opens new EUDR repositories to help firms prepare"})
assert not es.same_story({**a, "title": "CBAM: A conversation on the carbon price deduction"}, {**a, "title": "CBAM Operator's Emissions Report template is now available"})
both = [{"body": rs.pack({"doc": d, "page": p, "rule": "eudr", "url": "https://x"})} for d, p in (("1", "eu"), ("2", "us"))]
assert list(rs.approved(both, "eu")) == ["1"] and list(rs.approved(both, "us")) == ["2"], "A decision applies to one page only"
print("EU feed tests passed.")

# ---------- Sources, links and text ----------
fr_doc = {"document_number": "10", "title": "Notice", "publication_date": "2026-12-16", "type": "Notice", "html_url": "https://www.federalregister.gov/d/10"}
import json
import os

import fetch_eu_updates as eu

for url, name in [("https://www.federalregister.gov/d/2026-1", "Federal Register"), ("https://taxation-customs.ec.europa.eu/x", "European Commission"),
                  ("https://eur-lex.europa.eu/x", "EUR-Lex"), ("https://mailchi.mp/efi/x", "European Forest Institute"), ("https://mailchi.mp/other/x", None),
                  ("https://blog.some-vendor.com/eudr", None), ("https://cbp.gov.some-vendor.com/x", None), ("http://www.cbp.gov/x", None)]:
    assert rs.source_name(url) == name, (url, rs.source_name(url))
item = lambda url, **more: {"doc": url, "url": url, "date": "2026-12-22", "rule": "cbp", "title": "T", "summary": "", **more}
ok, held = rs.finish([item("https://www.cbp.gov/a"), item("https://blog.some-vendor.com/b")], {})
assert [e["id"] for e in ok] == ["www-cbp-gov-a"] and len(held) == 1, "An unlisted site waits for a decision"
here = os.path.dirname(os.path.abspath(__file__))
hand = [e for f in ("curated.json", "curated_eu.json") for e in json.load(open(os.path.join(here, f)))]
assert all(rs.source_name(e["url"]) for e in hand), [e["url"] for e in hand if not rs.source_name(e["url"])]
assert len({rs.item_id(e["doc"]) for e in hand}) == len(hand), "Two items share a link"
for key, d in rs.details().items():
    assert 40 < len(d["summary"]) < 420 and not rs.HOLD.search(d["summary"] + d.get("title", "")), key
assert fu.to_entry({**fr_doc, "abstract": "Rules for goods from China."}, "s301", TODAY)["summary"] == "", "A named jurisdiction stays off the page"
assert eu.act_dates("This Regulation shall enter into force on the twentieth day following that of its publication in the Official Journal. It shall apply from 16 December 2027.") == "Applies from December 16, 2027."
assert eu.act_dates("Nothing here.") == ""
print("Source and text tests passed.")
