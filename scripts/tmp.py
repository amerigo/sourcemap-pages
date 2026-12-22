import re,json,urllib.request,urllib.parse
import rule_sources as rs, fetch_eu_updates as eu
from concurrent.futures import ThreadPoolExecutor
U="""https://ec.europa.eu/commission/presscorner/api/rss?language=en
https://ec.europa.eu/commission/presscorner/api/rss
https://environment.ec.europa.eu/news_en
https://environment.ec.europa.eu/node/67/rss_en
https://green-forum.ec.europa.eu/news_en
https://green-forum.ec.europa.eu/deforestation-regulation-implementation_en
https://taxation-customs.ec.europa.eu/news_en
https://taxation-customs.ec.europa.eu/node/2/rss_en
https://taxation-customs.ec.europa.eu/carbon-border-adjustment-mechanism_en
https://single-market-economy.ec.europa.eu/news_en
https://single-market-economy.ec.europa.eu/node/2/rss_en
https://single-market-economy.ec.europa.eu/single-market/goods/forced-labour-regulation_en
https://policy.trade.ec.europa.eu/news_en
https://commission.europa.eu/news-and-media/news_en
https://echa.europa.eu/rss-feeds
https://echa.europa.eu/news-and-events/news-alerts/all-news/-/asset_publisher/rss
https://echa.europa.eu/candidate-list-table
https://echa.europa.eu/news
https://www.consilium.europa.eu/en/rss/pressreleases.ashx
https://www.consilium.europa.eu/en/press/press-releases/
https://www.europarl.europa.eu/rss/doc/press-releases/en.xml
https://www.europarl.europa.eu/rss/doc/top-stories/en.xml
https://curia.europa.eu/jcms/jcms/Jo2_7052/en/
https://curia.europa.eu/site/rss.jsp?lang=en&secondLang=fr
https://eur-lex.europa.eu/EN/display-feed.html?rssId=162
https://ec.europa.eu/info/law/better-regulation/brpapi/searchInitiatives?text=deforestation&language=EN&size=5
https://www.efrag.org/en/news-and-calendar/news
https://www.globalelr.com/feed/
https://www.insideenergyandenvironment.com/feed/
https://www.insidetradelaw.com/feed/
https://www.globaltradeandsanctionslaw.com/feed/
https://sustainabilitytoday.net/feed/
https://www.esgtoday.com/feed/
https://sustainablefutures.linklaters.com/rss
https://www.ropesgray.com/en/rss
https://viewpoints.reedsmith.com/rss
https://www.cooleyesg.com/feed/
https://esg.gtlaw.com/feed/
https://www.gtlaw-environmentalandenergy.com/feed/
https://www.eversheds-sutherland.com/en/global/rss
https://www.mayerbrown.com/en/rss
https://www.steptoe.com/en/news-publications/rss
https://www.natlawreview.com/recent-headlines/feed
https://www.environmentalleader.com/feed/
https://www.eudr.co/feed""".split()
def f(u):
    try:
        b=rs.get(u,25,tries=1); it=re.findall(r"(?is)<(?:item|entry)\b.*?</(?:item|entry)>",b)
        t=[rs.plain((re.search(r"(?is)<title[^>]*>(.*?)</title>",i) or [0,""])[1])[:95]+" | "+rs.plain((re.search(r"(?is)<(?:pubDate|updated|dc:date)[^>]*>(.*?)</",i) or [0,""])[1])[:16] for i in it[:4]]
        r=re.findall(r'(?:href|content)="([^"]*(?:rss|feed)[^"]*)"',b)[:6]
        return f"OK {len(b)} items={len(it)} {u}\n     {t if it else rs.plain(b)[:0]+str(sorted(set(r)))}"+("" if it or 'json' in u else "\n     TXT "+rs.plain(b)[1200:1800])
    except Exception as e: return f"FAIL {u} {e}"
with ThreadPoolExecutor(8) as p: print("\n".join(p.map(f,U)))
Q="""PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?base ?celex ?date ?title WHERE { VALUES ?base { %s } ?w cdm:resource_legal_id_celex ?base . ?act cdm:work_cites_work ?w ; cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?date . FILTER(?date >= "2026-09-15"^^xsd:date)
OPTIONAL { ?e cdm:expression_belongs_to_work ?act ; cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ENG> ; cdm:expression_title ?title . } } ORDER BY DESC(?date) LIMIT 400"""
try:
    b=urllib.parse.urlencode({"query":Q%" ".join(f'"{c}"^^xsd:string' for c in eu.WATCHES),"format":"application/sparql-results+json"}).encode()
    rows=json.load(urllib.request.urlopen(urllib.request.Request(eu.ENDPOINT,data=b,headers={"User-Agent":rs.UA,"Accept":"application/sparql-results+json"}),timeout=90))["results"]["bindings"]
    print("\nCITES",len(rows))
    for r in rows: print("  ",r["date"]["value"][:10],eu.WATCHES[r["base"]["value"]],r["celex"]["value"],r.get("title",{}).get("value","")[:210].replace("\n"," "))
except Exception as e: print("CITES FAIL",e)
