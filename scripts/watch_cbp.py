"""Flag new CBP guidance that the Federal Register search does not catch.

Usage: python3 scripts/watch_cbp.py

CBP announces most guidance in CSMS messages, which never appear in the Federal
Register. This script reads CBP's CSMS bulletin feed and keeps bulletins from the
last few days that match the rules on the US page. For each one it opens a GitHub
issue labeled cbp-watch, unless an issue with the same title already exists.
Nothing is published to the page. To publish a bulletin, add it to
scripts/curated.json and update the page text.

Runs in GitHub Actions with GITHUB_TOKEN and GITHUB_REPOSITORY set. Without them it
prints the matches and stops. Standard library only.
"""
import datetime
import email.utils
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET

FEED = "https://content.govdelivery.com/accounts/USDHSCBP/widgets/USDHSCBP_WIDGET_2.rss"
DAYS = 4  # The daily run can start late or be skipped, so look back a few days.
LABEL = "cbp-watch"

# Phrases that tie a bulletin to a rule on the US page.
TERMS = [
    "importer of record", "importers of record", "ior", "ctpat", "c-tpat",
    "14411", "strengthening customs enforcement", "supply chain visibility",
    "forced labor", "withhold release", "uflpa", "1307",
    "section 232", "section 301", "critical mineral",
]


def matches(text):
    words = " " + text.lower().replace("(", " ").replace(")", " ").replace(",", " ") + " "
    return [t for t in TERMS if (" " + t + " ") in words or (len(t) > 4 and t in words)]


def read_feed(xml_text, today, curated_titles):
    found = []
    for item in ET.fromstring(xml_text).iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc = item.findtext("description") or ""
        try:
            day = email.utils.parsedate_to_datetime(item.findtext("pubDate") or "").date()
        except (TypeError, ValueError):
            continue
        # A curated title can drop the "CSMS # 12345 - " prefix, so match it anywhere in the feed title.
        if (today - day).days > DAYS or any(t and t in title.lower() for t in curated_titles):
            continue
        hits = matches(title + " " + desc)
        if hits:
            found.append({"title": title, "link": link, "date": day.isoformat(), "terms": hits})
    return found


def github(method, path, body=None):
    req = urllib.request.Request(
        "https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"] + path,
        data=json.dumps(body).encode() if body is not None else None, method=method,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Accept": "application/vnd.github+json", "User-Agent": "sourcemap-pages"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def open_issues(found):
    existing = {i["title"] for i in github("GET", f"/issues?labels={LABEL}&state=all&per_page=100")}
    for f in found:
        title = "CBP: " + f["title"]
        if title in existing:
            continue
        body = (f"CBP published this CSMS message on {f['date']}. It mentions: {', '.join(f['terms'])}.\n\n"
                f"{f['link']}\n\n"
                "If it belongs on the US rules page, add it to scripts/curated.json and update the "
                "rule text and deadlines in site/us-trade-rules/index.html. Close this issue either way.")
        github("POST", "/issues", {"title": title, "body": body, "labels": [LABEL]})
        print("Opened issue:", title)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "curated.json")) as f:
        curated_titles = {e["title"].strip().lower() for e in json.load(f)}
    req = urllib.request.Request(FEED, headers={"User-Agent": "sourcemap-pages"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        xml_text = resp.read()
    today = datetime.datetime.now(datetime.timezone.utc).date()
    found = read_feed(xml_text, today, curated_titles)
    print(f"{len(found)} relevant CSMS messages in the last {DAYS} days")
    for f in found:
        print("-", f["date"], f["title"])
    if found and os.environ.get("GITHUB_TOKEN") and os.environ.get("GITHUB_REPOSITORY"):
        open_issues(found)


if __name__ == "__main__":
    try:
        main()
    except Exception as err:  # A failed check must not stop the page from publishing.
        print(f"CBP check failed: {err}", file=sys.stderr)
