
import rule_sources as rs, review_queue as rq, urllib.request, io
from pypdf import PdfReader
d,f=rq.docket_items(rs.get(rq.DOCKET+"75500721"),rq.CASES[0],"2026-12-11")
for i in f: print("CASE",i["date"],i["url"].split("/")[5],i["excerpt"][:600])
for n in (17,20,22,23,24):
    try:
        b=urllib.request.urlopen(urllib.request.Request(f"https://storage.courtlistener.com/recap/gov.uscourts.cit.23929/gov.uscourts.cit.23929.{n}.0.pdf",headers={"User-Agent":rs.UA}),timeout=40).read()
        print("PDF",n," ".join(" ".join(p.extract_text() for p in PdfReader(io.BytesIO(b)).pages).split())[:6500])
    except Exception as e: print("PDF",n,"FAIL",e)
