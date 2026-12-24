"""Builds the data file for the ESG score lookup page (site/esg-scores/).

Run: python3 scripts/esg_scores.py
Writes companies.json, labor.json and register.json in site/esg-scores/. The page reads them.

Inputs, all in scripts/esg_data/ (format in scripts/esg_data/README.md)
  esg_scored.json      one entry per company reviewed from its own documents
  esg_not_scored.json  companies that could not be reviewed, with the reason
  restricted_list.json companies on a US government restricted entity list: no grade, score or labor review is published
  labor_reviews.json   labor and human rights reviews, nine topics per company, from several documents
  report_topics.json   topics found by a word search of each report (scripts/esg_topics.py)
  uk_register.json     modern slavery statements filed in the past 12 months (scripts/esg_register.py)
  esg_verticals.json   the verticals and the Forbes industries each one covers
The four companies in SCORED below were reviewed by hand before the files existed.

Rules for every entry
- Scores come from the company's own public documents, published in the 12 months before `reviewed`.
- Each dimension is 0 to 4, or None (null) when the pages that cover it were not read. None is shown as
  "Not assessed" and is left out of the average. A 0 means the documents were read and show nothing.
- A company needs MIN_DIMS scored dimensions to be rated.
- Every note states a fact from a source in `src`, with the page number where the document has one.
- The eight dimensions are the same for every company. Supply chain traceability is scored only in verticals
  with physical supply chains: a vertical with "traceability": false in esg_verticals.json gets None there.
"""
import json
import pathlib
import re
import unicodedata
import urllib.parse

MIN_DIMS = 6          # scored dimensions a company needs before it is rated
MIN_PEERS = 8         # rated companies a vertical needs before quartiles and grades are shown.
                      # With 4 peers a tie or a 0.1 difference decided an F, so the bar is 8.

DIMS = ["Scope 1 and 2 targets", "Scope 3", "Renewable electricity", "Human rights",
        "Supplier assessments", "Water and waste", "Disclosure and assurance", "Supply chain traceability"]

# A company whose only source link points to one of these sites is held back as "Not scored yet"
# until the link is replaced with the company's own. The page links to every source.
THIRD_PARTY_HOSTS = ("companiesmarketcap.com", "finance.sina.com.cn")

NOT_APPLICABLE = "Not applicable. Supply chain traceability is scored only in verticals with physical supply chains."

SCALE = [
    "0: nothing found in the pages read.",
    "1: a policy or commitment only.",
    "2: data or a described process, without a quantified target or verification.",
    "3: a quantified target, or third-party verification, with progress figures.",
    "4: a target validated by the Science Based Targets initiative, or assured disclosure with targets and progress.",
]

SCORED = [
    dict(
        n="BMW Group", country="Germany", vertical="Automotive", rank=113, reviewed="2026-12-10",
        sc=[3, 3, 3, 3, 3, 3, 4, 2],
        notes=[
            "Target to cut Scope 1 and 2 emissions 46.2% by 2030 against 2019 (pp. 122, 128). 811,420 tons of CO2e in 2025, down 3.1% from 2024 (p. 127). The Science Based Targets initiative validated the earlier relative targets in 2020 and has not yet validated the absolute targets (p. 122).",
            "Scope 3 total of 127.5 million tons of CO2e in 2025 (p. 128). Target of 108.0 million tons by 2030, a 27.5% cut against 2019, covering more than 93% of Scope 3 emissions (pp. 122, 123).",
            "All external electricity for production at the plants has come from renewable sources since 2020 (p. 135). Renewables were 49.4% of total energy consumption in 2025 (p. 136).",
            "Supply chain due diligence process with a yearly effectiveness review (pp. 184, 185). 27 notifications of potential violations in 2025. 10 were resolved and none was found justified (pp. 186, 187).",
            "7,891 supplier sites assessed online and 102 inspected on site in 2025. 36 closure assessments, of which 32 confirmed that all priority findings were remedied (pp. 185, 186).",
            "Targets to cut potable water withdrawal and waste for disposal per vehicle 25% by 2030 against 2016. 1.62 cubic meters of water and 1.85 kilograms of waste per vehicle in 2025 (pp. 141, 155).",
            "Sustainability statement under the European Sustainability Reporting Standards. PricewaterhouseCoopers gave limited assurance on the statement and reasonable assurance on selected disclosures, including the emission targets (pp. 372 to 375).",
            "Conflict minerals traced to the smelter with Responsible Minerals Initiative tools. Member of the Initiative for Responsible Mining Assurance. Projects on cobalt, lithium, mica, natural rubber and nickel (pp. 186, 187). No coverage figures beyond direct suppliers found. Only the minerals pages were read for this dimension.",
        ],
        src=[["BMW Group Report 2025", "https://www.bmwgroup.com/en/report/2025/downloads/BMW-Group-Report-2025-en.pdf", "2026-03-12"]],
    ),
    dict(
        n="Hyundai Motor", country="South Korea", vertical="Automotive", rank=75, reviewed="2026-12-10",
        sc=[4, 4, 3, 3, 3, 2, 4, 2],
        notes=[
            "Target to cut Scope 1 and 2 emissions 42% by 2030 against 2024 (p. 20). The report lists approval by the Science Based Targets initiative as a 2025 result (p. 20).",
            "Scope 3 total of 199.7 million tons of CO2e in 2025, reported by category (pp. 136, 161). Target to cut emissions from the use of sold products 63% by 2035 against 2024 (p. 20).",
            "35% renewable electricity across global sites in 2025 and 88% at sites outside Korea. Target of 100% outside Korea by 2027 and worldwide by 2045 (p. 20).",
            "An independent third party audited suppliers with alleged forced labor risks on site, and the risks were not substantiated (pp. 75, 77). 19 supply chain grievances received and resolved (p. 75).",
            "All Tier 1 suppliers assessed since 2022. 127 suppliers audited on site in 2025, and all 25 with potential violations completed corrective action plans (pp. 68, 77).",
            "91.1% of waste diverted from disposal in 2025 (pp. 46, 47). Water withdrawal of 20.6 million tons (p. 138). No group reduction target found for water or waste.",
            "GRI, TCFD and SASB indexes. DNV gave limited assurance on the report. Domestic Scope 1 and 2 verified at a reasonable level, and overseas Scope 1 and 2 and Scope 3 at a limited level (pp. 155 to 162).",
            "22 minerals managed under the OECD guidance, with smelters checked against the Responsible Minerals Assurance Process. A cobalt and copper operation in the Democratic Republic of the Congo was audited on site (pp. 70, 78, 79). No coverage figures beyond direct suppliers found. Only the minerals pages were read for this dimension.",
        ],
        src=[["2026 Sustainability Report", "https://www.hyundai.news/newsroom/dam/eu/brand/20260630_sustainability_report/hmc-2026-sustainability-report-en.pdf", "2026-06-30"]],
    ),
    dict(
        n="Toyota Motor", country="Japan", vertical="Automotive", rank=17, reviewed="2026-12-10",
        sc=[4, 4, 3, 2, 3, 3, 3, 2],
        notes=[
            "Target to cut emissions from corporate activities 47% by 2030 against fiscal 2020 (p. 73). Targets for Scopes 1, 2 and 3 approved by the Science Based Targets initiative (p. 75).",
            "Scope 3 total of 509.5 million tons of CO2e, with 368.3 million from the use of sold products (p. 74). Target to cut average new vehicle emissions 33.3% against 2019 for passenger and light commercial vehicles (p. 73).",
            "Target of an 80% renewable electricity introduction rate (p. 73). No progress figure found in the pages read.",
            "Human Rights Policy revised in September 2026 and aligned with the UN Guiding Principles. Four-stage due diligence process described (pp. 84, 85). No assessment, finding or grievance figures found.",
            "814 of 980 major suppliers answered the self-assessment questionnaire. Third-party audits at 21 suppliers in 2025, with 30 or more planned for 2026 (p. 123).",
            "Targets to keep water withdrawal and waste per vehicle below fiscal 2020 levels (p. 73). Water withdrawal of 36 million cubic meters and 260,000 tons of waste, both assured (p. 74).",
            "GRI, SASB and TCFD indexes (p. 1). PricewaterhouseCoopers gave limited assurance on emissions, energy, water and waste (p. 74). CDP A list for climate and A- for water (p. 18).",
            "Mineral sourcing policy based on the OECD guidance. Yearly conflict minerals reporting template requests to suppliers, and battery material requests that identified smelters and mines (pp. 126, 127). No coverage figures beyond direct suppliers found. Only the minerals pages were read for this dimension.",
        ],
        src=[["Sustainability Data Book, September 2026 update", "https://global.toyota/pages/global_toyota/sustainability/report/sdb/sdb26_en.pdf", "2026-09-30"]],
    ),
    dict(
        n="Volkswagen Group", country="Germany", vertical="Automotive", rank=86, reviewed="2026-12-10",
        sc=[4, 4, 3, 3, 3, 2, None, 2],
        notes=[
            "Target to cut Scope 1 and 2 emissions from production 50.4% by 2030 against 2018, validated by the Science Based Targets initiative on a 1.5 degree pathway. 60% achieved by the end of 2025.",
            "All 15 Scope 3 categories reported, 883.7 million tons of CO2e in 2025. Target to cut use-phase emissions per kilometer 30% by 2030 against 2018, validated by the Science Based Targets initiative.",
            "74.5% of electricity from renewable sources in 2025. Target of 100% renewable purchased electricity by 2030 for most sites.",
            "Risk-based due diligence for all direct suppliers. 180 reports to the supply chain grievance mechanism in 2025. Forced labor working group formed in 2024, with first results expected in 2026.",
            "16,218 direct suppliers had a sustainability rating in 2025, and 87% of purchasing volume had a positive rating. 144 audits.",
            "2.55 million tons of waste in 2025, of which 2.34 million went to recovery. No numeric waste target found. The water chapter was not read.",
            "The European Sustainability Reporting Standards were applied in full. The auditor's report was not read, so this dimension is not assessed.",
            "18 priority raw materials, including cobalt, lithium and the conflict minerals, managed under a system based on the OECD guidance. No coverage figures beyond direct suppliers found. Only the supply chain chapter was read for this dimension.",
        ],
        src=[
            ["Annual Report 2025, climate change", "https://annualreport2025.volkswagen-group.com/sustainability-report/environmental-information/climate-change.html", "2026"],
            ["Annual Report 2025, sustainability in the supply chain", "https://annualreport2025.volkswagen-group.com/sustainability-report/social-information/sustainability-in-the-supplychain.html", "2026"],
            ["Annual Report 2025, resource use and circular economy", "https://annualreport2025.volkswagen-group.com/sustainability-report/environmental-information/resource-use-and-circular-economy.html", "2026"],
            ["Annual Report 2025, about the sustainability report", "https://annualreport2025.volkswagen-group.com/sustainability-report/general-information/about-this-sustainability-report.html", "2026"],
        ],
    ),
]

DATA = pathlib.Path(__file__).resolve().parent / "esg_data"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def check(c):
    assert len(c["sc"]) == 8 and len(c["notes"]) == 8, c["n"]
    assert all(s is None or (isinstance(s, int) and 0 <= s <= 4) for s in c["sc"]), c["n"]
    assert all(isinstance(t, str) and t.strip() for t in c["notes"]), c["n"]
    assert c["src"] and all(len(x) == 3 and x[1].startswith(("https://", "http://")) for x in c["src"]), c["n"]
    assert "|" not in c["n"], c["n"]


def third_party(c):
    hosts = [urllib.parse.urlparse(u).netloc for _, u, _ in c["src"]]
    return all(any(h == t or h.endswith("." + t) for t in THIRD_PARTY_HOSTS) for h in hosts)


def plain(name):
    """A company name without accents, legal form or punctuation, for matching across sources."""
    t = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    t = re.sub(r"\bs\.? ?a\.?$|\bn\.? ?v\.?$|\ba/s$", "", t.strip())
    t = re.sub(r"[^a-z0-9 ]", " ", t.replace(".", "").replace("'", ""))
    drop = {"plc", "limited", "ltd", "inc", "incorporated", "corp", "corporation", "company", "co", "ag", "se", "the", "llc", "asa", "ab", "spa", "gmbh", "kgaa"}
    return " ".join(w for w in t.split() if w not in drop)


LABOR_TOPICS = ["Child labor", "Forced labor", "Health and safety", "Freedom of association", "Discrimination",
                "Wages and working hours", "Land rights", "Security forces", "Hazardous substances and waste"]

# Disclosure levels for the modern slavery register. Each topic is worth 0 to 2 points and unanswered topics
# are left out. The level is the share of the points available.
LEVELS = [(85, "Advanced"), (55, "Established"), (30, "Basic"), (0, "Limited")]
REGISTER_TOPICS = ["Organization and supply chain structure", "Policies", "Risk assessment", "Due diligence", "Training",
                   "Goals and progress", "Worker and stakeholder engagement", "Workplace audits", "Grievance channels"]


def register_points(r):
    """Points per topic from the answers the organization filed. None means it did not answer."""
    bits = lambda x: bin(x).count("1")
    c = r["core"]
    return [
        2 if c & 1 else 0,
        0 if r["pol"] == 0 or not c & 2 else 2 if r["pol"] and bits(r["pol"]) >= 5 else 1,
        0 if not c & 4 else 2 if r["mit"] else 1,
        0 if not c & 8 else 2 if r["tier"] >= 2 else 1,
        0 if r["tr"] == 0 or not c & 16 else 2 if r["tr"] and r["tr"] & (16 | 32) else 1,
        0 if not c & 32 else 2 if r["prog"] else 1,
        None if r["en"] is None else 0 if not r["en"] else 2 if bits(r["en"]) >= 3 else 1,
        None if r["au"] is None else 0 if not r["au"] else 2 if r["au"] & (2 | 8 | 32) else 1,
        None if r["gr"] is None else 0 if not r["gr"] else 2 if bits(r["gr"]) >= 2 else 1,
    ]


def add_topics(kept):
    """Adds the report topic search to each scorecard, only where the report is long enough and in English."""
    t = load("report_topics.json")
    found = {plain(k.split("|", 1)[1]): v for k, v in t["res"].items() if v["chars"] > 40000 and v["latin"] > 0.9}
    ids = [x[1] for x in t["topics"]]
    n = 0
    for c in kept:
        v = found.get(plain(c["n"]))
        if not v:
            continue
        url = re.sub(r"^https?://web\.archive\.org/web/\d+(id_|if_)?/", "", v["url"]).replace("http://", "https://")
        # [topic index, page, page, ...]. Files without pages list the topic alone.
        c["tp"] = [[ids.index(i)] + (p if v["pages"] else []) for i, p in v["hit"].items()]
        if url not in [s[1] for s in c["src"]] and url.startswith("https://") and not third_party({"src": [["", url, ""]]}):
            c["tu"] = url
        n += 1
    print(n, "scorecards with a topic search")
    return [[x[0], x[2]] for x in t["topics"]]


def build_labor(names, folder, listed):
    out = {}
    for c in load("labor_reviews.json"):
        if plain(c["n"]) in listed:
            continue
        assert len(c["sc"]) == len(c["notes"]) == 9, c["n"]
        out[c["n"]] = [c["reviewed"], c["sc"], c["notes"], [s for s in c["src"] if s[1].startswith(("https://", "http://"))]]
    write(folder / "labor.json", dict(topics=LABOR_TOPICS, reviews=out))
    print(len(out), "labor reviews,", sum(n in names for n in out), "on a scorecard")
    return out


def build_register(names, folder, labor):
    d = load("uk_register.json")
    by_plain = {plain(n): n for n in names if len(plain(n)) >= 6}
    parents, rows, tally, linked = [], [], {}, set()
    index = {}
    review = {plain(n): n for n in labor}
    for r in sorted(d["rows"], key=lambda r: r["n"].lower()):
        pts = register_points(r)
        got = [x for x in pts if x is not None]
        pct = round(100 * sum(got) / (2 * len(got)))
        level = next(i for i, (low, _) in enumerate(LEVELS) if pct >= low)
        # High: the detailed questions were answered. Low: only the six yes or no topics.
        conf = 0 if len(got) == 9 else 1 if len(got) > 6 else 2
        par = r["p"] if r["p"] and plain(r["p"]) != plain(r["n"]) else ""
        if par and par not in index:
            index[par] = len(parents); parents.append(par)
        # Ferrari S.p.A. in the register belongs to Ferrari Group PLC, a logistics company, not to the car maker.
        card = None if r["n"] == "Ferrari S.p.A." else by_plain.get(plain(r["n"])) or (by_plain.get(plain(par)) if par else None)
        if card:
            linked.add((card, r["n"]))
        rows.append([r["n"], r["no"], index[par] if par else -1, r["u"], r["s"], r["t"] if r["t"] is not None else -1,
                     "".join("-" if x is None else str(x) for x in pts), pct, level, conf,
                     r["pol"] or 0, r["tr"] or 0, r["en"] or 0, r["au"] or 0, r["gr"] or 0, r["rk"], r["tier"], r["d"],
                     card or 0, review.get(plain(r["n"]), 0) if not card else 0])
        tally[LEVELS[level][1], conf] = tally.get((LEVELS[level][1], conf), 0) + 1
    write(folder / "register.json", dict(topics=REGISTER_TOPICS, levels=[x[1] for x in LEVELS], bounds=[x[0] for x in LEVELS],
          sectors=d["sectors"], labels=d["labels"], turnover=d["turnover"], parents=parents, rows=rows))
    print(len(rows), "register companies,", len(parents), "parents,", len(linked), "linked to a scorecard", tally)
    same = {plain(x[0]) for x in rows} & {plain(n) for n in names}
    return linked, len(rows), len(rows) + len(names) - len(same)


def add_rules(kept, verticals):
    """Adds the two conditions for an A, the court and agency findings, and company notes to each scorecard."""
    rules = load("sector_rules.json")
    by = {c["n"]: c for c in kept}
    assert set(rules["high_bar"]) <= set(verticals)
    for n, c in rules["conditions"].items():
        assert len(c) == 3, n
        if n in by:
            by[n]["cond"] = c
    for f in rules["findings"]:
        assert f["src"] and all(u.startswith("https://") for u in f["src"]) and re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", f["date"]), f["n"]
        if f["n"] in by:
            by[f["n"]].setdefault("find", []).append({k: v for k, v in f.items() if k != "n"})
    for n, v in rules["company_notes"].items():
        if n in by:
            by[n]["say"] = v
    return rules


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def main():
    verticals = load("esg_verticals.json")
    # A company on a restricted list is never graded, even if a later review adds it to another file.
    restricted = load("restricted_list.json")
    listed = {plain(c["n"]) for c in restricted}
    for c in restricted:
        assert c["vertical"] in verticals and len(c["src"]) == 2 and c["src"][1].startswith("https://"), c["n"]
    scored = [c for c in SCORED + load("esg_scored.json") if plain(c["n"]) not in listed]
    names = [c["n"] for c in scored]
    assert len(names) == len(set(names)), "A company is scored twice"
    held, kept = [], []
    for c in scored:
        check(c)
        if verticals.get(c["vertical"], {}).get("traceability") is False:
            # Any score given earlier stays in the data file; the page does not use it.
            c["sc"] = c["sc"][:7] + [None]
            c["notes"] = c["notes"][:7] + [NOT_APPLICABLE]
        assert c["vertical"] in verticals, f"{c['n']}: vertical {c['vertical']} is not in esg_verticals.json"
        (held if third_party(c) else kept).append(c)
    not_scored = [c for c in load("esg_not_scored.json") if plain(c["n"]) not in listed]
    assert not set(names) & {c["n"] for c in not_scored}, "A company is in both files"
    queued = [dict(n=c["n"], vertical=c["vertical"], rank=c["rank"]) for c in not_scored + held]
    queued.sort(key=lambda c: (c["rank"] is None, c["rank"] or 0, c["n"]))
    folder = pathlib.Path(__file__).resolve().parent.parent / "site/esg-scores"
    topics = add_topics(kept)
    names = {c["n"] for c in kept}
    labor = build_labor(names, folder, listed)
    for c in kept:
        if c.pop("first_reading", None):
            c["fr"] = 1  # scored from searched passages only: no grade until the full report is read
        if c["n"] in labor:
            c["lr"] = 1
    rules = add_rules(kept, verticals)
    linked, reg_count, total = build_register(names | {c["n"] for c in restricted}, folder, labor)
    out = dict(
        topics=topics, register=reg_count, total=total, labor=len(labor),
        updated=max(c["reviewed"] for c in kept), min_dims=MIN_DIMS, min_peers=MIN_PEERS,
        dims=DIMS, scale=SCALE, list="Forbes Global 2000, 2026",
        high_bar=rules["high_bar"], also_high_bar=rules["also_high_bar"], searched=rules["findings_searched"],
        no_traceability=sorted(v for v, d in verticals.items() if d.get("traceability") is False),
        scored=[{k: v for k, v in c.items() if k != "country"} for c in kept], queued=queued,
        restricted=[{k: v for k, v in c.items() if k != "country"} for c in restricted],
    )
    path = pathlib.Path(__file__).resolve().parent.parent / "site/esg-scores/companies.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(kept)} scored, {len(queued)} queued, {len(restricted)} on a restricted list ({len(held)} held for third-party links) -> {path}")
    if held:
        print("Held:", ", ".join(c["n"] for c in held))


if __name__ == "__main__":
    main()
