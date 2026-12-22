import urllib.request, urllib.parse, re, json, html
UA="Mozilla/5.0 (compatible; sourcemap-pages/1.0; +https://sourcemap.com; info@sourcemap.com)"
def g(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"}),timeout=40).read().decode("utf-8","replace")
def tx(b): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"(?is)<(script|style).*?</\1>"," ",b))))
def items(u,n=60):
    try:
        b=g(u); print("\n==",u)
        for i in re.findall(r"(?is)<item\b.*?</item>",b)[:n]:
            f=lambda t:(re.search(rf"(?is)<{t}[^>]*>(.*?)</{t}>",i) or [0,""])[1]
            print("  ",f("pubDate")[:22],"|",tx(f("title").replace("<![CDATA[","").replace("]]>",""))[:150],"|",f("link").strip()[:140])
    except Exception as e: print("FAIL",u,e)
for u in ["https://www.cbp.gov/rss/trade/forced-labor","https://www.cbp.gov/rss/trade","https://www.cbp.gov/rss/newsroom/media-releases","https://www.whitehouse.gov/presidential-actions/feed/","https://ustr.gov/rss.xml","https://www.internationaltradeinsights.com/feed/","https://www.thompsonhinesmartrade.com/feed/","https://www.cmtradelaw.com/feed/","https://www.dol.gov/rss/releases.xml"]: items(u,30)
b=g("https://content.govdelivery.com/accounts/USDHSCBP/widgets/USDHSCBP_WIDGET_2.rss")
its=re.findall(r"(?is)<item\b.*?</item>",b); print("CSMS items",len(its))
for i in its:
    t=tx(re.search(r"(?is)<title>(.*?)</title>",i)[1]); d=re.search(r"(?is)<pubDate>(.*?)</pubDate>",i)[1][:16]
    if re.search(r"(?i)import|forced|withhold|232|301|steel|alumin|polysil|robot|batter|mineral|uflpa|duties|proclam|ctpat|14411",t): print("  ",d,t[:170])
for u in ["https://www.cbp.gov/newsroom/national-media-release/cbp-modifies-withhold-release-order-giant-manufacturing-co-ltd","https://www.dhs.gov/uflpa-entity-list","https://www.cit.uscourts.gov/slip-opinions","https://www.cbp.gov/trade/strengthening-customs-enforcement","https://www.courtlistener.com/feed/search/?type=r&q=%22foreign+importers+of+record%22&court=cit&order_by=dateFiled+desc"]:
    try: t=tx(g(u)); k=max(0,t.find("Entity List",3000)-0) if "uflpa" in u else 1500; print("\n##",u,len(t),t[k:k+2600])
    except Exception as e: print("FAIL",u,e)
d=json.loads(g("https://www.federalregister.gov/api/v1/public-inspection-documents/current.json")); r=d.get("results",[]); print("PI",d.get("count"),json.dumps(r[0])[:1500] if r else d.keys())
for x in r:
    if re.search(r"(?i)import|301|232|forced|customs|covered",x.get("title") or ""): print("  PI",x.get("publication_date"),x["document_number"],x["title"][:160])
p=[("conditions[term]",'"section 232"'),("conditions[publication_date][gte]","2026-06-01"),("per_page","100")]+[("fields[]",f) for f in("title","document_number","publication_date","type","effective_on","abstract","html_url","executive_order_number","proclamation_number","citation")]
for x in json.loads(g("https://www.federalregister.gov/api/v1/documents.json?"+urllib.parse.urlencode(p)))["results"]:
    if "Foreign-Trade Zone" in x["title"]: continue
    print("232",x["publication_date"],x["document_number"],x["type"],x["citation"],x["effective_on"],x["proclamation_number"],x["title"][:150],"|",(x["abstract"] or "")[:420])
for n in ["2026-24367","2026-25558","2026-25552","2026-24712","2026-22385","2026-24863","2026-25491","2026-24549"]:
    x=json.loads(g(f"https://www.federalregister.gov/api/v1/documents/{n}.json")); print("\n@@",n,x["citation"],x["html_url"],x["dates"],"|",x["abstract"])
    if n in("2026-22385","2026-25552","2026-24712"):
        t=tx(g(x["body_html_url"])); print(t[:200]); [print("   ..",m) for m in re.findall(r"[^.]*(?:12:01 a\.m\.|percent|comments must|no later than)[^.]*\.",t)[:22]]
