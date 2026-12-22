import re,json,urllib.parse
import rule_sources as rs, fetch_eu_updates as eu
def items(u,n=40,pat=None):
    try:
        b=rs.get(u,40); it=re.findall(r"(?is)<item\b.*?</item>",b); print("\n==",u,len(it))
        for i in it[:n]:
            g=lambda t:rs.plain((re.search(rf"(?is)<{t}[^>]*>(.*?)</{t}>",i) or [0,""])[1])
            if pat and not re.search(pat,g("title")+" "+g("description"),re.I): continue
            print("  ",g("pubDate")[:22],"|",g("title")[:170],"|",g("link")[:150],"|",g("description")[:200])
    except Exception as e: print("FAIL",u,e)
P=r"deforest|eudr|forced lab|due diligence|csddd|batter|ecodesign|passport|cbam|carbon border|packag|reach\b|chemical|pfas|conflict mineral|circular|omnibus|product act|sustainab|raw material|textile"
for u in ["https://ec.europa.eu/commission/presscorner/api/rss?language=en","https://environment.ec.europa.eu/node/92/rss_en","https://green-forum.ec.europa.eu/node/2/rss_en","https://taxation-customs.ec.europa.eu/node/2/rss_en","https://single-market-economy.ec.europa.eu/node/2/rss_en","https://policy.trade.ec.europa.eu/node/2/rss_en","https://www.consilium.europa.eu/en/rss/pressreleases.ashx","https://www.europarl.europa.eu/rss/doc/press-releases/en.xml","https://curia.europa.eu/site/rss.jsp?lang=en&secondLang=fr","https://www.globalelr.com/feed/","https://www.insideenergyandenvironment.com/feed/","https://www.esgtoday.com/feed/"]: items(u,40,P)
b=rs.get("https://www.consilium.europa.eu/en/rss/pressreleases.ashx"); print("CONSITEM",re.findall(r"(?is)<item\b.*?</item>",b)[0][:900])
b=rs.get("https://green-forum.ec.europa.eu/deforestation-regulation-implementation_en"); t=rs.plain(b); i=t.find("Latest"); print("GF",t[max(0,i):i+2500]); print(sorted(set(re.findall(r'href="([^"]*(?:deforest|eudr|traceab)[^"]*)"',b,re.I)))[:60])
d=json.loads(rs.get("https://ec.europa.eu/info/law/better-regulation/brpapi/searchInitiatives?text=deforestation&language=EN&size=3")); print("HYS",json.dumps(d)[:200]); 
try:
    for x in d["_embedded"]["initiativeResultDtoes"]: print(x.get("shortTitle"),x.get("id"),x.get("currentStatuses"))
except Exception as e: print(e, list(d))
b=rs.get(eu.NEWS_ARCHIVE); print("ARCH",rs.plain(b)[:3500])

from concurrent.futures import ThreadPoolExecutor
def f(u):
    try:
        b=rs.get(u,25,tries=1); it=re.findall(r"(?is)<(?:item|entry)\b.*?</(?:item|entry)>",b)
        t=[rs.plain((re.search(r"(?is)<title[^>]*>(.*?)</title>",i) or [0,""])[1])[:110]+" | "+rs.plain((re.search(r"(?is)<(?:pubDate|updated)[^>]*>(.*?)</",i) or [0,""])[1])[:16] for i in it[:8]]
        return f"X OK {len(b)} items={len(it)} {u}\n     {t if it else sorted(set(re.findall(r'(?:href)=.([^ >]*(?:rss|feed|eudr)[^ >]*)',b,re.I)))[:14]}"
    except Exception as e: return f"X FAIL {u} {e}"
U="https://efi.int/rss.xml https://efi.int/feed https://efi.int/news https://efi.int/eudr https://eudr.efi.int https://eudr-cop.efi.int https://euflegt.efi.int/rss https://euflegt.efi.int/news https://zerodeforestationhub.eu https://zerodeforestationhub.eu/feed/ https://www.efi.int/articles https://forest-observatory.ec.europa.eu https://www.fao.org/news/rss-feed/en/ https://joint-research-centre.ec.europa.eu/node/2/rss_en https://joint-research-centre.ec.europa.eu/jrc-news-and-updates_en https://www.wri.org/blog/rss.xml https://www.wri.org/rss.xml https://www.echa.europa.eu/web/guest/rss https://chem.echa.europa.eu https://transition-pathways.europa.eu/rss.xml https://www.oecd.org/en/rss.xml https://www.preferredbynature.org/rss.xml".split()
with ThreadPoolExecutor(8) as p: print("\n".join(p.map(f,U)))
