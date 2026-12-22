import urllib.request, urllib.parse, re, json, html
UA="Mozilla/5.0 (compatible; sourcemap-pages/1.0; +https://sourcemap.com; info@sourcemap.com)"
def g(u): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":UA,"Accept":"*/*"}),timeout=40).read().decode("utf-8","replace")
def tx(b): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",re.sub(r"(?is)<(script|style).*?</\1>"," ",b))))
def sents(t,n=14):
    out=[]
    for m in re.findall(r"\([0-9a-z]+\) [^;]{40,900}?(?:12:01 a\.m\.|percent)[^;.]*",t): 
        if m[:120] not in [o[:120] for o in out]: out.append(m)
    for o in out[:n]: print("   ..",o[:700])
for n in ["2026-22049","2026-14990","2026-14334","2026-22385","2026-16979","2026-16400"]:
    try:
        x=json.loads(g(f"https://www.federalregister.gov/api/v1/documents/{n}.json")); print("\n@@",n,x["citation"],x.get("proclamation_number"),x.get("signing_date"),x["title"],x["html_url"]); t=tx(g(x["body_html_url"])); sents(t[t.find("hereby proclaim"):] if "hereby proclaim" in t else t)
    except Exception as e: print("FAIL",n,e)
try:
    t=tx(g("https://www.whitehouse.gov/presidential-actions/2026/12/adjusting-imports-of-anthracite-coal-into-the-united-states/")); print("\n@@ANTHRACITE",len(t)); i=t.find("ADJUSTING IMPORTS"); print(t[i:i+800]); sents(t[t.find("hereby proclaim"):])
except Exception as e: print("FAIL",e)
for q in ["docket_id:75500721"]:
    try:
        b=g("https://www.courtlistener.com/feed/search/?type=r&order_by=entry_date_filed+desc&q="+urllib.parse.quote(q)); print("\n@@CL",len(b)); print(b[:600]); [print("--",tx(html.unescape(e))[:900]) for e in re.findall(r"(?is)<entry>.*?</entry>",b)[:12]]
    except Exception as e: print("FAIL",e)
for u in ["https://www.courtlistener.com/docket/75500721/national-customs-brokers-and-forwarders-association-of-america-inc-v/"]:
    try: t=tx(g(u)); print("\n@@DK",t[1500:5000])
    except Exception as e: print("FAIL",u,e)
A="https://www.federalregister.gov/api/v1/documents.json?"
def q(term,ag=None,typ=None,since="2026-06-01"):
    p=[("conditions[term]",term),("conditions[publication_date][gte]",since),("per_page","60"),("order","newest")]
    if ag:p.append(("conditions[agencies][]",ag))
    for t in typ or []:p.append(("conditions[type][]",t))
    p+=[("fields[]",f) for f in("title","document_number","publication_date","type","effective_on","comments_close_on")]
    try:
        d=json.loads(g(A+urllib.parse.urlencode(p))); print("\n##",term,ag,typ,d.get("count"))
        for x in d.get("results",[]):print("  ",x["publication_date"],x["document_number"],x["type"],x["effective_on"],x["comments_close_on"],x["title"][:170])
    except Exception as e:print("FAIL",term,ag,e)
q('"Uyghur Forced Labor Prevention Act"',"homeland-security-department"); q("imports duties",None,["PRESDOCU"]); q("","u-s-customs-and-border-protection",["RULE","PRORULE"]); q('"covered materials" OR magnet OR tungsten OR "supply chain"',"defense-acquisition-regulations-system")
q('"information and communications technology and services"',"industry-and-security-bureau"); q('"section 301"',"trade-representative-office-of-united-states"); q('"14415"'); q('"14411"'); q('"conflict minerals"'); q('"goods produced" "forced labor" list',"labor-department"); q('"Covered List"',"federal-communications-commission")
