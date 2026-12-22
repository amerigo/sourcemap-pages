"""Sources for the EU rules page beyond EUR-Lex and the Commission's EUDR newsletter.

Official news that names a rule in its headline publishes by itself. Everything else is emailed
for a decision by review_queue.py. Standard library only.
"""
import datetime
import email.utils
import json
import re
import urllib.parse
import urllib.request

import rule_sources as rs

SINCE = "2026-11-15"

# The first pattern that matches decides the rule.
RULE_PATTERNS = [
    ("eudr", r"deforestation|\beudr\b"),
    ("euflr", r"forced[- ]labou?r"),
    ("csddd", r"\bcsddd\b|\bcs3d\b|sustainability due diligence|due diligence directive"),
    ("cbam", r"\bcbam\b|carbon border"),
    ("battery", r"\bbatter(y|ies)\b"),
    ("ppwr", r"\bpackaging\b|\bppwr\b"),
    ("cmr", r"conflict minerals?"),
    ("reach", r"(?-i:\bREACH\b)|\bsvhc|candidate list|\becha\b|\bpfas\b"),
    ("espr", r"ecodesign|digital product passport|\bdpp\b|\bespr\b|unsold (goods|products|apparel|textiles)|"
             r"circular economy act|european product act|circular textile"),
]
# Stories, events and interviews on official sites. They mention a rule but are not updates to it.
SOFT = re.compile(r"interview|webinar|highlights from|save the date|social reuse|inspire|how a |experience$|breakout|"
                  r"state aid|podcast|days 20|on tour|award ceremony", re.I)
RESOURCE = "Guidance and tools"
GUIDE = re.compile(r"\btemplate\b|\bguidance\b|user guide|\btraining\b|a conversation on|information session|technical documentation|repositor", re.I)


def rule_for(text):
    for rule, pattern in RULE_PATTERNS:
        if re.search(pattern, text, re.I):
            return rule
    return None


# auto: publishes by itself when the headline names a rule. The others are emailed for review.
FEEDS = [
    {"name": "Commission press corner", "url": "https://ec.europa.eu/commission/presscorner/api/rss?language=en", "type": "Commission news", "auto": True, "quiet": 10},
    {"name": "Commission environment news", "url": "https://environment.ec.europa.eu/node/92/rss_en", "type": "Commission news", "auto": True, "quiet": 21},
    {"name": "Commission tax and customs news", "url": "https://taxation-customs.ec.europa.eu/node/2/rss_en", "type": "Commission news", "auto": True, "quiet": 21},
    {"name": "Commission single market news", "url": "https://single-market-economy.ec.europa.eu/node/2/rss_en", "type": "Commission news", "auto": True, "quiet": 21},
    {"name": "Commission trade news", "url": "https://policy.trade.ec.europa.eu/node/2/rss_en", "type": "Commission news", "auto": True, "quiet": 30},
    {"name": "Council press releases", "url": "https://www.consilium.europa.eu/en/rss/pressreleases.ashx", "type": "Council news", "auto": True, "quiet": 21},
    {"name": "Parliament press releases", "url": "https://www.europarl.europa.eu/rss/doc/press-releases/en.xml", "type": "Parliament news", "auto": True, "quiet": 45},
    {"name": "Court of Justice press releases", "url": "https://curia.europa.eu/site/rss.jsp?lang=en&secondLang=fr", "type": "Court ruling", "quiet": 45, "body": True},
    {"name": "Commission Green Forum", "url": "https://green-forum.ec.europa.eu/node/2/rss_en", "type": RESOURCE, "quiet": 60},
    {"name": "Commission Joint Research Centre", "url": "https://joint-research-centre.ec.europa.eu/node/2/rss_en", "type": RESOURCE, "quiet": 30},
    {"name": "European Forest Institute newsletter", "url": "https://us2.campaign-archive.com/feed?u=8741d065199a8c8042f3d14f1&id=73204fb6f1", "type": RESOURCE, "quiet": 60},
    {"name": "Zero Deforestation Hub", "url": "https://zerodeforestationhub.eu/feed/", "type": RESOURCE, "quiet": 60},
    {"name": "World Resources Institute", "url": "https://www.wri.org/blog/rss.xml", "type": RESOURCE, "quiet": 21},
    {"name": "Preferred by Nature", "url": "https://www.preferredbynature.org/rss.xml", "type": RESOURCE, "quiet": 60},
    {"name": "Latham environment blog", "url": "https://www.globalelr.com/feed/", "type": "Analysis", "kind": "analysis", "quiet": 30},
    {"name": "Enviliance chemical and product rules", "url": "https://enviliance.com/feed", "type": "Analysis", "kind": "analysis", "quiet": 30, "only": "/regions/europe/"},
]


def items(feed, xml_text, since):
    """Every date in the feed, and the entries that match a rule."""
    dates, out = [], []
    for raw in re.findall(r"(?is)<item\b.*?</item>", xml_text):
        def field(tag):
            m = re.search(rf"(?is)<{tag}\b[^>]*>(.*?)</{tag}>", raw)
            return rs.plain(m[1]) if m else ""
        when = field("pubDate") or field("a10:updated") or field("dc:date")
        try:
            d = email.utils.parsedate_to_datetime(when) if "," in when else datetime.datetime.fromisoformat(when.replace("Z", "+00:00"))
            date = d.date().isoformat()
        except (TypeError, ValueError):
            continue
        dates.append(date)
        # Newsletter subjects can start with an emoji.
        title = re.sub(r"^\W+", "", re.sub(r"^Press release - ", "", field("title")))
        text = field("description")
        rule = rule_for(title) or (rule_for(text) if feed.get("body") else None)
        if date < since or not rule or SOFT.search(title) or re.match(r"daily news|entry into force or application", title, re.I):
            continue
        link = re.sub(r"^http://", "https://", field("link"))
        link = re.sub(r"[?&]utm_[^&]*", "", link)
        if feed.get("only") and feed["only"] not in link:
            continue
        # The first sentence of an official notice makes a usable summary.
        first = re.split(r"(?<=[.!?])\s", re.sub(r"^European Commission Press release Brussels, \d+ \w+ \d{4} ", "", text))[0]
        summary = first if feed.get("auto") and 30 < len(first) <= 260 else ""
        out.append({"date": date, "rule": rule, "type": RESOURCE if GUIDE.search(title) else feed["type"], "title": title, "summary": summary, "url": link,
                    "doc": link, "source": feed["name"], "kind": feed.get("kind", "official"), "official": [],
                    "excerpt": "" if feed.get("auto") else text[:500], "publish": bool(feed.get("auto"))})
    return dates, out


STOP = set("a an and as at by for from in into is it its of on or that the to with will new eu european commission council parliament".split())


def same_story(a, b):
    """The same event told by two sources: same rule, a few days apart, and a similar headline."""
    if a["rule"] != b["rule"]:
        return False
    gap = abs((datetime.date.fromisoformat(a["date"][:10]) - datetime.date.fromisoformat(b["date"][:10])).days)
    if gap > 4:
        return False
    words = lambda t: {re.sub(r"(ing|es|s|ed)$", "", w) for w in re.findall(r"[a-z0-9]{2,}", t.lower())} - STOP
    x, y = words(a["title"]), words(b["title"])
    return len(x & y) >= 3 and len(x & y) / min(len(x), len(y)) >= 0.4


# Proposals, communications and acts that mention a tracked regulation without being linked to it as an amendment.
CITES = """PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?base ?celex ?date ?title WHERE { VALUES ?base { %s } ?w cdm:resource_legal_id_celex ?base .
  ?act cdm:work_cites_work ?w ; cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?date . FILTER(?date >= "%s"^^xsd:date)
  OPTIONAL { ?e cdm:expression_belongs_to_work ?act ; cdm:expression_title ?title ;
    cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> . } } ORDER BY DESC(?date) LIMIT 400"""
WANTED = re.compile(r"^(5\d{4}(PC|DC|XC)|3\d{4}[RLD]|6\d{4}(CJ|TJ))")
ROUTINE = re.compile(r"anti-?dumping|subject to registration|not renewing the approval|expiry date of the approval|biocidal|state aid|"
                     r"report on the exercise of the delegation|programmes of measures", re.I)


def citing(watches, endpoint, since):
    values = " ".join(f'"{c}"^^xsd:string' for c in watches)
    body = urllib.parse.urlencode({"query": CITES % (values, since), "format": "application/sparql-results+json"}).encode()
    req = urllib.request.Request(endpoint, data=body, headers={"User-Agent": rs.UA, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        rows = json.load(resp)["results"]["bindings"]
    out = {}
    for r in rows:
        celex, title = r["celex"]["value"], " ".join(r.get("title", {}).get("value", "").split()).split("#")[0]
        if celex in out or not title or not WANTED.match(celex) or ROUTINE.search(title):
            continue
        rule = watches[r["base"]["value"]]
        # A headline that names the regulation by number is about that regulation.
        number = r["base"]["value"]
        named = f"{number[1:5]}/{int(number[6:])}" in title
        out[celex] = {"date": r["date"]["value"][:10], "rule": rule, "title": title, "summary": "", "doc": celex,
                      "type": "Proposal" if "PC" in celex else "Court ruling" if celex[0] == "6" else "Commission document" if celex[0] == "5" else "EU act",
                      "url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:" + celex, "source": "EUR-Lex",
                      "kind": "official", "official": [], "publish": named,
                      "why": "It cites a regulation on the page but is not linked to it as an amendment."}
    return out


# Open consultations on the Commission's Have your say portal.
HAVE_YOUR_SAY = "https://ec.europa.eu/info/law/better-regulation/brpapi/searchInitiatives?language=EN&size=25&text="
TOPICS = {"deforestation": "eudr", "forced labour": "euflr", "due diligence": "csddd", "batteries": "battery",
          "ecodesign": "espr", "carbon border adjustment": "cbam", "packaging waste": "ppwr", "conflict minerals": "cmr"}


def consultations(today):
    out, seen = {}, 0
    for text, rule in TOPICS.items():
        data = json.loads(rs.get(HAVE_YOUR_SAY + urllib.parse.quote(text)))
        for x in (data.get("initiativeResultDtoPage") or {}).get("content") or []:
            seen += 1
            title = x.get("shortTitle") or ""
            for s in x.get("currentStatuses") or []:
                end = str(s.get("feedbackEndDate") or "")[:10].replace("/", "-")
                start = str(s.get("feedbackStartDate") or "")[:10].replace("/", "-")
                if s.get("receivingFeedbackStatus") != "OPEN" or not end or end < today or rule_for(title) != rule:
                    continue
                n = int(x["id"])
                out[f"hys-{n}-{start}"] = {
                    "date": start or today, "rule": rule, "type": "Consultation", "title": "Open for feedback: " + title,
                    "summary": f"Feedback closes {rs.long_date(end)}.", "url": f"https://ec.europa.eu/info/law/better-regulation/have-your-say/initiatives/{n}_en",
                    "doc": f"hys-{n}-{start}", "source": "Have your say", "kind": "official", "official": [], "publish": False}
    if not seen:
        raise ValueError("The consultation search returned nothing.")
    return out
