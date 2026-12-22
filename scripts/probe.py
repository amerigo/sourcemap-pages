import urllib.request, urllib.parse, re, json
UA="Mozilla/5.0 (compatible; sourcemap-pages/1.0; +https://sourcemap.com; info@sourcemap.com)"
U="""https://content.govdelivery.com/accounts/USDHSCBP/widgets/USDHSCBP_WIDGET_2.rss
https://www.cbp.gov/rss
https://www.cbp.gov/newsroom/national-media-releases
https://www.cbp.gov/rss/newsroom/media-releases
https://www.cbp.gov/newsroom/media-releases/all
https://www.cbp.gov/trade/forced-labor/withhold-release-orders-findings
https://www.cbp.gov/trade/strengthening-customs-enforcement
https://www.fcc.gov/supplychain/coveredlist
https://www.fcc.gov/news-events/rss
https://docs.fcc.gov/public/rss/daily-digest.xml
https://www.fcc.gov/news-events/daily-digest
https://ustr.gov/about/policy-offices/press-office/press-releases
https://ustr.gov/rss.xml
https://www.whitehouse.gov/presidential-actions/feed/
https://www.dhs.gov/uflpa-entity-list
https://www.dhs.gov/news-releases/press-releases
https://www.bis.gov/news-updates
https://www.bis.gov/press-releases
https://www.sec.gov/news/pressreleases.rss
https://www.dol.gov/rss/releases.xml
https://www.cit.uscourts.gov/slip-opinions
https://www.courtlistener.com/feed/search/?type=r&q=%22foreign+importers+of+record%22&court=cit&order_by=dateFiled+desc
https://www.internationaltradeinsights.com/feed/
https://www.thompsonhinesmartrade.com/feed/
https://www.cmtradelaw.com/feed/
https://customsandinternationaltradelaw.com/feed/
https://www.ncbfaa.org/rss
https://www.federalregister.gov/api/v1/public-inspection-documents/current.json""".split()
for u in U:
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"}),timeout=30); b=r.read().decode("utf-8","replace")
        t=re.findall(r"(?is)<item\b.*?<title>(.*?)</title>",b)[:4] or re.findall(r"(?i)<title>(.*?)</title>",b)[:1]
        print("OK",r.status,len(b),u,[x[:90] for x in t]); 
        if "cbp.gov/rss" in u or "news-events/rss" in u: print("   FEEDS",sorted(set(re.findall(r'href="([^"]*(?:rss|feed|xml)[^"]*)"',b)))[:40])
        if "national-media" in u or "press-releases" in u or "coveredlist" in u or "daily-digest" in u: print("   HTML",re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",re.sub(r"(?is)<(script|style).*?</\1>"," ",b)))[1500:3300])
    except Exception as e: print("FAIL",u,e)
A="https://www.federalregister.gov/api/v1/documents.json?"
def q(term,ag=None,typ=None):
    p=[("conditions[term]",term),("conditions[publication_date][gte]","2026-11-01"),("per_page","60"),("order","newest")]
    if ag:p.append(("conditions[agencies][]",ag))
    if typ:p.append(("conditions[type][]",typ))
    p+=[("fields[]",f) for f in("title","document_number","publication_date","type")]
    try:
        d=json.load(urllib.request.urlopen(A+urllib.parse.urlencode(p),timeout=30))
        print("\n##",term,ag,typ,d.get("count"))
        for x in d.get("results",[]):print("  ",x["publication_date"],x["document_number"],x["type"],x["title"][:170])
    except Exception as e:print("FAIL",term,ag,e)
q('"section 232"'); q('"section 301"',"trade-representative-office-of-united-states"); q("","u-s-customs-and-border-protection")
q('"Covered List"'); q('"information and communications technology" supply chain',"industry-and-security-bureau"); q('"Uyghur Forced Labor Prevention Act"')
q('imports',None,"PRESDOCU"); q('"supply chain"',"defense-acquisition-regulations-system"); q('"forced labor"'); q('"Entity List"',"industry-and-security-bureau")
q('"conflict minerals"'); q('"critical minerals" OR "critical materials"'); q('RETN'); q("polysilicon")
