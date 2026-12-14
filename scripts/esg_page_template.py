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
DESC = ("Sourcemap scores large public companies on eight ESG dimensions from their own public documents of the past 12 months, "
        "and compares each company with its peers in the same vertical.")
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
@media (max-width: 560px) { .detail .drow { grid-template-columns: 44px minmax(0, 1fr); } .detail .drow .note { grid-column: 1 / -1; } }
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
      <p class="lede">Enter any company name in the search field to see its ESG scores as compared to peers in the same vertical. Each company was scored on eight dimensions from its own public documents of the past 12 months.</p>
      <p class="meta" id="meta">Loading the scores.</p>
    </div>

    <section class="block" aria-labelledby="h-find">
      <h2 id="h-find">Find a company</h2>
      <div class="search">
        <input type="search" id="q" placeholder="Company name" aria-label="Company name" autocomplete="off" maxlength="120">
      </div>
      <div class="filters" id="verticals" role="group" aria-label="Vertical"></div>
      <div class="tw">
        <table class="esg" id="tbl">
          <thead><tr id="esgh"></tr></thead>
          <tbody id="esgb"></tbody>
        </table>
      </div>
      <p class="count" id="count" role="status"></p>
      <div class="detail" id="detail" hidden tabindex="-1"></div>
      <noscript><p>The scores and their sources are in <a href="companies.json">companies.json</a>.</p></noscript>
    </section>

    <section class="block method" aria-labelledby="h-method">
      <h2 id="h-method">Scoring method</h2>
      <div class="scale" id="scale" aria-hidden="true"></div>
      <ul id="scale-list"></ul>
      <h3>Sources</h3>
      <ul>
        <li>Scores use only documents the company published in the 12 months before the review date: sustainability and annual reports, data books, and policy pages.</li>
        <li>Every score has a note with the figure behind it and a link to the document.</li>
        <li>"Not assessed" means the pages on that dimension were not read. It does not count toward the average. A score of 0 means the documents were read and show nothing on that dimension.</li>
        <li>A company with fewer than <span id="min-dims">6</span> scored dimensions is shown as "Not enough public information" and has no grade. Where supply chain traceability does not apply, one fewer is needed.</li>
      </ul>
      <h3>Verticals, quartiles, and grades</h3>
      <ul>
        <li>Companies and industries come from the <span id="list-name">Forbes Global 2000</span>. The eight dimensions are the same for every company, with one exception: supply chain traceability is scored only in verticals with physical supply chains. It is shown as "n/a" for finance and services verticals and does not count toward their averages.</li>
        <li>The quartile is the company's position among the scored companies in its vertical, by average score. Companies with the same average share the higher quartile.</li>
        <li>The grade follows the quartile: A for the first quartile, B for the second, C for the third, and F for the fourth.</li>
        <li>Quartiles and grades appear once <span id="min-peers">4</span> companies in a vertical are scored.</li>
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
    <p>Sourcemap Inc., 250 Broadway, 24th Floor, New York, NY 10007, USA. <a href="https://sourcemap.com">sourcemap.com</a> · <a href="https://www.sourcemap.com/privacy-policy" rel="noopener">Privacy policy</a></p>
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
const tracked = [];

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
    const peers = scored.filter((c) => c.vertical === v && c.rated);
    for (const c of peers) {
      c.peers = peers.length;
      if (peers.length < data.min_peers) continue;
      // Companies with the same average share the higher quartile.
      const pct = 100 * (peers.filter((p) => p.avg <= c.avg).length - 1) / peers.length;
      c.q = pct >= 75 ? 0 : pct >= 50 ? 1 : pct >= 25 ? 2 : 3;
    }
  }
  // Lowest average first, as in the dashboard scorecard. Unrated companies follow, then the queue by list rank.
  scored.sort((a, b) => (a.avg ?? 9) - (b.avg ?? 9) || a.n.localeCompare(b.n));
  ALL = scored.concat(data.queued.map((c) => ({ ...c, scoredFlag: false })).sort((a, b) => a.rank - b.rank));
}

const dimsFor = () => D.dims;

function gradeCell(c) {
  if (!c.scoredFlag) return `<span class="muted">Not scored yet</span>`;
  if (!c.rated) return `<span class="muted">Not enough public information</span>`;
  if (c.q == null) return `<span class="muted" title="${c.peers} of ${D.min_peers} peers scored">Pending</span>`;
  return `<span class="grade g-${GRADE[c.q]}">${GRADE[c.q]}</span>`;
}

function render() {
  const q = fold($("q").value.trim());
  const scoredVerts = [...new Set(ALL.filter((c) => c.scoredFlag).map((c) => c.vertical))].sort();
  $("verticals").innerHTML = [""].concat(scoredVerts).map((v) =>
    `<button type="button" class="chip" data-v="${esc(v)}" aria-pressed="${v === vertical}">${v ? esc(v) : "All verticals"}</button>`).join("");

  let rows = ALL.filter((c) => (!vertical || c.vertical === vertical) && (!q || fold(c.n).includes(q)));
  const hiddenQueue = !q ? rows.filter((c) => !c.scoredFlag).length : 0;
  if (!q) rows = rows.filter((c) => c.scoredFlag);
  // Nothing is listed until the visitor searches or picks a vertical.
  const idle = !q && !vertical;
  if (idle) rows = [];
  $("tbl").hidden = idle;

  const verts = new Set(rows.filter((c) => c.scoredFlag).map((c) => c.vertical));
  const heads = dimsFor(verts.size === 1 ? [...verts][0] : "");
  $("esgh").innerHTML = `<th scope="col">Company</th><th scope="col">Vertical</th><th scope="col">Grade</th><th scope="col" class="n">Quartile</th><th scope="col" class="n">Average</th>`
    + heads.map((d) => `<th scope="col" class="sc">${esc(d)}</th>`).join("") + `<th scope="col"><span class="sr">Track</span></th>`;

  $("esgb").innerHTML = rows.map((c) => {
    const on = tracked.includes(c.n);
    const track = `<button type="button" class="mini" data-track="${esc(c.n)}"${on ? " disabled" : ""}>${on ? "Tracked" : c.scoredFlag ? "Track" : "Request"}</button>`;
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
    note = `No company in the list matches "${esc(name)}". <button type="button" class="mini" data-track="${esc(name)}">Request a score for ${esc(name)}</button>`;
  } else if (hiddenQueue) {
    note = idle
      ? `Search for a company or choose a vertical to see its scores. ${ALL.length - hiddenQueue} companies are scored, and ${hiddenQueue} more from the ${esc(D.list)} are in the scoring queue.`
      : `${hiddenQueue} more ${esc(vertical)} companies from the ${esc(D.list)} are in the scoring queue. Search for one to request its score.`;
  }
  $("count").innerHTML = note;
}

function openDetail(name) {
  const c = ALL.find((x) => x.n === name && x.scoredFlag);
  if (!c) return;
  selected = name;
  const dims = dimsFor(c.vertical);
  const place = c.q == null
    ? (c.rated ? `Quartile and grade pending: ${c.peers} of ${D.min_peers} ${esc(c.vertical)} companies scored` : "Not enough public information for a grade")
    : `${gradeCell(c)} ${ORD[c.q]} quartile of ${c.peers} ${esc(c.vertical)} companies`;
  $("detail").innerHTML = `<h3>${esc(c.n)}</h3>
    <p class="facts"><span>${place}</span>${c.avg == null ? "" : `<span>Average ${c.avg.toFixed(1)} of 4</span>`}${c.rank ? `<span>${esc(D.list)} rank ${c.rank}</span>` : ""}<span>Reviewed ${esc(fmt(c.reviewed))}</span></p>`
    + c.sc.map((v, j) => `<div class="drow"><b class="s" style="${v == null ? "" : `background:${SHADE[v]};color:${v >= 3 ? "#FFFFFF" : "#12213F"}`}">${v == null ? "n/a" : v}</b><b>${esc(dims[j])}</b><span class="note">${esc(c.notes[j])}</span></div>`).join("")
    + `<p class="docs">Documents: ` + c.src.map((s) => `<a href="${esc(s[1])}" rel="noopener">${esc(s[0])}</a> (${esc(fmt(s[2]))})`).join(" · ") + `</p>
    <div class="actions"><button type="button" class="mini" data-track="${esc(c.n)}">Track ${esc(c.n)}</button><button type="button" class="mini" data-fix="${esc(c.n)}">Request a correction</button></div>`;
  $("detail").hidden = false;
  render();
  $("detail").focus({ preventScroll: true });
  $("detail").scrollIntoView({ block: "nearest", behavior: "smooth" });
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
$("q").addEventListener("input", render);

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
  const scoredNames = new Set(ALL.filter((c) => c.scoredFlag).map((c) => c.n));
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
    $("meta").textContent = `${n} companies scored in ${v} ${v === 1 ? "vertical" : "verticals"}. Last review: ${fmt(data.updated)}.`;
    $("min-dims").textContent = data.min_dims; $("min-peers").textContent = data.min_peers; $("list-name").textContent = data.list;
    $("scale").innerHTML = SHADE.map((c, i) => `<span style="background:${c};color:${i >= 3 ? "#FFFFFF" : "#12213F"}">${i}</span>`).join("");
    $("scale-list").innerHTML = data.scale.map((s) => `<li>${esc(s)}</li>`).join("");
    render();
    account.start();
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
<meta property="og:image:alt" content="Free Company ESG Scorecards, by Sourcemap. Eight dimensions, scored from public documents and compared by vertical.">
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
