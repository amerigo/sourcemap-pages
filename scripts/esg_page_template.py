"""Writes site/esg-scores/index.html, borrowing the head icons, styles, header and
privacy text from the US rules tracker so the two pages match."""
import re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = (ROOT / "site/us-trade-rules/index.html").read_text(encoding="utf-8")

icons = "\n".join(re.findall(r'<link rel="icon"[^>]*>', T))
style = re.search(r"<style>([\s\S]*?)</style>", T).group(1).replace('url("assets/fonts/', 'url("../us-trade-rules/assets/fonts/')
logo = re.search(r'<header class="site">[\s\S]*?(<img [^>]*>)', T).group(1)
services = re.search(r'<section class="block" aria-labelledby="h-svc">[\s\S]*?</section>', T).group(0)
privacy = re.findall(r"<p>(Sourcemap, Inc\. is the controller[\s\S]*?)</p>\s*<p>(Google \(Forms[\s\S]*?)</p>\s*<p>(We keep your details[\s\S]*?)</p>", T)[0]

TITLE = "Sourcemap | Free Company ESG Scorecards"
DESC = ("ESG scorecards for the world's largest companies and labor disclosure ratings for more than 11,000 more, "
        "from public documents of the past 12 months, with the evidence behind every score.")
URL = "https://amerigo.github.io/sourcemap-pages/esg-scores/"

EXTRA_CSS = r"""
/* ESG score lookup */
.search { display: flex; gap: 10px; margin: 0 0 14px; }
.search input { flex: 1; min-width: 0; padding: 12px 14px; font: inherit; color: var(--ink); background: var(--surface); border: 1px solid var(--rule); border-radius: 4px; }
.tw { overflow-x: auto; }
table.esg { width: 100%; min-width: 860px; border-collapse: collapse; font-size: 0.86rem; }
table.esg th { text-align: left; font-weight: 700; color: var(--ink-soft); font-size: 0.7rem; line-height: 1.3; padding: 8px 4px; border-bottom: 1px solid var(--rule); vertical-align: bottom; }
table.esg td { padding: 9px 4px; border-bottom: 1px solid var(--rule); vertical-align: middle; }
table.esg th.sc, table.esg td.sc { text-align: center; width: 62px; }
table.esg th.n, table.esg td.n { text-align: right; white-space: nowrap; }
table.esg td.sc span { display: block; padding: 6px 0; border-radius: 3px; font-weight: 700; border: 1px solid rgba(255, 255, 255, 0.28); }
.detail .drow b.s, .scale span { border: 1px solid rgba(255, 255, 255, 0.28); }
table.esg button.name { font: inherit; font-weight: 700; color: var(--ink); background: none; border: 0; padding: 0; cursor: pointer; text-align: left; text-decoration: underline; text-decoration-color: var(--rule); text-underline-offset: 3px; }
table.esg tr[aria-selected="true"] td { background: var(--surface); }
table.esg .muted, .muted { color: var(--ink-soft); }
.grade { display: inline-block; min-width: 30px; text-align: center; font-weight: 700; padding: 4px 8px; border-radius: 3px; border: 1px solid var(--rule); }
.g-A { background: #20305E; color: #FFFFFF; border-color: #20305E; } .g-B { background: #4AACDB; color: #FFFFFF; border-color: #4AACDB; }
.g-C { background: #CFE6F3; color: #12213F; border-color: #CFE6F3; } .g-F { background: #C23B2E; color: #FFFFFF; border-color: #C23B2E; }
.mini { font: inherit; font-size: 0.82rem; font-weight: 700; cursor: pointer; padding: 5px 10px; border-radius: 4px; border: 1px solid var(--rule); background: transparent; color: var(--ink); white-space: nowrap; }
.mini:hover { border-color: var(--blue-deep); color: var(--blue-deep); }
.mini[disabled] { opacity: 0.5; cursor: default; }
.count { color: var(--ink-soft); font-size: 0.88rem; margin: 12px 0 0; }
.detail { margin-top: 24px; border-top: 1px solid var(--rule); padding-top: 20px; }
.detail h3 { margin: 0 0 4px; font-size: 1.25rem; }
.detail .facts { display: flex; flex-wrap: wrap; gap: 6px 28px; color: var(--ink-soft); font-size: 0.92rem; margin: 0 0 14px; align-items: center; }
.detail .drow { display: grid; grid-template-columns: 44px 210px minmax(0, 1fr); gap: 4px 14px; padding: 10px 0; border-top: 1px solid var(--rule); font-size: 0.92rem; align-items: start; }
.detail .drow b.s { display: block; text-align: center; padding: 5px 0; border-radius: 3px; }
.detail .docs { font-size: 0.88rem; color: var(--ink-soft); margin: 14px 0; }
.detail .docs a, .method a { color: var(--ink); }
.detail .actions { display: flex; flex-wrap: wrap; gap: 8px; }
.method ul { margin: 0 0 16px; padding-left: 20px; max-width: 72ch; }
.method li { margin-bottom: 6px; }
.method h3 { font-size: 1rem; margin: 18px 0 8px; }
.scale { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 14px; }
.scale span { font-weight: 700; font-size: 0.85rem; padding: 5px 12px; border-radius: 3px; }
.picked { display: flex; flex-wrap: wrap; gap: 8px; margin: 6px 0 0; min-height: 34px; }
.picked .chip { cursor: pointer; }
.acct { border: 1px solid var(--rule); border-radius: 8px; padding: 18px 20px; margin: 0 0 22px; }
.acct h3 { margin: 0 0 6px; font-size: 1rem; }
.acct p { margin: 0 0 10px; color: var(--ink-soft); font-size: 0.92rem; }
.acct .line { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.acct input[type="email"] { flex: 1; min-width: 220px; padding: 10px 12px; font: inherit; color: var(--ink); background: var(--surface); border: 1px solid var(--rule); border-radius: 4px; }
.views { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 12px; }
.views .chip { font-weight: 700; }
.pick { display: block; margin: 0 0 14px; font-size: 0.88rem; color: var(--ink-soft); }
.pick select { font: inherit; color: var(--ink); background: var(--surface); border: 1px solid var(--rule); border-radius: 4px; padding: 8px 10px; margin-left: 8px; max-width: 100%; }
p.tcap { font-size: 1rem; font-weight: 700; margin: 18px 0 6px; color: var(--ink); }
table.esg.reg { min-width: 720px; }
table.esg.reg td.n { text-align: right; }
.lv { display: inline-block; font-weight: 700; font-size: 0.82rem; padding: 4px 9px; border-radius: 3px; border: 1px solid rgba(255, 255, 255, 0.28); white-space: nowrap; }
.themes { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 10px 22px; margin: 0 0 16px; }
.theme { font-size: 0.88rem; }
.theme .top { display: flex; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
.tbar { position: relative; height: 10px; background: var(--surface); border: 1px solid var(--rule); border-radius: 2px; }
.tbar i { position: absolute; left: 0; top: 0; bottom: 0; background: #4AACDB; }
.tbar u { position: absolute; top: -4px; bottom: -4px; width: 2px; background: var(--ink); }
.sg { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 6px 28px; margin: 0 0 14px; font-size: 0.92rem; }
.sg h4, .detail h4 { margin: 14px 0 6px; font-size: 0.95rem; }
.gn { margin: 0 0 14px; padding-left: 18px; font-size: 0.92rem; } .gn li { margin-bottom: 6px; } .gn a { color: var(--ink); }
.sg ul { margin: 0; padding-left: 18px; }
.detail .drow.reg { grid-template-columns: 76px 210px minmax(0, 1fr); }
.detail .drow .pa { display: block; font-weight: 400; font-size: 0.78rem; color: var(--ink-soft); }
.tps { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 4px 28px; font-size: 0.86rem; }
.tps h5 { margin: 8px 0 4px; font-size: 0.82rem; color: var(--ink-soft); }
.tps div p { margin: 0; padding: 3px 0; border-top: 1px solid var(--rule); display: flex; justify-content: space-between; gap: 10px; }
.tps .no { color: var(--ink-soft); }
.detail details { border-top: 1px solid var(--rule); padding: 10px 0; }
.detail summary { cursor: pointer; font-weight: 700; font-size: 0.95rem; }
table.cmp { width: 100%; border-collapse: collapse; font-size: 0.86rem; min-width: 560px; }
table.cmp th, table.cmp td { padding: 7px 8px; border-bottom: 1px solid var(--rule); text-align: center; vertical-align: middle; }
table.cmp th:first-child, table.cmp td:first-child { text-align: left; }
table.cmp td span { display: inline-block; min-width: 40px; padding: 5px 0; border-radius: 3px; font-weight: 700; border: 1px solid rgba(255, 255, 255, 0.28); }
@media print { .search, .views, .filters, .pick, .tw, .count, #track, .method, .hero, footer, .hnav, .actions, .block:not(:has(.detail)) { display: none !important; } }
@media (max-width: 560px) { .detail .drow, .detail .drow.reg { grid-template-columns: 44px minmax(0, 1fr); } .detail .drow .note { grid-column: 1 / -1; } }
"""

BODY = r"""
<div class="wrap">
  <header class="site">
    <a href="https://sourcemap.com">
      __LOGO__
    </a>
    <nav class="hnav"><a class="xlink" href="../us-trade-rules/">US rules</a><a class="xlink" href="../eu-supply-chain-rules/">EU rules</a><a class="btn quiet" href="#track">Track companies</a></nav>
  </header>

  <main>
    <div class="hero">
      <p class="title">ESG scores</p>
      <h1>Free Company ESG Scorecards</h1>
      <p class="lede">Search <b id="total">more than 12,000</b> companies. The largest have an ESG scorecard with eight dimensions, page-cited evidence, and a grade against peers. The others have a labor disclosure rating from the statement they filed with the UK government. Another <b id="n-screened">1,531,757</b> companies are screened against government lists and official records.</p>
      <p class="meta" id="meta">Loading the scores.</p>
    </div>

    <section class="block" aria-labelledby="h-find">
      <h2 id="h-find">Find a company</h2>
      <div class="search">
        <input type="search" id="q" placeholder="Company name" aria-label="Company name" autocomplete="off" maxlength="120">
      </div>
      <div class="views" id="views" role="group" aria-label="Type of rating"></div>
      <div class="filters" id="verticals" role="group" aria-label="Vertical"></div>
      <label class="pick" id="secpick" hidden>Sector<select id="sector"></select></label>
      <p class="tcap" id="cap1" hidden>ESG scorecards</p>
      <div class="tw">
        <table class="esg" id="tbl">
          <thead><tr id="esgh"></tr></thead>
          <tbody id="esgb"></tbody>
        </table>
      </div>
      <p class="count" id="count" role="status"></p>
      <p class="tcap" id="cap2" hidden>Labor disclosure ratings</p>
      <div class="tw">
        <table class="esg reg" id="tblr" hidden>
          <thead><tr><th scope="col">Company</th><th scope="col">Sector</th><th scope="col">Disclosure level</th><th scope="col" class="n">Points</th><th scope="col">Confidence</th><th scope="col"><span class="sr">Track</span></th></tr></thead>
          <tbody id="regb"></tbody>
        </table>
      </div>
      <p class="count" id="countr" role="status"></p>
      <p class="tcap" id="cap3" hidden>Screened companies</p>
      <div class="tw">
        <table class="esg reg" id="tbls" hidden>
          <thead><tr><th scope="col">Company</th><th scope="col">Country</th><th scope="col">Screening result</th><th scope="col">Checks run</th><th scope="col"><span class="sr">Correction</span></th></tr></thead>
          <tbody id="scrb"></tbody>
        </table>
      </div>
      <p class="count" id="counts" role="status"></p>
      <div class="detail" id="compare" hidden tabindex="-1"></div>
      <div class="detail" id="detail" hidden tabindex="-1"></div>
      <noscript><p>The scores and their sources are in <a href="companies.json">companies.json</a>.</p></noscript>
    </section>

    <section class="block method" aria-labelledby="h-method">
      <h2 id="h-method">Scoring method</h2>
      <h3>ESG scorecards</h3>
      <div class="scale" id="scale" aria-hidden="true"></div>
      <ul id="scale-list"></ul>
      <h3>Sources</h3>
      <ul>
        <li>Scores use only documents the company published in the 12 months before the review date: sustainability and annual reports, data books, stock exchange filings, and policy pages. A draft that the company published is used and marked as a draft.</li>
        <li>Every score has a note with the figure behind it and a link to the document.</li>
        <li>"Not assessed" means the pages on that dimension were not read. It does not count toward the average. A score of 0 means the documents were read and show nothing on that dimension.</li>
        <li>A company with fewer than <span id="min-dims">6</span> scored dimensions is shown as "Not enough public information" and has no grade. Where supply chain traceability does not apply, one fewer is needed.</li>
      </ul>
      <h3>Verticals, quartiles, and grades</h3>
      <ul>
        <li>Companies and industries come from the <span id="list-name">Forbes Global 2000</span>. The page also has manufacturers and processors that are not on that list: makers of textiles, food ingredients, electronics, packaging, chemicals, and parts. They are scored by the same rules and ranked in the vertical closest to their main product. The eight dimensions are the same for every company, with one exception: supply chain traceability is scored only in verticals with physical supply chains. It is shown as "n/a" for finance and services verticals and does not count toward their averages.</li>
        <li>The company score is the average of the company's own dimension scores, from 0 to 4. The vertical average is the average company score in its vertical.</li>
        <li>The quartile is the company's position among the scored companies in its vertical, by company score. Companies with the same score share the higher quartile.</li>
        <li>The grade follows the quartile: A for the first quartile, B for the second, C for the third, and F for the fourth. The rules below can then raise or limit it.</li>
        <li>A grade is a position among peers. One point on one dimension can change it.</li>
        <li>A company on a US government restricted entity list has no grade, score, or labor review here, whatever its own reports say. Its row links to the official notice. It ranks below every scored company in its vertical when quartiles are set. A subsidiary or a parent company of a listed company may appear separately.</li>
        <li>Quartiles and grades appear once <span id="min-peers">4</span> companies in a vertical are scored.</li>
      </ul>
      <h3>High-risk verticals</h3>
      <ul>
        <li>Luxury and jewelry, apparel and footwear, food, drink and tobacco, and food markets have a higher bar. It also applies to Marks &amp; Spencer, a retailer with large food sales. An A needs two conditions in the company's own documents. A company that misses one gets at most a B, and the A does not pass to the next company.</li>
        <li>The first condition is a measured share of a main material traced to a named point, such as a farm, mine, mill, slaughterhouse, or tannery. A country or a tier is not a named point.</li>
        <li>The second condition is a finding of forced labor, child labor, or a wage violation in the supply chain, with a number or a case, and the action taken.</li>
        <li>A company that meets both gets at least a C.</li>
        <li>"No supply chain labor findings disclosed" describes the documents read. It is not a statement on working conditions.</li>
      </ul>
      <h3>Traceability scores</h3>
      <ul>
        <li>The companies checked for these conditions, and the largest retailers, were scored again on a stricter traceability scale: 1 for a goal or policy, 2 for a described system, 3 for a measured share of at least one key material, and 4 for measured shares of the main materials with a target and outside verification.</li>
        <li>A certificate, such as Fairtrade, is recorded as a certificate. It does not count as traceability or due diligence by itself. A company without a public supplier list loses no points.</li>
      </ul>
      <h3>Court and agency findings on labor</h3>
      <ul>
        <li>A labor finding limits the grade to a B in every vertical while it is under appeal or for two years after the decision, unless the company's own report names it and says what was fixed.</li>
        <li>Forced labor and child labor count at any size. Other findings count when they cover 100 workers or more, cost 1 million US dollars or more, or concern a practice across sites. A worker's death counts at any size when a court or agency finds the company at fault. The date of the decision counts, also when the events are older. Settlements on discrimination count the same way as other settlements. A case of one person is shown and does not limit the grade.</li>
        <li>Only decisions of a court or agency, and settlements with an agency, count. Allegations, news reports, and lawsuits without a decision do not. A pending lawsuit on child labor, forced labor, or trafficking is shown on the card with the company's answer.</li>
        <li>Findings were searched for <span id="n-searched">94</span> companies, mostly in luxury, apparel, food, and retail. Every company with an A was also searched, with one or two searches each. For other companies, no finding shown means that no search was made.</li>
      </ul>
      <h3>Customers</h3>
      <p>Some companies rated here are or have been Sourcemap customers. The same rules apply to all, and only public documents are used.</p>
      <h3>Themes, strengths, and gaps</h3>
      <ul>
        <li>Environment is the average of the emissions targets, Scope 3, renewable electricity, and water and waste scores. Sustainable procurement is the average of supplier assessments and supply chain traceability. Labor and human rights is the human rights score. Themes do not change the grade.</li>
        <li>A strength is a dimension at least 0.75 points above the vertical average. A gap is at least 0.75 points below it.</li>
        <li>Confidence is High when every dimension that applies was assessed, Medium when one was not, and Low when more were not.</li>
      </ul>
      <h3>Topics found in the report</h3>
      <ul>
        <li>A word search of the company's full report looks for 34 topics in environment, labor and human rights, ethics, and sustainable procurement, and lists up to three pages for each. Page numbers count from the first page of the file.</li>
        <li>A topic found means that the report mentions it. It is not a score and does not judge performance. A topic not found may be covered in another document.</li>
      </ul>
      <h3>Labor and human rights reviews</h3>
      <p>For <span id="n-labor">1,457</span> companies, up to nine labor and human rights topics were scored 0 to 4 from several of their documents, such as the modern slavery statement, human rights policy, and supplier code of conduct. The review does not change the grade.</p>
      <ul>
        <li>1 is a policy. 2 is a process for the risk. 3 is a result with figures for that risk. 4 adds verified results, remediation, and targets.</li>
        <li>A general supplier audit figure scores 3 only when the document says the audits cover that risk. Union coverage alone scores 2. A statement that no cases were found is not a result by itself. Between two scores, the lower one is given.</li>
      </ul>
      <h3>Labor disclosure ratings</h3>
      <ul>
        <li>The source is the UK modern slavery statement registry, for private organizations whose statement was added or updated in the past 12 months. Public bodies, charities, and schools are left out. Subsidiaries that file or are named in a group statement are listed separately, with their parent company.</li>
        <li>The rating uses the answers each organization gave about its own statement. Sourcemap has not verified them. It rates disclosure, and it is not a finding on working conditions.</li>
        <li>Nine topics earn 0 to 2 points: 0 when the organization says it does not cover the topic, 1 when it does, and 2 when it gives detail, such as third-party or unannounced audits, risks beyond direct suppliers, or training for suppliers.</li>
        <li>A topic the organization did not answer is left out. The level is the share of the available points: Advanced from 85%, Established from 55%, Basic from 30%, and Limited below that.</li>
        <li>Confidence is High when all nine topics were answered, Medium for seven or eight, and Low when only the six yes or no questions were answered. Those six alone can earn at most 58%.</li>
        <li>Contains public sector information from the <a href="https://modern-slavery-statement-registry.service.gov.uk/" rel="noopener">modern slavery statement registry</a>, licensed under the <a href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/" rel="noopener">Open Government Licence v3.0</a> and downloaded on December 17, 2026.</li>
      </ul>
      <h3>Screened companies</h3>
      <ul>
        <li>A screening is a check of a company name against public lists and records. It is not a score, and it says nothing about what a company discloses.</li>
        <li>Every company is checked against government lists: US and EU sanctions lists, US export control lists, US Customs orders on forced labor, and the US government restricted entity list. Companies in the United States are also checked against federal enforcement records on the environment, workplace safety, and wages. Companies that filed a modern slavery statement in the United Kingdom, Canada, or Australia are checked against those registers. Companies taken from an official file of another country, such as a register of environmental penalties, safety convictions, or licensed plants, are checked against that file.</li>
        <li>High means the company is on a government list, or is registered in a region covered by a US forced labor import law. Medium means an official record of a violation, a penalty, or a decided or settled case. Each one is shown with its source.</li>
        <li>"No adverse record found" means only that the checks that were run found nothing. For most companies outside the United States the lists are the only check, so results cannot be compared between countries. The table shows which checks were run for each company.</li>
        <li>Each High or Medium result has a match confidence from 0 to 100, set by fixed rules. 100: the registration number is the same, or the match was checked by hand. 95: an official case tied to the company by hand. 90: the name in the record is the company's name, or the link comes from the ownership file the company itself filed. 85: the names are the same apart from the legal form. Results under 85 are not shown, and neither are possible matches that a person still has to check. The rules were tested on a sample: readers who did not see the score compared 800 matches above 85 with the source record, and 796 were the same company. The ties have not been reviewed one by one.</li>
        <li>Ownership counts. A company with a parent or a subsidiary on a government list, or with a subsidiary or branch registered in a region covered by a US forced labor import law, is Medium, and the row names the related company. So is a company that owns more than half of a company with a decided or settled case. Ownership comes from the Global Legal Entity Identifier index and is known only where companies have filed it.</li>
        <li>Company names come from public registers, among them the Global Legal Entity Identifier index. The search finds names that begin with the letters typed. Type at least three.</li>
      </ul>
      <h3>Corrections</h3>
      <p>A company that finds an error or has published a newer document can ask for a correction. Open the company and choose "Request a correction".</p>
    </section>

    __SERVICES__

    <section class="block" id="track" aria-labelledby="h-track">
      <h2 id="h-track">Track companies</h2>
      <div class="acct" id="acct" hidden></div>
      <form class="lead" id="lead" novalidate>
        <fieldset class="full">
          <legend>Companies to track, up to 10 at no charge</legend>
          <div class="picked" id="picked"></div>
          <p class="small" id="picked-msg">Find a company above and choose "Track". A company that is not scored yet is added to the scoring queue.</p>
        </fieldset>
        <div><label>Name<input type="text" name="name" autocomplete="name" required maxlength="120"></label></div>
        <div><label>Work email<input type="email" name="email" autocomplete="email" required maxlength="160"></label></div>
        <div><label>Company<input type="text" name="company" autocomplete="organization" required maxlength="160"></label></div>
        <div><label>Role (optional)<input type="text" name="role" autocomplete="organization-title" maxlength="120"></label></div>
        <div class="full"><label>Anything to add? (optional)<textarea name="message" rows="3" maxlength="1500"></textarea></label></div>
        <div class="hp" aria-hidden="true"><label>Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
        <div class="full consent"><label><input type="checkbox" name="marketing" value="yes"> Email me when a score on my list changes, and about Sourcemap products, services, and events. I can unsubscribe at any time.</label></div>
        <details class="full privacy">
          <summary>Privacy notice</summary>
          <p>__P1__</p>
          <p>__P2__</p>
          <p>__P3__</p>
          <p>This page sets no cookies. If you pick a light or dark theme, your browser remembers that choice. If you sign in, your browser keeps a sign-in token until you sign out.</p>
        </details>
        <div class="full"><button class="btn" type="submit">Send</button></div>
        <p class="small full" id="lead-msg" role="status"></p>
      </form>
    </section>
  </main>

  <div class="tip" id="tip" role="tooltip" hidden></div>

  <footer class="site">
    <p>Scores summarize public documents and link to each source. They are not investment advice and are not an audit. Sourcemap also tracks <a href="../us-trade-rules/">US</a> and <a href="../eu-supply-chain-rules/">EU supply chain rules</a>.</p>
    <p>Sourcemap Inc., 250 Broadway, New York, NY 10007, USA. <a href="https://sourcemap.com">sourcemap.com</a> · <a href="https://www.sourcemap.com/privacy-policy" rel="noopener">Privacy policy</a></p>
    <p>&copy; <span id="year">2026</span> Sourcemap Inc. All rights reserved.</p>
  </footer>
</div>
"""

JS = r"""
// Settings.
// Tracking requests go to the Google Form behind the Sourcemap leads sheet, as on the rules pages.
// Accounts are off until SUPABASE_URL and SUPABASE_KEY are filled in (see supabase/schema.sql).
const CONFIG = {
  DATA_URL: "companies.json",
  LEAD_ENDPOINT: "https://docs.google.com/forms/d/e/1FAIpQLSdaaMzG6w41Gdw0E1lulXqEZCd7qa4PC3qNEICF9CCx7b4FXQ/formResponse",
  FORM_FIELDS: {
    name: "entry.1908064722", email: "entry.514159524", company: "entry.1492191937",
    role: "entry.435172543", rules: "entry.599431733", message: "entry.772619566",
    check: "entry.789080800", page: "entry.2097769473", referrer: "entry.992871004",
  },
  DEMO_URL: "https://sourcemap.com/demo",
  SUPABASE_URL: "",
  SUPABASE_KEY: "",
  MAX_TRACKED: 10,
};
const PRIVACY_NOTICE_VERSION = "2026-12-10";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fold = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
$("year").textContent = new Date().getFullYear();

// Score colors, the same as the ESG scorecard in Sourcemap dashboards.
const SHADE = ["#EEF0F4", "#CFE6F3", "#8FC9E8", "#4AACDB", "#20305E"];
const cell = (v) => v == null
  ? `<span class="muted" title="Not assessed">n/a</span>`
  : `<span style="background:${SHADE[v]};color:${v >= 3 ? "#FFFFFF" : "#12213F"}">${v}</span>`;
const GRADE = ["A", "B", "C", "F"];
const ORD = ["1st", "2nd", "3rd", "4th"];

let D = null, ALL = [], vertical = "", selected = "";
let REG = null, REGQ = [], regLoad = null, LAB = null, view = "esg", sector = -1, shown = 50, VAVG = {}, VSCORE = {};
const compared = [];
const slug = (n) => fold(n).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
const LEVEL_SHADE = [4, 3, 1, 0];
const CONF = ["High", "Medium", "Low"];
const THEMES = [["Environment", [0, 1, 2, 5]], ["Labor and human rights", [3]], ["Sustainable procurement", [4, 7]], ["Disclosure and assurance", [6]]];
const THEME_NAME = { E: "Environment", L: "Labor and human rights", T: "Ethics", P: "Sustainable procurement" };
const mean = (a) => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
const theme = (sc, ix) => mean(ix.map((i) => sc[i]).filter((v) => v != null));
const lvl = (i) => `<span class="lv" style="background:${SHADE[LEVEL_SHADE[i]]};color:${i < 2 ? "#FFFFFF" : "#12213F"}">${REG.levels[i]}</span>`;
const MSS = "https://modern-slavery-statement-registry.service.gov.uk/statement-summary/";
// Most register names are filed in capitals. They are shown in title case for reading.
const nice = (n) => n === n.toUpperCase() && /[A-Z]{4}/.test(n)
  ? n.toLowerCase().replace(/(^|[\s(\-\/&.])([a-z])/g, (m, a, b) => a + b.toUpperCase()).replace(/\b(Uk|Plc|Llp|Usa|Eu|Gb|Ii|Iii|Iv|Nv|Bv|Ag|Sa|Hsbc|Bmw|Bp|Bt|It|Tv)\b/g, (m) => m.toUpperCase()).replace(/\b(And|Of|The|For|In)\b(?!$)/g, (m, x, o) => o ? m.toLowerCase() : m)
  : n;

function loadRegister() {
  return regLoad ||= fetch("register.json").then((r) => r.json()).then((d) => {
    REG = d;
    REGQ = d.rows.map((r) => fold(r[0] + " " + (r[2] >= 0 ? d.parents[r[2]] : "")));
    $("sector").innerHTML = `<option value="-1">Choose a sector</option>` + d.sectors.map((s, i) => [s, i, d.rows.filter((r) => r[4].includes(i)).length]).filter((x) => x[2]).sort((a, b) => a[0].localeCompare(b[0])).map(([s, i, n]) => `<option value="${i}">${esc(s)} (${n.toLocaleString("en-US")})</option>`).join("");
    render();
  }).catch(() => { regLoad = null; $("countr").textContent = "The labor disclosure ratings could not be loaded. Reload the page to try again."; });
}

function renderRegister(q) {
  const on = Boolean(q) || view === "labor";
  $("cap1").hidden = !q; $("cap2").hidden = !q;
  $("secpick").hidden = view !== "labor";
  let hits = [];
  if (on && REG && (q || sector >= 0)) {
    for (let i = 0; i < REG.rows.length; i++) if ((!q || REGQ[i].includes(q)) && (view !== "labor" || sector < 0 || REG.rows[i][4].includes(sector))) hits.push(i);
    // Names that start with the search come first, then the highest share of points.
    hits.sort((a, b) => (q ? REGQ[b].startsWith(q) - REGQ[a].startsWith(q) : 0) || REG.rows[b][7] - REG.rows[a][7] || REG.rows[a][9] - REG.rows[b][9] || REG.rows[a][0].localeCompare(REG.rows[b][0]));
  }
  $("tblr").hidden = !hits.length;
  $("regb").innerHTML = hits.slice(0, shown).map((i) => {
    const r = REG.rows[i], par = r[2] >= 0 ? REG.parents[r[2]] : "", t = tracked.includes(r[0]);
    return `<tr aria-selected="${selected === r[3]}"><td><button type="button" class="name" data-reg="${i}">${esc(nice(r[0]))}</button>${par ? `<br><span class="muted">${esc(nice(par))}</span>` : ""}</td><td>${esc(r[4].map((s) => REG.sectors[s])[0] || "")}</td>`
      + `<td>${lvl(r[8])}</td><td class="n">${r[7]}%</td><td>${CONF[r[9]]}</td><td><button type="button" class="mini" data-track="${esc(r[0])}"${t ? " disabled" : ""}>${t ? "Tracked" : "Track"}</button></td></tr>`;
  }).join("");
  $("countr").innerHTML = !on ? "" : !REG ? "Loading the labor disclosure ratings."
    : hits.length > shown ? `${Math.min(shown, hits.length)} of ${hits.length.toLocaleString("en-US")} companies shown. <button type="button" class="mini" data-more="1">Show 100 more</button>`
    : q && !hits.length ? "No match in the labor disclosure ratings." : !q && sector < 0 ? `Choose a sector, or search by company or parent name. ${REG.rows.length.toLocaleString("en-US")} companies are rated.` : `${hits.length.toLocaleString("en-US")} ${hits.length === 1 ? "company" : "companies"}.`;
}

// Screened companies: text files sorted by name key. The index gives the first key of each file.
let SCR = null, scrLoad = null, scrSeq = 0;
const SCRC = {};
const skey = (s) => s.normalize("NFKD").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
const REGION = (() => { try { return new Intl.DisplayNames(["en"], { type: "region" }); } catch { return null; } })();
const place = (cc) => { try { return (REGION && cc && REGION.of(cc)) || cc; } catch { return cc; } };
const SLV = { H: ["High", "#20305E", "#FFFFFF"], M: ["Medium", "#4AACDB", "#FFFFFF"], N: ["No adverse record found", "#EEF0F4", "#12213F"] };
const scrFile = (i) => SCRC[i] ||= fetch(`screened/${String(i).padStart(3, "0")}.txt`).then((r) => { if (!r.ok) throw 0; return r.text(); }).then((t) => t.split("\n").filter(Boolean).map((l) => l.split("\t")));
async function renderScreened(raw) {
  const seq = ++scrSeq, k = skey(raw);
  const show = (rows, note) => { if (seq !== scrSeq) return; $("cap3").hidden = !raw; $("tbls").hidden = !rows.length; $("scrb").innerHTML = rows.join(""); $("counts").innerHTML = note; };
  if (!raw) return show([], "");
  if (k.length < 3) return show([], "Type at least three letters to search the screened companies.");
  try {
    SCR ||= await (scrLoad ||= fetch("screened/index.json").then((r) => r.json()));
    const f = SCR.first, end = k + "\uffff";
    let lo = 0, hi = 0;
    for (let i = 0; i < f.length; i++) { if (f[i] < k) lo = i; if (f[i] < end) hi = i; }
    if (hi - lo > 3) return show([], "Too many companies begin with these letters. Type more of the name.");
    const files = await Promise.all(Array.from({ length: hi - lo + 1 }, (_, j) => scrFile(lo + j)));
    const seen = new Set(), hits = [];
    for (const r of files.flat()) {
      if (!(skey(r[0]).startsWith(k) || (r[1] && skey(r[1]).startsWith(k)))) continue;
      const id = r.join("|");
      if (!seen.has(id)) { seen.add(id); hits.push(r); }
    }
    const order = { H: 0, M: 1, N: 2 };
    hits.sort((a, b) => order[a[3][0]] - order[b[3][0]] || a[0].localeCompare(b[0]));
    const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };
    const rows = hits.slice(0, shown).map((r) => {
      const [label, bg, fg] = SLV[r[3][0]], fl = +r[3].slice(1);
      const checks = [fl & 1 ? "Government lists" : "Government lists, in part", fl & 2 ? "US enforcement records" : "", fl & 4 ? "Statement register" : "", fl & 8 ? "Official files of its country" : ""].filter(Boolean).join("; ");
      const links = (r[5] || "").split("|").filter((u) => /^https:\/\//.test(u) && host(u)).map((u) => `<a href="${esc(u)}" rel="noopener nofollow">${esc(host(u))}</a>`).join(", ");
      return `<tr><td>${esc(nice(r[0]))}${r[1] ? `<br><span class="muted">${esc(r[1])}</span>` : ""}</td><td>${esc(place(r[2]))}${r[7] ? `<br><span class="muted">${esc(r[7])}</span>` : ""}</td>`
        + `<td><span class="lv" style="background:${bg};color:${fg}">${label}</span>${r[4] ? `<br><span class="muted">${esc(r[4].replace(/\.$/, ""))}${links ? `. Source: ${links}` : ""}${r[6] ? `<br>Match confidence: ${+r[6]} of 100` : ""}</span>` : ""}</td>`
        + `<td>${checks}</td><td><button type="button" class="mini" data-fix="${esc(r[0])}">Request a correction</button></td></tr>`;
    });
    show(rows, !hits.length ? "No match in the screened companies. The search finds names that begin with the letters typed."
      : hits.length > shown ? `${shown} of ${hits.length.toLocaleString("en-US")} screened companies shown. <button type="button" class="mini" data-more="1">Show 100 more</button>`
      : `${hits.length.toLocaleString("en-US")} screened ${hits.length === 1 ? "company" : "companies"}.`);
  } catch (e) { scrLoad = null; show([], "The screened companies could not be loaded. Reload the page to try again."); }
}

function openRegister(i) {
  const r = REG.rows[i]; selected = r[3];
  const pts = [...r[6]].map((x) => x === "-" ? null : +x), par = r[2] >= 0 ? REG.parents[r[2]] : "";
  const peers = REG.rows.filter((x) => x[4][0] === r[4][0]);
  const below = Math.round(100 * peers.filter((x) => x[7] < r[7]).length / peers.length);
  const pick = (key, mask, extra) => mask ? REG.labels[key].filter((_, k) => mask >> k & 1).map((x) => esc(x.replace(/labour/g, "labor").replace(/organisation/g, "organization"))).join("; ") + (mask >> REG.labels[key].length & 1 ? "; other" : "") : extra;
  const had = (k, yes, no) => pts[k] == null ? "Not answered by the organization." : pts[k] === 0 ? no : yes;
  const notes = [
    had(0, "The statement covers it.", "The organization says its statement does not cover it."),
    had(1, pick("Policies", r[10], "The statement covers policies. The organization did not list them."), "The organization says it has no policies on this, or that its statement does not cover them."),
    had(2, r[15] ? `${r[15]} ${r[15] === 1 ? "risk" : "risks"} described.` : "The statement covers it. No risk was described in the registry.", "The organization says its statement does not cover it."),
    had(3, r[16] ? `Risks identified as far as Tier ${r[16]}${r[16] === 3 ? " and below" : ""}.` : "The statement covers it. No supply chain tier was named in the registry.", "The organization says its statement does not cover it."),
    had(4, pick("Training", r[11], "The statement covers training. The organization did not say who is trained."), "The organization says it gives no training on this, or that its statement does not cover it."),
    had(5, pts[5] === 2 ? "The statement covers goals, and the registry entry describes progress." : "The statement covers goals. No progress was described in the registry.", "The organization says its statement does not cover it."),
    had(6, pick("WorkingConditionsEngagement", r[12], ""), "The organization says it did not engage with others on this."),
    had(7, pick("SocialAudits", r[13], ""), "The organization says it used no workplace audits."),
    had(8, pick("GrievanceMechanisms", r[14], ""), "The organization says it has no such channel."),
  ];
  const W = ["None", "Covered", "Detailed"], S = [0, 2, 4];
  const sib = r[2] >= 0 ? REG.rows.filter((x) => x[2] === r[2]).length : REG.rows.filter((x) => x[2] >= 0 && REG.parents[x[2]] === r[0]).length;
  $("detail").innerHTML = `<h3>${esc(nice(r[0]))}</h3>
    <p class="facts"><span>${lvl(r[8])} ${r[7]}% of the available points</span><span>Confidence: ${CONF[r[9]]}</span><span>Above ${below}% of ${peers.length.toLocaleString("en-US")} companies in the sector</span></p>
    <p class="facts">${par ? `<span>Parent: ${esc(nice(par))}</span>` : ""}${sib > 1 ? `<span>${sib} companies of the group are rated</span>` : ""}${r[4].length ? `<span>${r[4].map((s) => esc(REG.sectors[s])).join("; ")}</span>` : ""}${r[5] >= 0 ? `<span>Turnover: ${esc(REG.turnover[r[5]])}</span>` : ""}${r[1] ? `<span>Company number ${esc(r[1])}</span>` : ""}<span>Statement updated ${esc(fmt(r[17]))}</span></p>`
    + REG.topics.map((t, k) => `<div class="drow reg"><b class="s" style="font-size:0.78rem;${pts[k] == null ? "" : `background:${SHADE[S[pts[k]]]};color:${pts[k] === 2 ? "#FFFFFF" : "#12213F"}`}">${pts[k] == null ? "n/a" : W[pts[k]]}</b><b>${esc(t)}</b><span class="note">${notes[k]}</span></div>`).join("")
    + (r[19] ? `<div id="lab"></div>` : "")
    + `<p class="docs">Source: <a href="${MSS}${esc(r[3])}" rel="noopener">registry entry and statement</a>. The answers are the organization's own and have not been verified.</p>
    <div class="actions">${r[18] ? `<button type="button" class="mini" data-open="${esc(r[18])}">ESG scorecard of ${esc(r[18])}</button>` : ""}<button type="button" class="mini" data-track="${esc(r[0])}">Track this company</button><button type="button" class="mini" data-link="r=${esc(r[3])}">Copy link</button><button type="button" class="mini" data-fix="${esc(r[0])}">Request a correction</button></div>`;
  $("detail").hidden = false;
  if (r[19]) labor(r[19]);
  history.replaceState(null, "", "#r=" + r[3]);
  render(); reveal("detail");
}
function reveal(id) { $(id).focus({ preventScroll: true }); $(id).scrollIntoView({ block: "start", behavior: "smooth" }); }

// Labor and human rights review, loaded when a company that has one is opened.
let labLoad = null;
async function labor(name) {
  LAB ||= await (labLoad ||= fetch("labor.json").then((r) => r.json()));
  const x = LAB.reviews[name], box = $("lab");
  if (!x || !box) return;
  const v = x[1].filter((s) => s != null);
  box.innerHTML = `<details><summary>Labor and human rights review: ${v.length} topics scored, average ${mean(v).toFixed(1)} of 4</summary>`
    + LAB.topics.map((t, i) => `<div class="drow"><b class="s" style="${x[1][i] == null ? "" : `background:${SHADE[x[1][i]]};color:${x[1][i] >= 3 ? "#FFFFFF" : "#12213F"}`}">${x[1][i] ?? "n/a"}</b><b>${esc(t)}</b><span class="note">${esc(x[2][i])}</span></div>`).join("")
    + `<p class="docs">Documents: ${x[3].map((s) => `<a href="${esc(s[1])}" rel="noopener">${esc(s[0])}</a>`).join(" · ")}. Reviewed ${esc(fmt(x[0]))}.</p></details>`;
}

function renderCompare() {
  const box = $("compare"), cs = compared.map((n) => ALL.find((c) => c.n === n));
  box.hidden = !cs.length;
  if (!cs.length) return;
  const row = (h, f) => `<tr><td>${h}</td>${cs.map((c) => `<td>${f(c)}</td>`).join("")}</tr>`;
  box.innerHTML = `<h3>Comparison</h3><div class="tw"><table class="cmp"><thead><tr><th></th>${cs.map((c) => `<th scope="col">${esc(c.n)}<br><button type="button" class="mini" data-uncmp="${esc(c.n)}">Remove</button></th>`).join("")}</tr></thead><tbody>`
    + row("Vertical", (c) => esc(c.vertical)) + row("Grade", gradeCell) + row("Company score, of 4", (c) => c.avg == null ? "n/a" : c.avg.toFixed(1)) + row("Vertical average", (c) => VSCORE[c.vertical] == null ? "n/a" : VSCORE[c.vertical].toFixed(1))
    + D.dims.map((d, i) => row(esc(d), (c) => cell(c.sc[i]))).join("") + `</tbody></table></div><p class="count">${cs.length < 4 ? "Open another company and choose Compare to add it, up to four. " : ""}Grades compare each company with its own vertical.</p>`;
}
const tracked = [];

// The grade follows the quartile. Then: at least a C for a company that meets both conditions of a high-risk
// vertical, at most a B for one that does not, and at most a B while a labor finding counts.
const counts = (f) => {
  if (!f.caps) return false;
  if (/appeal/.test(f.status)) return true;
  const d = new Date((f.date.length === 7 ? f.date + "-28" : f.date) + "T12:00:00Z");
  d.setUTCFullYear(d.getUTCFullYear() + 2);
  return d >= new Date();
};
function grade(c, high) {
  c.g = c.q; c.why = [];
  const both = c.cond && c.cond[0] && c.cond[1];
  if (high && both && c.g === 3) { c.g = 2; c.why.push("Raised to a C: both conditions below are met."); }
  if (high && !both && c.g === 0) { c.g = 1; c.why.push(c.cond ? "Limited to a B: an A needs both conditions below." : "Limited to a B: the two conditions for an A in this vertical have not been checked yet for this company."); }
  if ((c.find || []).some(counts)) {
    if (c.g === 0) { c.g = 1; c.why.push("Limited to a B: a court or agency finding on labor counts."); }
    else if (c.q === 0) c.why.push("A court or agency finding on labor also limits this company to a B.");
  }
}

function prepare(data) {
  D = data;
  const scored = data.scored.map((c) => {
    const vals = c.sc.filter((v) => v != null);
    // Verticals without supply chain traceability have seven dimensions, so they need one fewer score.
    const rated = vals.length >= data.min_dims - ((data.no_traceability || []).includes(c.vertical) ? 1 : 0);
    return { ...c, scoredFlag: true, rated, avg: rated ? vals.reduce((a, b) => a + b, 0) / vals.length : null };
  });
  // Quartile and grade within the vertical, once enough peers are scored.
  for (const v of new Set(scored.map((c) => c.vertical))) {
    const peers = scored.filter((c) => c.vertical === v && c.rated && !c.fr);
    // A listed company has no score. It ranks below every scored company, so leaving it out lowers nobody's grade.
    const below = (data.restricted || []).filter((c) => c.vertical === v).length;
    for (const c of peers) {
      c.peers = peers.length;
      if (peers.length < data.min_peers) continue;
      // Companies with the same average share the higher quartile.
      const pct = 100 * (below + peers.filter((p) => p.avg <= c.avg).length - 1) / (below + peers.length);
      c.q = pct >= 75 ? 0 : pct >= 50 ? 1 : pct >= 25 ? 2 : 3;
      grade(c, (data.high_bar || []).includes(v) || (data.also_high_bar || []).includes(c.n));
    }
  }
  for (const v of new Set(scored.map((c) => c.vertical))) {
    const cs = scored.filter((c) => c.vertical === v && c.rated && !c.fr);
    VSCORE[v] = cs.length >= 5 ? mean(cs.map((c) => c.avg)) : null;
    VAVG[v] = data.dims.map((_, i) => { const a = cs.map((c) => c.sc[i]).filter((x) => x != null); return a.length >= 5 ? mean(a) : null; });
  }
  // Lowest average first, as in the dashboard scorecard. Unrated companies follow, then the queue by list rank.
  scored.sort((a, b) => (a.avg ?? 9) - (b.avg ?? 9) || a.n.localeCompare(b.n));
  // Companies on a government restricted list come first and have no grade.
  ALL = (data.restricted || []).map((c) => ({ ...c, scoredFlag: false, listed: true })).concat(scored, data.queued.map((c) => ({ ...c, scoredFlag: false })).sort((a, b) => a.rank - b.rank));
}

const dimsFor = () => D.dims;

const LISTED = (c) => `On a US government restricted entity list. Not graded. <a href="${esc(c.src[1])}" rel="noopener">${esc(c.src[0])}</a>`;

function gradeCell(c) {
  if (c.listed) return LISTED(c);
  if (!c.scoredFlag) return `<span class="muted">Not scored yet</span>`;
  if (!c.rated) return `<span class="muted">Not enough public information</span>`;
  if (c.fr) return `<span class="muted" title="Scored from selected passages. The grade follows once the full report is read.">First reading</span>`;
  if (c.q == null) return `<span class="muted" title="${c.peers} of ${D.min_peers} peers scored">Pending</span>`;
  return `<span class="grade g-${GRADE[c.g]}"${c.why.length ? ` title="${esc(c.why.join(" "))}"` : ""}>${GRADE[c.g]}</span>`;
}

function render() {
  const q = fold($("q").value.trim());
  $("views").innerHTML = [["esg", `ESG scorecards (${ALL.filter((c) => c.scoredFlag).length})`], ["labor", `Labor disclosure ratings (${D.register.toLocaleString("en-US")})`]]
    .map(([v, t]) => `<button type="button" class="chip" data-view="${v}" aria-pressed="${v === view}">${t}</button>`).join("");
  $("verticals").hidden = view !== "esg";
  if (q || view === "labor") loadRegister();
  renderRegister(q);
  renderScreened($("q").value.trim());
  const scoredVerts = [...new Set(ALL.filter((c) => c.scoredFlag).map((c) => c.vertical))].sort();
  $("verticals").innerHTML = [""].concat(scoredVerts).map((v) =>
    `<button type="button" class="chip" data-v="${esc(v)}" aria-pressed="${v === vertical}">${v ? esc(v) : "All verticals"}</button>`).join("");

  let rows = ALL.filter((c) => (!vertical || c.vertical === vertical) && (!q || fold(c.n).includes(q)));
  const hiddenQueue = !q ? rows.filter((c) => !c.scoredFlag && !c.listed).length : 0;
  if (!q) rows = rows.filter((c) => c.scoredFlag || c.listed);
  // Nothing is listed until the visitor searches or picks a vertical.
  const idle = !q && !vertical;
  if (idle || (view === "labor" && !q)) rows = [];
  $("tbl").hidden = !rows.length;

  const verts = new Set(rows.filter((c) => c.scoredFlag).map((c) => c.vertical));
  const heads = dimsFor(verts.size === 1 ? [...verts][0] : "");
  $("esgh").innerHTML = `<th scope="col">Company</th><th scope="col">Vertical</th><th scope="col">Grade</th><th scope="col" class="n">Quartile</th><th scope="col" class="n">Score</th>`
    + heads.map((d) => `<th scope="col" class="sc">${esc(d)}</th>`).join("") + `<th scope="col"><span class="sr">Track</span></th>`;

  $("esgb").innerHTML = rows.map((c) => {
    const on = tracked.includes(c.n);
    const track = `<button type="button" class="mini" data-track="${esc(c.n)}"${on ? " disabled" : ""}>${on ? "Tracked" : c.scoredFlag || c.listed ? "Track" : "Request"}</button>`;
    if (!c.scoredFlag) {
      return `<tr><td><b>${esc(c.n)}</b></td><td>${esc(c.vertical)}</td><td colspan="${3 + heads.length}">${gradeCell(c)}</td><td>${track}</td></tr>`;
    }
    return `<tr aria-selected="${c.n === selected}"><td><button type="button" class="name" data-open="${esc(c.n)}">${esc(c.n)}</button></td><td>${esc(c.vertical)}</td>`
      + `<td>${gradeCell(c)}</td><td class="n">${c.q == null ? `<span class="muted">Pending</span>` : ORD[c.q]}</td><td class="n">${c.avg == null ? "" : c.avg.toFixed(1)}</td>`
      + c.sc.map((v, j) => `<td class="sc" data-tip="${esc(c.n)}|${j}">${cell(v)}</td>`).join("") + `<td>${track}</td></tr>`;
  }).join("");

  const name = $("q").value.trim();
  let note = "";
  if (q && !rows.length) {
    note = `No ESG scorecard matches "${esc(name)}". <button type="button" class="mini" data-track="${esc(name)}">Request a score for ${esc(name)}</button>`;
  } else if (hiddenQueue) {
    note = idle
      ? `Search for a company or choose a vertical to see its scores. ${ALL.filter((c) => c.scoredFlag).length} companies are scored, and ${hiddenQueue} more from the ${esc(D.list)} are in the scoring queue.`
      : `${hiddenQueue} more ${esc(vertical)} companies from the ${esc(D.list)} are in the scoring queue. Search for one to request its score.`;
  }
  $("count").innerHTML = view === "labor" && !q ? "" : note;
}

// Conditions, findings and notes shown under the grade.
function gradeNotes(c) {
  const li = [], link = (u, t) => `<a href="${esc(u)}" rel="noopener">${esc(t)}</a>`;
  const host = (u) => new URL(u).hostname.replace(/^www\./, "");
  (c.why || []).forEach((t) => li.push(esc(t)));
  if (c.cond) li.push(`Measured traceability of a main material to a named point: ${c.cond[0] ? "yes" : "no"}. Forced labor, child labor, or wage findings disclosed with the action taken: ${c.cond[1] ? "yes" : "no"}.${c.cond[2] ? " " + esc(c.cond[2]) : ""}`);
  (c.find || []).forEach((f) => li.push(`${esc(f.what)}. ${esc(f.by)}, ${esc(fmtMonth(f.date))}, ${esc(f.status)}.${counts(f) ? "" : " Does not limit the grade."} Source: ${f.src.map((u) => link(u, host(u))).join(", ")}.`));
  (c.say || []).forEach(([t, u]) => li.push(esc(t) + (u ? ` Source: ${link(u, host(u))}.` : "")));
  return li.length ? `<h4>Grade notes</h4><ul class="gn">${li.map((x) => `<li>${x}</li>`).join("")}</ul>` : "";
}

function openDetail(name) {
  const c = ALL.find((x) => x.n === name && x.scoredFlag);
  if (!c) return;
  selected = name;
  const dims = dimsFor(c.vertical);
  const place = c.fr ? "First reading: scored from selected passages, with the grade to follow once the full report is read" : c.q == null
    ? (c.rated ? `Quartile and grade pending: ${c.peers} of ${D.min_peers} ${esc(c.vertical)} companies scored` : "Not enough public information for a grade")
    : `${gradeCell(c)} ${ORD[c.q]} quartile of ${c.peers} ${esc(c.vertical)} companies`;
  const va = VAVG[c.vertical] || [], na = (D.no_traceability || []).includes(c.vertical);
  const miss = c.sc.filter((v, i) => v == null && !(na && i === 7)).length, conf = CONF[c.fr ? 2 : Math.min(miss, 2)];
  const diff = c.sc.map((v, i) => [i, c.fr || v == null || va[i] == null ? 0 : v - va[i]]);
  const line = ([i]) => `<li>${esc(dims[i])}: ${c.sc[i]}, against a vertical average of ${va[i].toFixed(1)}</li>`;
  const up = diff.filter((x) => x[1] >= 0.75).sort((x, y) => y[1] - x[1]), down = diff.filter((x) => x[1] <= -0.75).sort((x, y) => x[1] - y[1]);
  const bars = THEMES.map(([n, ix]) => {
    const s = theme(c.sc, ix), v = theme(va, ix);
    return `<div class="theme"><div class="top"><b>${n}</b><span>${s == null ? "n/a" : s.toFixed(1) + " of 4"}</span></div><div class="tbar">${s == null ? "" : `<i style="width:${25 * s}%"></i>`}${v == null ? "" : `<u style="left:${25 * v}%" title="Vertical average ${v.toFixed(1)}"></u>`}</div></div>`;
  }).join("");
  let tps = "";
  if (c.tp) {
    const f = new Map(c.tp.map((x) => [x[0], x.slice(1)]));
    tps = `<details><summary>Topics found in the report: ${f.size} of ${D.topics.length}</summary><div class="tps">` + Object.entries(THEME_NAME).map(([k, n]) => `<div><h5>${n}</h5>`
      + D.topics.map((x, i) => x[0] !== k ? "" : `<p${f.has(i) ? "" : ` class="no"`}><span>${esc(x[1])}</span><span>${!f.has(i) ? "Not found" : f.get(i).length ? "p. " + f.get(i).join(", ") : "Found"}</span></p>`).join("") + `</div>`).join("")
      + `</div>${c.tu ? `<p class="docs">Searched in <a href="${esc(c.tu)}" rel="noopener">this report</a>.</p>` : ""}</details>`;
  }
  $("detail").innerHTML = `<h3>${esc(c.n)}</h3>
    <p class="facts"><span>${place}</span>${c.avg == null ? "" : `<span><b style="color:var(--ink)">Company score ${c.avg.toFixed(1)} of 4</b></span>${VSCORE[c.vertical] == null ? "" : `<span>${esc(c.vertical)} average ${VSCORE[c.vertical].toFixed(1)}</span>`}`}<span>Confidence: ${conf}</span>${c.rank ? `<span>${esc(D.list)} rank ${c.rank}</span>` : ""}<span>Reviewed ${esc(fmt(c.reviewed))}</span></p>
    <div class="themes">${bars}</div>${va.some((x) => x != null) ? `<p class="docs">The vertical line on each bar is the ${esc(c.vertical)} average.</p>` : ""}
    ${gradeNotes(c)}
    ${up.length || down.length ? `<div class="sg">${up.length ? `<div><h4>Strengths</h4><ul>${up.map(line).join("")}</ul></div>` : ""}${down.length ? `<div><h4>Gaps</h4><ul>${down.map(line).join("")}</ul></div>` : ""}</div>` : ""}`
    + c.sc.map((v, j) => `<div class="drow"><b class="s" style="${v == null ? "" : `background:${SHADE[v]};color:${v >= 3 ? "#FFFFFF" : "#12213F"}`}">${v == null ? "n/a" : v}</b><b>${esc(dims[j])}${va[j] == null ? "" : `<span class="pa">Vertical average ${va[j].toFixed(1)}</span>`}</b><span class="note">${esc(c.notes[j])}</span></div>`).join("")
    + (c.lr ? `<div id="lab"></div>` : "") + tps + `<div id="ukl"></div>
    <p class="docs">Documents: ` + c.src.map((s) => `<a href="${esc(s[1])}" rel="noopener">${esc(s[0])}</a> (${esc(fmt(s[2]))})`).join(" · ") + `</p>
    <div class="actions"><button type="button" class="mini" data-track="${esc(c.n)}">Track ${esc(c.n)}</button><button type="button" class="mini" data-cmp="${esc(c.n)}">Compare</button><button type="button" class="mini" data-link="c=${esc(slug(c.n))}">Copy link</button><button type="button" class="mini" data-print="1">Print</button><button type="button" class="mini" data-fix="${esc(c.n)}">Request a correction</button></div>`;
  $("detail").hidden = false;
  history.replaceState(null, "", "#c=" + slug(c.n));
  if (c.lr) labor(c.n);
  // Statements filed in the UK registry by the company or its subsidiaries.
  loadRegister().then(() => {
    const own = REG ? REG.rows.map((r, i) => [r, i]).filter(([r]) => r[18] === c.n) : [];
    if (own.length && selected === c.n) $("ukl").innerHTML = `<details><summary>Labor disclosure ratings in the group: ${own.length}</summary>${own.slice(0, 40).map(([r, i]) => `<div class="drow" style="grid-template-columns:110px minmax(0,1fr)">${lvl(r[8])}<span><button type="button" class="mini" data-reg="${i}">${esc(nice(r[0]))}</button></span></div>`).join("")}</details>`;
  });
  render(); reveal("detail");
}

function fmtMonth(d) {
  return d.length === 7 ? new Date(d + "-15T12:00:00Z").toLocaleDateString("en-US", { year: "numeric", month: "long", timeZone: "UTC" }) : fmt(d);
}

function fmt(d) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return d;
  return new Date(d + "T12:00:00Z").toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
}

function renderTracked() {
  $("picked").innerHTML = tracked.map((n) => `<button type="button" class="chip" aria-pressed="true" data-drop="${esc(n)}" title="Remove">${esc(n)} ×</button>`).join("");
  $("picked-msg").textContent = tracked.length
    ? `${tracked.length} of ${CONFIG.MAX_TRACKED} chosen. Select a company to remove it.`
    : `Find a company above and choose "Track". A company that is not scored yet is added to the scoring queue.`;
  render();
  account.changed();
}
function track(name) {
  name = name.trim().slice(0, 120);
  if (!name || tracked.includes(name)) return;
  if (tracked.length >= CONFIG.MAX_TRACKED) {
    $("picked-msg").textContent = `The list is full at ${CONFIG.MAX_TRACKED} companies. Remove one to add another, or ask Sourcemap about longer lists in the note below.`;
    $("track").scrollIntoView({ behavior: "smooth" });
    return;
  }
  tracked.push(name);
  renderTracked();
}

// Score evidence on hover or focus.
const tip = $("tip");
document.addEventListener("mousemove", (e) => {
  const td = e.target.closest?.("[data-tip]");
  if (!td) { tip.hidden = true; return; }
  const [n, j] = td.dataset.tip.split("|");
  const c = ALL.find((x) => x.n === n);
  tip.innerHTML = `<p class="what">${esc(dimsFor(c.vertical)[+j])}: ${c.sc[+j] == null ? "not assessed" : c.sc[+j] + " of 4"}</p><p>${esc(c.notes[+j])}</p>`;
  tip.hidden = false;
  const w = tip.offsetWidth, h = tip.offsetHeight;
  tip.style.left = Math.max(8, Math.min(e.clientX + 14, innerWidth - w - 8)) + "px";
  tip.style.top = (e.clientY + 18 + h > innerHeight ? e.clientY - h - 12 : e.clientY + 18) + "px";
});

document.addEventListener("click", (e) => {
  const b = e.target.closest?.("button");
  if (!b) return;
  if (b.dataset.v != null) { vertical = b.dataset.v; render(); }
  else if (b.dataset.view) { view = b.dataset.view; shown = 50; render(); }
  else if (b.dataset.more) { shown += 100; render(); }
  else if (b.dataset.reg) openRegister(+b.dataset.reg);
  else if (b.dataset.print) { document.querySelectorAll("#detail details").forEach((d) => { d.open = true; }); print(); }
  else if (b.dataset.link) {
    const url = location.origin + location.pathname + "#" + b.dataset.link;
    navigator.clipboard?.writeText(url).then(() => { b.textContent = "Link copied"; }, () => { b.textContent = url; });
  }
  else if (b.dataset.cmp) { if (!compared.includes(b.dataset.cmp)) { if (compared.length >= 4) compared.shift(); compared.push(b.dataset.cmp); } renderCompare(); reveal("compare"); }
  else if (b.dataset.uncmp) { compared.splice(compared.indexOf(b.dataset.uncmp), 1); renderCompare(); }
  else if (b.dataset.open) openDetail(b.dataset.open);
  else if (b.dataset.track) track(b.dataset.track);
  else if (b.dataset.drop) { tracked.splice(tracked.indexOf(b.dataset.drop), 1); renderTracked(); }
  else if (b.dataset.fix) {
    const f = $("lead");
    f.message.value = `Correction for ${b.dataset.fix}: `;
    $("track").scrollIntoView({ behavior: "smooth" });
    f.message.focus();
  }
});
$("q").addEventListener("input", () => { shown = 50; render(); });
$("sector").addEventListener("change", (e) => { sector = +e.target.value; shown = 50; render(); });
// Links to one company: #c=name for a scorecard, #r=code for a registry entry.
function fromHash() {
  const [k, v] = [location.hash.slice(1, 2), decodeURIComponent(location.hash.slice(3))];
  if (k === "c") { const c = ALL.find((x) => x.scoredFlag && slug(x.n) === v); if (c && c.n !== selected) openDetail(c.n); }
  else if (k === "r" && v !== selected) loadRegister().then(() => { const i = REG.rows.findIndex((r) => r[3] === v); if (i >= 0) openRegister(i); });
}
addEventListener("hashchange", fromHash);

// Tracking request: one row in the leads sheet, with the company list.
$("lead").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target, msg = $("lead-msg"), data = new FormData(f);
  const email = String(data.get("email") || "").trim();
  if (!data.get("name") || !data.get("company") || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) {
    msg.textContent = "Enter your name, work email, and company.";
    return;
  }
  if (!tracked.length && !String(data.get("message") || "").trim()) {
    msg.textContent = "Choose at least one company to track, or write a note.";
    return;
  }
  const scoredNames = new Set(ALL.filter((c) => c.scoredFlag).map((c) => c.n).concat(REG ? REG.rows.map((r) => r[0]) : []));
  const payload = {
    name: data.get("name"), email, company: data.get("company"), role: data.get("role"),
    rules: "ESG score updates",
    message: [`Track: ${tracked.filter((n) => scoredNames.has(n)).join("; ") || "none"}`,
      `Score requested: ${tracked.filter((n) => !scoredNames.has(n)).join("; ") || "none"}`, data.get("message")].filter(Boolean).join(" | "),
    check: "",
    // The sheet records the marketing choice and the version of the privacy notice the person saw.
    page: `${location.href} | Marketing consent: ${data.get("marketing") === "yes" ? "yes" : "no"} | Privacy notice ${PRIVACY_NOTICE_VERSION}`,
    referrer: document.referrer,
  };
  const btn = f.querySelector("button[type=submit]");
  btn.disabled = true; msg.textContent = "Sending.";
  try {
    // The "website" field is hidden from people. Only automated senders fill it in, and those are dropped.
    if (!data.get("website")) {
      const body = new URLSearchParams();
      for (const [key, entry] of Object.entries(CONFIG.FORM_FIELDS)) body.append(entry, String(payload[key] || "").slice(0, 2000));
      // Google Forms does not answer cross-site checks, so the page cannot read the reply.
      await fetch(CONFIG.LEAD_ENDPOINT, { method: "POST", mode: "no-cors", body });
    }
    f.reset();
    tracked.length = 0; renderTracked();
    msg.textContent = "Thank you. A member of the Sourcemap team will reply by email.";
  } catch (err) {
    msg.innerHTML = `The form could not be sent. Use <a href="${esc(CONFIG.DEMO_URL)}" style="color:inherit">sourcemap.com/demo</a> to reach the team.`;
  }
  btn.disabled = false;
});

// Accounts (optional). Sign-in is by email link through Supabase. A signed-in visitor can save the list
// and choose update emails. The database allows each person to read and write only their own row.
const account = (() => {
  const on = Boolean(CONFIG.SUPABASE_URL && CONFIG.SUPABASE_KEY);
  const box = $("acct");
  const KEY = "esg-session";
  let session = null, subscribed = false, status = "";
  const load = () => { try { session = JSON.parse(localStorage.getItem(KEY)); } catch (e) { session = null; } };
  const save = () => { try { session ? localStorage.setItem(KEY, JSON.stringify(session)) : localStorage.removeItem(KEY); } catch (e) {} };
  const call = async (path, opts = {}, retry = true) => {
    const res = await fetch(CONFIG.SUPABASE_URL + path, { ...opts, headers: { apikey: CONFIG.SUPABASE_KEY, "Content-Type": "application/json",
      ...(session ? { Authorization: `Bearer ${session.access_token}` } : {}), ...(opts.headers || {}) } });
    if (res.status === 401 && session?.refresh_token && retry) {
      const r = await fetch(`${CONFIG.SUPABASE_URL}/auth/v1/token?grant_type=refresh_token`, { method: "POST",
        headers: { apikey: CONFIG.SUPABASE_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: session.refresh_token }) });
      if (!r.ok) { session = null; save(); throw new Error("signed out"); }
      const t = await r.json();
      session = { access_token: t.access_token, refresh_token: t.refresh_token, user: t.user };
      save();
      return call(path, opts, false);
    }
    if (!res.ok) throw new Error(String(res.status));
    return res.status === 204 ? null : res.json().catch(() => null);
  };
  const draw = () => {
    if (!on) return;
    box.hidden = false;
    box.innerHTML = session
      ? `<h3>Signed in as ${esc(session.user?.email || "")}</h3>
         <p>Save the list below to find it here on your next visit.</p>
         <div class="line"><button type="button" class="mini" id="a-save">Save my list</button>
         <label><input type="checkbox" id="a-sub"${subscribed ? " checked" : ""}> Email me when a score on my list changes</label>
         <button type="button" class="mini" id="a-out">Sign out</button></div>
         <p class="small" id="a-msg" role="status">${esc(status)}</p>
         <p class="small">Supabase stores your email address and your list. Your browser keeps a sign-in token until you sign out.</p>`
      : `<h3>Create an account or sign in</h3>
         <p>An account saves your list of up to ${CONFIG.MAX_TRACKED} companies. Sign-in is by a link sent to your email. There is no password.</p>
         <div class="line"><input type="email" id="a-email" placeholder="Work email" aria-label="Work email for sign-in" maxlength="160"><button type="button" class="mini" id="a-in">Email me a sign-in link</button></div>
         <p class="small" id="a-msg" role="status">${esc(status)}</p>`;
  };
  const say = (t) => { status = t; const m = $("a-msg"); if (m) m.textContent = t; };
  box.addEventListener("click", async (e) => {
    const id = e.target.id;
    try {
      if (id === "a-in") {
        const email = $("a-email").value.trim();
        if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return say("Enter a valid email address.");
        await call(`/auth/v1/otp?redirect_to=${encodeURIComponent(location.origin + location.pathname)}`, { method: "POST", body: JSON.stringify({ email, create_user: true }) });
        say("Check your email for the sign-in link.");
      } else if (id === "a-save") {
        subscribed = $("a-sub").checked;
        await call("/rest/v1/watchlists?on_conflict=user_id", { method: "POST", headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
          body: JSON.stringify({ user_id: session.user.id, companies: tracked, subscribed }) });
        say("Saved.");
      } else if (id === "a-out") { session = null; save(); status = ""; draw(); }
    } catch (err) { say("That did not work. Try again, or use the form below."); if (!session) draw(); }
  });
  const start = async () => {
    if (!on) return;
    load();
    // Returning from the email link: the address has the tokens after "#".
    const h = new URLSearchParams(location.hash.slice(1));
    if (h.get("access_token")) {
      session = { access_token: h.get("access_token"), refresh_token: h.get("refresh_token") };
      history.replaceState(null, "", location.pathname + location.search);
    }
    if (session) {
      try {
        session.user = await call("/auth/v1/user");
        save();
        const rows = await call("/rest/v1/watchlists?select=companies,subscribed");
        if (rows?.[0]) {
          subscribed = rows[0].subscribed;
          for (const n of rows[0].companies || []) if (!tracked.includes(n) && tracked.length < CONFIG.MAX_TRACKED) tracked.push(n);
          renderTracked();
        }
      } catch (err) { session = null; save(); }
    }
    draw();
  };
  return { start, changed: () => { if (on && session && status === "Saved.") say("The list changed. Save it to keep the change."); } };
})();

fetch(CONFIG.DATA_URL, { cache: "no-store" })
  .then((r) => r.json())
  .then((data) => {
    prepare(data);
    const n = data.scored.length, v = new Set(data.scored.map((c) => c.vertical)).size;
    $("meta").textContent = `${n} ESG scorecards in ${v} verticals and ${data.register.toLocaleString("en-US")} labor disclosure ratings. Last review: ${fmt(data.updated)}.`;
    $("total").textContent = data.total.toLocaleString("en-US"); $("n-labor").textContent = data.labor.toLocaleString("en-US"); $("n-searched").textContent = data.searched;
    $("min-dims").textContent = data.min_dims; $("min-peers").textContent = data.min_peers; $("list-name").textContent = data.list;
    $("scale").innerHTML = SHADE.map((c, i) => `<span style="background:${c};color:${i >= 3 ? "#FFFFFF" : "#12213F"}">${i}</span>`).join("");
    $("scale-list").innerHTML = data.scale.map((s) => `<li>${esc(s)}</li>`).join("");
    render();
    account.start();
    fromHash();
  })
  .catch(() => { $("meta").textContent = "The scores could not be loaded. Reload the page to try again."; });
"""

ld = ('{"@context": "https://schema.org", "@type": "WebPage", "name": "%s", "url": "%s", "description": "%s", '
      '"publisher": {"@type": "Organization", "name": "Sourcemap", "url": "https://sourcemap.com"}}') % (TITLE.replace('"', '\\"'), URL, DESC.replace('"', '\\"'))

body = (BODY.replace("__LOGO__", logo).replace("__SERVICES__", services)
        .replace("__P1__", privacy[0]).replace("__P2__", privacy[1]).replace("__P3__", privacy[2]))

html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{icons}
<meta name="theme-color" content="#FFFFFF">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{DESC}">
<!-- BEFORE GO-LIVE: replace this tag with "index, follow, max-image-preview:large", remove the X-Robots-Tag
     rule for /esg-scores/* in netlify.toml, and add /esg-scores/ to the sitemap and llms.txt. -->
<meta name="robots" content="noindex, nofollow">
<link rel="canonical" href="{URL}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Sourcemap">
<meta property="og:title" content="Free Company ESG Scorecards, by Sourcemap">
<meta property="og:description" content="{DESC}">
<meta property="og:url" content="{URL}">
<meta property="og:image" content="{URL}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Free Company ESG Scorecards, by Sourcemap. Scored from public documents and compared by vertical.">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Free Company ESG Scorecards, by Sourcemap">
<meta name="twitter:description" content="{DESC}">
<meta name="twitter:image" content="{URL}og.png">
<script type="application/ld+json">{ld}</script>
<style>{style}
.sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
{EXTRA_CSS}</style>
</head>
<body>
{body}
<script>
{JS}</script>
</body>
</html>
"""
out = ROOT / "site/esg-scores/index.html"
out.write_text(html, encoding="utf-8")
print(len(html), "bytes ->", out)
