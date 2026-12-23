"""Reads the yearly CSV files of the UK modern slavery statement registry into esg_data/uk_register.json.

Run: python3 scripts/esg_register.py FOLDER_WITH_uk_*.csv YYYY-MM-DD
Download the files from https://modern-slavery-statement-registry.service.gov.uk/ (Open Government Licence v3.0).
Keeps private organizations whose latest statement was added or updated on or after the date given.
Leaves out names of people, email addresses and postal addresses. Uses no AI.
"""
import collections
import csv
import datetime as dt
import glob
import json
import pathlib
import re
import sys

csv.field_size_limit(10 ** 9)
OUT = pathlib.Path(__file__).resolve().parent / "esg_data/uk_register.json"
OLD = json.loads(OUT.read_text(encoding="utf-8"))  # sector, answer and turnover lists stay in this order
SEC, L, T = OLD["sectors"], OLD["labels"], OLD["turnover"]
NO = {"Policies": "NoPolicies", "Training": "NoTraining", "WorkingConditionsEngagement": "NoEngagement",
      "SocialAudits": "NoSocialAudits", "GrievanceMechanisms": "NoGrievanceMechanisms"}
CORE = ["StatementIncludesOrgStructure", "StatementIncludesPolicies", "StatementIncludesRisksAssessment",
        "StatementIncludesDueDiligence", "StatementIncludesTraining", "StatementIncludesGoals"]
NOT_COMPANIES = {"Education and research", "Charitable / not-for-profit activities", "Public sector"}
day = lambda s: dt.datetime.strptime(s, "%d/%m/%Y").date() if re.fullmatch(r"\d\d/\d\d/\d{4}", s) else dt.date(2000, 1, 1)
clean = lambda s: re.sub(r"\s+", " ", s).strip()


def answer(r, key):
    """0: the organization says it has none. None: not answered. Otherwise one bit per answer chosen."""
    if r[NO[key]] == "Yes":
        return 0
    given = [x for x in r[key].split("\n") if x]
    bits = sum(1 << i for i, x in enumerate(L[key]) if x in given)
    return (bits | (1 << len(L[key]) if any(x not in L[key] for x in given) else 0)) or None


def main(folder, since):
    cut, best = dt.date.fromisoformat(since), {}
    for f in sorted(glob.glob(folder + "/uk_*.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8-sig", errors="replace")):
            if r["SectorType"] != "Private":
                continue
            r["_d"] = day(r["LastUpdated"])
            k = r["CompanyNumber"].strip().upper().lstrip("0") or re.sub(r"\W+", " ", r["OrganisationName"].lower()).strip()
            if k not in best or (r["StatementYear"], r["_d"]) > (best[k]["StatementYear"], best[k]["_d"]):
                best[k] = r
    rows, left_out = [], collections.Counter()
    for r in best.values():
        name = clean(r["OrganisationName"])
        s = [x for x in r["OrganisationSectors"].split("\n") if x]
        if r["_d"] < cut or not re.search("[A-Za-z]{2}", name) or (s and set(s) <= NOT_COMPANIES):
            left_out["older" if r["_d"] < cut else "not a company"] += 1
            continue
        tiers = [r[f"Risk{i}SupplyChainTier"] for i in "123"]
        rows.append(dict(
            n=name, no=r["CompanyNumber"].strip(), p=clean(r["ParentName"]), u=r["StatementSummaryURL"].split("/statement-summary/")[-1],
            s=[SEC.index(x) for x in s if x in SEC], t=T.index(r["Turnover"]) if r["Turnover"] in T else None,
            core=sum((r[c] == "Yes") << i for i, c in enumerate(CORE)),
            pol=answer(r, "Policies"), tr=answer(r, "Training"), en=answer(r, "WorkingConditionsEngagement"),
            au=answer(r, "SocialAudits"), gr=answer(r, "GrievanceMechanisms"),
            rk=sum(bool(r[f"Risk{i}"].strip()) for i in "123"), mit=sum(bool(r[f"Risk{i}Mitigation"].strip()) for i in "123"),
            tier=max(3 if "Tier 3" in t else 2 if "Tier 2" in t else 1 if "Tier 1" in t else 0 for t in tiers),
            prog=1 if len(r["DemonstrateProgress"].strip()) > 40 else None, d=r["_d"].isoformat(), end=r["StatementEndDate"]))
    OUT.write_text(json.dumps(dict(sectors=SEC, labels=L, turnover=T, rows=rows), ensure_ascii=False), encoding="utf-8")
    print(len(rows), "companies kept; left out:", dict(left_out))


if __name__ == "__main__":
    main(*sys.argv[1:3])
