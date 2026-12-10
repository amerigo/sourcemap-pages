"""Scored companies for the ESG score lookup page (site/esg-scores/).

Run: python3 scripts/esg_scores.py
Writes site/esg-scores/companies.json. The page reads that file.

Rules for every entry
- Scores come from the company's own public documents, published in the 12 months before `reviewed`.
- Each dimension is 0 to 4, or None when the pages that cover it were not read. None is shown as
  "Not assessed" and is left out of the average. A company needs MIN_DIMS scored dimensions to be rated.
- Every note states a fact from a source in `src`, with the page number where the document has one.
- The eighth dimension depends on the vertical (see VERTICALS).
"""
import json
import pathlib

MIN_DIMS = 6          # scored dimensions a company needs before it is rated
MIN_PEERS = 8         # rated companies a vertical needs before quartiles and grades are shown.
                      # With 4 peers a tie or a 0.1 difference decided an F, so the bar is 8.

COMMON_DIMS = ["Scope 1 and 2 targets", "Scope 3", "Renewable electricity", "Human rights",
               "Supplier assessments", "Water and waste", "Disclosure and assurance"]

# Forbes Global 2000 industry -> vertical shown on the page, and the vertical's own eighth dimension.
VERTICALS = {
    "Automotive": {"dim": "Minerals due diligence", "forbes": ["Consumer Durables"]},
}

SCALE = [
    "0: nothing found in the pages read.",
    "1: a policy or commitment only.",
    "2: data or a described process, without a quantified target or verification.",
    "3: a quantified target, or third-party verification, with progress figures.",
    "4: a target validated by the Science Based Targets initiative, or assured disclosure with targets and progress.",
]

SCORED = [
    dict(
        n="BMW Group", country="Germany", vertical="Automotive", rank=None, reviewed="2026-12-10",
        sc=[3, 3, 3, 3, 3, 3, 4, 2],
        notes=[
            "Target to cut Scope 1 and 2 emissions 46.2% by 2030 against 2019 (pp. 122, 128). 811,420 tons of CO2e in 2025, down 3.1% from 2024 (p. 127). The Science Based Targets initiative validated the earlier relative targets in 2020 and has not yet validated the absolute targets (p. 122).",
            "Scope 3 total of 127.5 million tons of CO2e in 2025 (p. 128). Target of 108.0 million tons by 2030, a 27.5% cut against 2019, covering more than 93% of Scope 3 emissions (pp. 122, 123).",
            "All external electricity for production at the plants has come from renewable sources since 2020 (p. 135). Renewables were 49.4% of total energy consumption in 2025 (p. 136).",
            "Supply chain due diligence process with a yearly effectiveness review (pp. 184, 185). 27 notifications of potential violations in 2025. 10 were resolved and none was found justified (pp. 186, 187).",
            "7,891 supplier sites assessed online and 102 inspected on site in 2025. 36 closure assessments, of which 32 confirmed that all priority findings were remedied (pp. 185, 186).",
            "Targets to cut potable water withdrawal and waste for disposal per vehicle 25% by 2030 against 2016. 1.62 cubic meters of water and 1.85 kilograms of waste per vehicle in 2025 (pp. 141, 155).",
            "Sustainability statement under the European Sustainability Reporting Standards. PricewaterhouseCoopers gave limited assurance on the statement and reasonable assurance on selected disclosures, including the emission targets (pp. 372 to 375).",
            "Conflict minerals traced to the smelter with Responsible Minerals Initiative tools. Member of the Initiative for Responsible Mining Assurance. Projects on cobalt, lithium, mica, natural rubber and nickel (pp. 186, 187). No smelter count or audit figures found.",
        ],
        src=[["BMW Group Report 2025", "https://www.bmwgroup.com/en/report/2025/downloads/BMW-Group-Report-2025-en.pdf", "2026-03-12"]],
    ),
    dict(
        n="Hyundai Motor", country="South Korea", vertical="Automotive", rank=75, reviewed="2026-12-10",
        sc=[4, 4, 3, 3, 3, 2, 4, 3],
        notes=[
            "Target to cut Scope 1 and 2 emissions 42% by 2030 against 2024 (p. 20). The report lists approval by the Science Based Targets initiative as a 2025 result (p. 20).",
            "Scope 3 total of 199.7 million tons of CO2e in 2025, reported by category (pp. 136, 161). Target to cut emissions from the use of sold products 63% by 2035 against 2024 (p. 20).",
            "35% renewable electricity across global sites in 2025 and 88% at sites outside Korea. Target of 100% outside Korea by 2027 and worldwide by 2045 (p. 20).",
            "An independent third party audited suppliers with alleged forced labor risks on site, and the risks were not substantiated (pp. 75, 77). 19 supply chain grievances received and resolved (p. 75).",
            "All Tier 1 suppliers assessed since 2022. 127 suppliers audited on site in 2025, and all 25 with potential violations completed corrective action plans (pp. 68, 77).",
            "91.1% of waste diverted from disposal in 2025 (pp. 46, 47). Water withdrawal of 20.6 million tons (p. 138). No group reduction target found for water or waste.",
            "GRI, TCFD and SASB indexes. DNV gave limited assurance on the report. Domestic Scope 1 and 2 verified at a reasonable level, and overseas Scope 1 and 2 and Scope 3 at a limited level (pp. 155 to 162).",
            "22 minerals managed under the OECD guidance, with smelters checked against the Responsible Minerals Assurance Process. A cobalt and copper operation in the Democratic Republic of the Congo was audited on site (pp. 70, 78, 79). No smelter count found.",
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
            "Mineral sourcing policy based on the OECD guidance. Yearly conflict minerals reporting template requests to suppliers, and battery material requests that identified smelters and mines (pp. 126, 127). No smelter count found.",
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
            "18 priority raw materials, including cobalt, lithium and the conflict minerals, managed under a system based on the OECD guidance. No smelter, audit or mine figures found in the pages read.",
        ],
        src=[
            ["Annual Report 2025, climate change", "https://annualreport2025.volkswagen-group.com/sustainability-report/environmental-information/climate-change.html", "2026"],
            ["Annual Report 2025, sustainability in the supply chain", "https://annualreport2025.volkswagen-group.com/sustainability-report/social-information/sustainability-in-the-supplychain.html", "2026"],
            ["Annual Report 2025, resource use and circular economy", "https://annualreport2025.volkswagen-group.com/sustainability-report/environmental-information/resource-use-and-circular-economy.html", "2026"],
            ["Annual Report 2025, about the sustainability report", "https://annualreport2025.volkswagen-group.com/sustainability-report/general-information/about-this-sustainability-report.html", "2026"],
        ],
    ),
]

# Companies 1 to 100 of the Forbes Global 2000 for 2026, as rank|company|country|Forbes industry.
# These appear in search as "Not scored yet" until they are scored. Ties share a rank.
TOP100 = """1|JPMorgan Chase|United States|Banking
2|Amazon|United States|Retail and Wholesale
3|Berkshire Hathaway|United States|Insurance
4|Alphabet|United States|IT Software & Services
5|Saudi Aramco|Saudi Arabia|Oil & Gas Operations
6|ICBC|China|Banking
7|Bank of America|United States|Banking
7|Microsoft|United States|IT Software & Services
9|China Construction Bank|China|Banking
10|Agricultural Bank of China|China|Banking
11|Apple|United States|Technology Hardware & Equipment
12|Bank of China|China|Banking
13|HSBC Holdings|United Kingdom|Banking
14|ExxonMobil|United States|Oil & Gas Operations
15|Samsung Electronics|South Korea|Technology Hardware & Equipment
16|Meta Platforms|United States|IT Software & Services
17|Toyota Motor|Japan|Consumer Durables
18|Citigroup|United States|Banking
19|Goldman Sachs Group|United States|Diversified Financials
20|Wells Fargo|United States|Banking
21|Morgan Stanley|United States|Diversified Financials
22|PetroChina|China|Oil & Gas Operations
23|Walmart|United States|Retailing
24|Royal Bank of Canada|Canada|Banking
25|Santander|Spain|Banking
26|Ping An Insurance Group|China|Insurance
27|NVIDIA|United States|Semiconductors
28|Shell|United Kingdom|Oil & Gas Operations
29|UnitedHealth Group|United States|Drugs & Biotechnology
30|Mitsubishi UFJ Financial|Japan|Banking
31|Taiwan Semiconductor|Taiwan|Semiconductors
32|Allianz|Germany|Insurance
33|Tencent Holdings|China|IT Software & Services
34|TD Bank Group|Canada|Banking
35|Chevron|United States|Oil & Gas Operations
36|China Mobile|Hong Kong|Telecommunications Services
37|BNP Paribas|France|Banking
38|Verizon Communications|United States|Telecommunications Services
39|AT&T|United States|Telecommunications Services
40|TotalEnergies|France|Oil & Gas Operations
41|Alibaba Group|China|Retailing
42|China Merchants Bank|China|Banking
43|Johnson & Johnson|United States|Drugs & Biotechnology
44|BBVA|Spain|Banking
45|Deutsche Telekom|Germany|Telecommunications Services
46|UBS|Switzerland|Diversified Financials
47|China Life Insurance|China|Insurance
48|SK Hynix|South Korea|Semiconductors
49|Sumitomo Mitsui Financial|Japan|Banking
50|American Express|United States|Business Services & Supplies
51|AXA Group|France|Insurance
52|Oracle|United States|IT Software & Services
53|Broadcom|United States|Semiconductors
54|SoftBank|Japan|Telecommunications Services
55|Reliance Industries|India|Oil & Gas Operations
56|Walt Disney|United States|Media
57|LVMH|France|Household & Personal Products
58|Bank of Communications|China|Banking
59|Nestlé|Switzerland|Food, Drink & Tobacco
60|Postal Savings Bank of China|China|Banking
61|Siemens|Germany|Capital Goods
62|State Bank of India|India|Banking
63|Petrobras|Brazil|Oil & Gas Operations
64|Comcast|United States|Media
64|Intesa Sanpaolo|Italy|Insurance
66|Procter & Gamble|United States|Household & Personal Products
67|Mizuho Financial|Japan|Banking
68|RTX|United States|Aerospace & Defense
69|Home Depot|United States|Retailing
70|HDFC Bank|India|Banking
71|Contemporary Amperex Technology|China|Capital Goods
71|Eli Lilly|United States|Drugs & Biotechnology
73|Zurich Insurance Group|Switzerland|Insurance
74|Commonwealth Bank|Australia|Banking
75|Hyundai Motor|South Korea|Consumer Durables
75|Itaú Unibanco Holding|Brazil|Banking
75|Roche Holding|Switzerland|Drugs & Biotechnology
78|IBM|United States|IT Software & Services
79|Chubb|Switzerland|Insurance
80|BMO|Canada|Banking
81|Credit Agricole|France|Banking
82|Hon Hai Precision|Taiwan|Technology Hardware & Equipment
83|Cisco Systems|United States|IT Software & Services
84|Sinopec|China|Oil & Gas Operations
85|CNOOC|Hong Kong|Oil & Gas Operations
86|Volkswagen Group|Germany|Consumer Durables
87|Costco Wholesale|United States|Retailing
88|Merck & Co.|United States|Drugs & Biotechnology
88|Micron Technology|United States|Semiconductors
90|PepsiCo|United States|Food, Drink & Tobacco
91|Pfizer|United States|Drugs & Biotechnology
92|Bank of Nova Scotia|Canada|Banking
93|Anheuser-Busch InBev|Belgium|Food, Drink & Tobacco
94|CITIC|China|Business Services & Supplies
95|NTT|Japan|Telecommunications Services
96|Tesla|United States|Consumer Durables
97|Airbus|Netherlands|Aerospace & Defense
97|UniCredit|Italy|Banking
99|Canadian Imperial Bank|Canada|Banking
100|Mitsubishi Corporation|Japan|Trading Companies"""

# Forbes industry names shown as page verticals where they differ.
VERTICAL_OF = {f: v for v, d in VERTICALS.items() for f in d["forbes"]}


def main():
    scored = {c["n"] for c in SCORED}
    ranked = {c["n"] for c in SCORED if c["rank"]}
    for c in SCORED:
        assert len(c["sc"]) == 8 and len(c["notes"]) == 8, c["n"]
        assert all(s is None or 0 <= s <= 4 for s in c["sc"]), c["n"]
        assert c["src"] and all(u.startswith("https://") for _, u, _ in c["src"]), c["n"]
    queued = []
    for line in TOP100.splitlines():
        rank, name, country, industry = line.split("|")
        if name not in scored:
            queued.append(dict(n=name, vertical=VERTICAL_OF.get(industry, industry), rank=int(rank)))
    missing = ranked - {l.split("|")[1] for l in TOP100.splitlines()}
    assert not missing, f"Scored companies missing from the list: {missing}"
    out = dict(
        updated=max(c["reviewed"] for c in SCORED), min_dims=MIN_DIMS, min_peers=MIN_PEERS,
        dims=COMMON_DIMS, verticals={v: d["dim"] for v, d in VERTICALS.items()}, scale=SCALE,
        list="Forbes Global 2000, 2026",
        scored=[{k: v for k, v in c.items() if k != "country"} for c in SCORED], queued=queued,
    )
    path = pathlib.Path(__file__).resolve().parent.parent / "site/esg-scores/companies.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(SCORED)} scored, {len(queued)} queued -> {path}")


if __name__ == "__main__":
    main()
