"""Email Leonardo every item that may belong on the US or EU rules page and did not publish by itself.

Usage: python3 scripts/review_queue.py state.json [--dry-run]

Each item opens one GitHub issue assigned to OWNER, and GitHub emails it. Replying "include" or
"skip" to that email records the decision (see review_decision.py). An item is raised once.
Unanswered items get a reminder after 3 and 7 days.

The script also watches the sources. A source that fails for a day, returns nothing it can read,
or goes quiet for longer than usual opens its own issue. Run after fetch_updates.py and fetch_eu_updates.py.
Standard library only.
"""
import datetime
import email.utils
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import eu_sources as es
import rule_sources as rs

long_date = rs.long_date

OWNER = "amerigo"
PAGE_NAMES = {"us": "US", "eu": "EU"}
START = "2026-12-14"   # Everything before this date was reviewed by hand on December 22, 2026.
LOOKBACK = 30          # Days. Long enough that an outage loses nothing.
MAX_NEW = 15           # Emails per run. The rest wait for the next run.

# kind: official sources can publish as they are. "analysis" is a law firm post, used as a cross-check.
# match "title" reads headlines only. quiet is the longest normal gap between items, in days.
FEEDS = [
    {"name": "CBP CSMS messages", "url": "https://content.govdelivery.com/accounts/USDHSCBP/widgets/USDHSCBP_WIDGET_2.rss",
     "type": "CSMS message", "match": "all", "quiet": 7},
    {"name": "CBP trade news", "url": "https://www.cbp.gov/rss/trade", "type": "CBP news release", "match": "title", "quiet": 30},
    {"name": "CBP news releases", "url": "https://www.cbp.gov/rss/newsroom/media-releases", "type": "CBP news release",
     "match": "title", "quiet": 7},
    {"name": "White House presidential actions", "url": "https://www.whitehouse.gov/presidential-actions/feed/",
     "type": "Presidential document", "match": "title", "quiet": 14,
     "also": r"\bimports?\b|tariff|\bduties\b|supply chain|customs"},
    {"name": "USTR press office", "url": "https://ustr.gov/rss.xml", "type": "USTR news release", "match": "title", "quiet": 21,
     "also": r"fact sheet.*(reciprocal trade|tariff)"},
    {"name": "SEC press releases", "url": "https://www.sec.gov/news/pressreleases.rss", "type": "SEC news release",
     "match": "title", "quiet": 14},
    {"name": "Department of Labor news", "url": "https://www.dol.gov/rss/releases.xml", "type": "Department of Labor news release",
     "match": "title", "quiet": 14},
    {"name": "Husch Blackwell trade blog", "url": "https://www.internationaltradeinsights.com/feed/", "type": "Analysis",
     "match": "title", "quiet": 30, "kind": "analysis"},
    {"name": "Thompson Hine SmarTrade", "url": "https://www.thompsonhinesmartrade.com/feed/", "type": "Analysis",
     "match": "title", "quiet": 21, "kind": "analysis"},
    {"name": "Crowell trade blog", "url": "https://www.cmtradelaw.com/feed/", "type": "Analysis",
     "match": "title", "quiet": 30, "kind": "analysis"},
]
# Court cases that can change a deadline on the page: CourtListener docket ID, rule, short name.
CASES = [("75500721", "cbp", "NCBFAA v. United States, No. 26-05841 (foreign importer of record rule)")]
DOCKET = "https://www.courtlistener.com/feed/search/?type=r&order_by=entry_date_filed+desc&q=docket_id%3A"
ROUTINE_FILING = re.compile(r"order of assignment|notice of appearance|disclosure (of|statement)|certificate of service|"
                            r"summons|admission pro hac", re.I)
OPINIONS = "https://www.cit.uscourts.gov/slip-opinions"
ENTITY_LIST = "https://www.dhs.gov/uflpa-entity-list"

# Official sites already read, or not useful as a source.
KNOWN_HOSTS = re.compile(r"(^|\.)govdelivery\.com$|(^|\.)(cbp|federalregister|govinfo|ustr|whitehouse|sec|dol|dhs|uscourts|fcc|congress|ecfr|"
                         r"regulations|house|senate|bis|commerce|justice|treasury|usitc|hts\.usitc|trade)\.gov$", re.I)


def feed_items(feed, xml_text, since):
    """All dated items, and the ones that match a rule."""
    dates, out = [], []
    for item in ET.fromstring(xml_text.strip().encode()).iter("item"):
        title = rs.plain(item.findtext("title"))
        try:
            date = email.utils.parsedate_to_datetime((item.findtext("pubDate") or "").strip()).date().isoformat()
        except (TypeError, ValueError):
            continue
        dates.append(date)
        body = rs.plain(item.findtext("description"))
        rule = rs.rule_for(title) or (rs.rule_for(body) if feed["match"] == "all" else None)
        if not rule and feed.get("also") and re.search(feed["also"], title, re.I):
            rule = "s301" if feed["type"].startswith("USTR") else "s232"
        if date < since or not rule or rs.IGNORE.search(title):
            continue
        link = re.sub(r"^http://", "https://", (item.findtext("link") or "").strip()).split("?")[0]
        full = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or item.findtext("description") or ""
        official = list(dict.fromkeys(re.findall(r'https?://[\w.-]+\.(?:gov|mil)[^\s"\'<>&]*', full)))
        out.append({"date": date, "rule": rule, "type": feed["type"], "title": title, "summary": "", "url": link,
                    "doc": link, "source": feed["name"], "kind": feed.get("kind", "official"), "official": official[:6]})
    return dates, out


def docket_items(xml_text, case, since):
    docket, rule, name = case
    dates, out = [], []
    for entry in re.findall(r"(?is)<entry\b.*?</entry>", xml_text):
        link = re.search(r'https://www\.courtlistener\.com/docket/[^"<\s]+', entry)
        filed = re.search(r"Filed (\d\d)/(\d\d)/(\d\d)", rs.plain(entry))
        if not link or not filed:
            continue
        date = f"20{filed[3]}-{filed[1]}-{filed[2]}"
        dates.append(date)
        parts = link[0].split("/docket/")[1].split("/")
        # Attachments have a second number. Only main filings are raised.
        if date < since or (len(parts) > 2 and parts[2].isdigit()):
            continue
        if ROUTINE_FILING.search(rs.plain(entry)):
            continue
        out.append({"date": date, "rule": rule, "type": "Court filing", "title": f"Filing {parts[1]} in {name}",
                    "summary": "", "url": link[0], "doc": link[0], "source": "Court of International Trade docket",
                    "kind": "official", "official": [], "excerpt": rs.plain(entry)[:900]})
    return dates, out


def opinion_items(page, since):
    """Court of International Trade opinions under 28 U.S.C. 1581(i), the usual route for a challenge to a trade measure."""
    text = rs.plain(page)
    dates, out = [], []
    row = re.compile(r"\b(\d\d-\d{1,3}) (.{5,260}?) (\d\d)/(\d\d)/(20\d\d) ((?:Consol\. )?[\d\- ]+) ([A-Z][\w\-' ]+?) 1581\((\w)\)")
    for m in row.finditer(text):
        date = f"{m[5]}-{m[3]}-{m[4]}"
        dates.append(date)
        if m[8] == "i" and date >= since:
            out.append({"date": date, "rule": "s232", "type": "Court opinion", "title": f"{m[2]}, Slip Op. {m[1]}",
                        "summary": "", "url": OPINIONS, "doc": "cit-" + m[1], "source": "Court of International Trade opinions",
                        "kind": "official", "official": []})
    return dates, out


def entity_list_items(page, since):
    text = rs.plain(page)
    dates = []
    for m in re.finditer(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (20\d\d)\b", text):
        dates.append(datetime.datetime.strptime(m[0], "%B %d, %Y").date().isoformat())
    latest = max(dates) if dates else ""
    if not latest or latest < since:
        return dates, []
    return dates, [{"date": latest, "rule": "forcedlabor", "type": "Entity list update",
                    "title": f"Additions to the restricted entity list for forced labor, {long_date(latest)}",
                    "summary": f"{dates.count(latest)} listing(s) dated {long_date(latest)}.", "url": ENTITY_LIST,
                    "doc": "entity-list-" + latest, "source": "DHS entity list", "kind": "official", "official": []}]


def new_hosts(items):
    """Official sites that law firm posts cite and that nothing here reads yet."""
    seen = {}
    for i in items:
        if i["kind"] != "analysis":
            continue
        for u in i["official"]:
            host = u.split("/")[2].lower()
            host = host[4:] if host.startswith("www.") else host
            if not KNOWN_HOSTS.search(host):
                seen.setdefault(host, (u, i))
    return [{"kind": "source", "date": i["date"], "rule": i["rule"], "type": "New source", "title": f"New source: {host}",
             "summary": "", "url": u, "doc": "source:" + host, "source": i["source"], "official": [i["url"]]}
            for host, (u, i) in seen.items()]


def issue_text(e):
    if e["kind"] == "source":
        return (f"Rules page source to review: {e['title'][12:]}",
                f"@{OWNER} A post on {e['source']} cites an official site that the rules pages do not read yet.\n\n"
                f"Example page: {e['url']}\nCited in: {e['official'][0]}\n\n"
                "**Reply `include` to have it added at the next weekly check, or `skip` to ignore it.**\n\n" + rs.pack(e))
    place = PAGE_NAMES[e.get("page", "us")]
    lines = [f"@{OWNER} This may belong on the {place} supply chain rules page. It is not published yet.", "",
             f"**{e['title']}**", f"{long_date(e['date'])}. {e['type']}. Source: {e['source']}.", e["url"], ""]
    if e.get("why"):
        lines += [e["why"], ""]
    if e.get("excerpt"):
        lines += ["> " + e["excerpt"].replace("@", "(at)"), ""]
    if e["kind"] == "analysis":
        lines += ["This is a law firm post, used as a cross-check. If the page already covers the event, reply `skip`."]
        if e["official"]:
            lines += ["Official pages it cites:"] + ["- " + u for u in e["official"]]
        lines += [""]
    lines += ["**Reply to this email with one of these on the first line:**", "",
              "- `include` publishes it as shown above.",
              "- `include: your one-line summary` publishes it with that summary.",
              "- `title: your title` publishes it under a different title.",
              "- `skip` leaves it off the page.", "", "It would appear under this rule: " + e["rule"] + ".", ""]
    return f"{place} rules page item to review: " + e["title"][:180], "\n".join(lines) + rs.pack(e)


def health(state, name, today, now, dates=None, error=None, quiet=None):
    """Update one source's record. Returns a problem description, or None."""
    s = state.setdefault(name, {})
    if error or (dates is not None and not dates):
        s.setdefault("failing_since", now)
        s["error"] = str(error or "The page loaded, but no dated items could be read from it.")[:300]
        hours = (datetime.datetime.fromisoformat(now) - datetime.datetime.fromisoformat(s["failing_since"])).total_seconds() / 3600
        return f"No successful read since {s['failing_since'][:16]} UTC. {s['error']}" if hours >= 24 else None
    s.pop("failing_since", None), s.pop("error", None)
    s["last_ok"] = now
    if dates:
        s["newest_item"] = max(dates)
        age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(s["newest_item"])).days
        if quiet and age > quiet:
            return f"The newest item is {age} days old. This source normally publishes at least every {quiet} days."
    return None


def main(state_path, dry):
    now_dt = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)
    now, today = now_dt.isoformat(), now_dt.date().isoformat()
    since = max(START, (now_dt.date() - datetime.timedelta(days=LOOKBACK)).isoformat())
    try:
        with open(state_path) as f:
            state = json.load(f)
    except (OSError, ValueError):
        state = {}
    with open(os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "near_misses.json")) as f:
        fetched = json.load(f)

    items, problems = [], {}
    def record(name, fn, quiet=None):
        try:
            dates, found = fn()
            problem = health(state, name, today, now, dates=dates, quiet=quiet)
        except Exception as err:
            found, problem = [], health(state, name, today, now, error=err)
            print(f"{name} failed: {err}", file=sys.stderr)
        problems[name] = problem
        items.extend(found)
        print(f"{name}: {len(found)} matching, newest {state[name].get('newest_item', 'none')}")

    for name in ("Federal Register search", "Federal Register public inspection", "CBP forced labor releases", "Approved items"):
        problems[name] = health(state, name, today, now, error="The last read failed." if name in fetched["failed"] else None)
    for feed in FEEDS:
        record(feed["name"], lambda: feed_items(feed, rs.get(feed["url"]), since), feed["quiet"])
    for case in CASES:
        record("Court docket " + case[0], lambda: docket_items(rs.get(DOCKET + case[0]), case, since))
    record("Court of International Trade opinions", lambda: opinion_items(rs.get(OPINIONS), since), 30)
    record("DHS entity list", lambda: entity_list_items(rs.get(ENTITY_LIST), since))
    for e in fetched["misses"]:
        if e["date"] >= since and e.get("rule") or (e["date"] >= since and rs.IGNORE.search(e["title"]) is None):
            why = ("The title names a jurisdiction, so it needs neutral wording before it goes on a public page. Reply with `title: ...`."
                   if rs.HOLD.search(e["title"]) else
                   "It matched a Federal Register search but not the title filter, so it did not publish by itself.")
            items.append({**e, "rule": e.get("rule") or "s232", "source": "Federal Register", "kind": "official", "official": [], "why": why})
    items += new_hosts(items)

    # Skip what is on the page, by document, link or title. A CSMS message about an order CBP also announced is a duplicate.
    on_page = fetched["entries"]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "curated.json")) as f:
        covered = {d for e in json.load(f) for d in e.get("covers", [])}
    keys = {e["doc"] for e in on_page} | {e["url"] for e in on_page} | covered
    titles = {re.sub(r"\W+", " ", e["title"].lower()).strip() for e in on_page}
    wro = [e["date"] for e in on_page if e["type"] == "Withhold Release Order"]
    def known(e):
        t = re.sub(r"\W+", " ", re.sub(r"^CSMS # ?\d+ - ", "", e["title"]).lower()).strip()
        near = lambda d: abs((datetime.date.fromisoformat(d) - datetime.date.fromisoformat(e["date"])).days) <= 3
        return (e["doc"] in keys or e["url"] in keys and e["kind"] != "source" or t in titles
                or (e["type"] == "CSMS message" and re.search(r"withhold release", e["title"], re.I) and any(map(near, wro))))
    fresh, taken = [], set()
    for e in sorted(items, key=lambda e: (e["kind"] == "analysis", e["date"])):
        t = e["title"].lower()
        if not known(e) and e["doc"] not in taken and t not in taken:
            taken |= {e["doc"], t}
            fresh.append(e)

    # The EU script already matched and compared its items, so only the source checks are left.
    try:
        with open(os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "near_misses_eu.json")) as f:
            eu = json.load(f)
    except (OSError, ValueError):
        eu = None
        problems["EU feed"] = health(state, "EU feed", today, now, error="The EU script did not finish.")
    if eu:
        problems["EU feed"] = health(state, "EU feed", today, now)
        quiet = {f["name"]: f["quiet"] for f in es.FEEDS}
        for name in ["EUR-Lex search", "Commission EUDR newsletter", "EUR-Lex citations", "Have your say consultations", *quiet]:
            dates = eu["dates"].get(name)
            problems["EU " + name] = health(state, "EU " + name, today, now, dates=dates, quiet=quiet.get(name),
                                            error="The last read failed." if name in eu["failed"] else None)
        fresh += [{**e, "page": "eu"} for e in eu["misses"] if e["date"] >= START]

    if dry:
        for e in fresh:
            print("WOULD EMAIL", e.get("page", "us").upper(), e["date"], e["rule"], e["source"], "|", e["title"], "|", e["url"])
        for name, p in problems.items():
            if p:
                print("SOURCE PROBLEM", name, "|", p)
    else:
        past = rs.issues(rs.REVIEW_LABEL)
        done = {(rs.unpack(i["body"]) or {}).get("doc") for i in past}
        fresh = [e for e in fresh if e["doc"] not in done]
        for e in fresh[:MAX_NEW]:
            title, body = issue_text(e)
            rs.github("POST", "/issues", {"title": title, "body": body, "labels": [rs.REVIEW_LABEL], "assignees": [OWNER]})
            print("Emailed:", title)
        remind(past, now_dt)
        report_problems(problems)
    with open(state_path, "w") as f:
        json.dump(state, f, indent=1, sort_keys=True)


def remind(past, now_dt):
    for i in past:
        if i["state"] != "open":
            continue
        age = (now_dt - datetime.datetime.fromisoformat(i["created_at"].rstrip("Z"))).days
        if (age >= 3 and i["comments"] == 0) or (age >= 7 and i["comments"] == 1):
            rs.github("POST", f"/issues/{i['number']}/comments",
                      {"body": f"@{OWNER} Reminder: this item has waited {age} days. Reply `include` or `skip`."})


def report_problems(problems):
    open_now = {i["title"]: i for i in rs.issues("source-down") if i["state"] == "open"}
    for name, problem in problems.items():
        title = "Rules page source needs attention: " + name
        if problem and title not in open_now:
            rs.github("POST", "/issues", {"title": title, "labels": ["source-down"], "assignees": [OWNER],
                      "body": f"@{OWNER} {name} may be missing updates.\n\n{problem}\n\nThis issue closes by itself when the source works again."})
        elif not problem and title in open_now:
            n = open_now[title]["number"]
            rs.github("POST", f"/issues/{n}/comments", {"body": "The source works again."})
            rs.github("PATCH", f"/issues/{n}", {"state": "closed"})


if __name__ == "__main__":
    main(sys.argv[1], "--dry-run" in sys.argv)
