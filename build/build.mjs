// Builds the Sourcemap website into _site/.
//
// Run: node build/build.mjs
// Netlify runs it on every push (see netlify.toml). It uses only Node's
// standard library, so there are no packages to install or update.
//
// Inputs
//   content/site.json          site name, menus, post tags, launch switch
//   content/testimonials.json  customer quotes, shown with <!-- testimonials:... -->
//   content/pages/**.html      pages wrapped in the shared template; the folder path is the URL
//   content/posts/*.html       one file per post; the file name is the URL slug
//   templates/base.html        shared header, footer and <head>
//   static/                    copied to the site root unchanged (CSS, fonts, logo, _redirects)
//   site/                      standalone pages copied unchanged (us-trade-rules)
//
// Each page and post starts with a front matter block:
//   ---
//   title: Page title
//   description: One sentence for search results and link previews
//   date: 2026-11-24          (posts)
//   tags: news, press         (posts)
//   order: 10                 (optional, sorts pages within a section and its menu)
//   menu: Short label         (optional, label used in the menu)
//   ---
//
// Markers a page body can use:
//   <!-- list:products -->              cards for every page in content/pages/products/
//   <!-- posts:3 -->                    the 3 latest posts
//   <!-- posts:news:5 -->               the 5 latest posts tagged news
//   <!-- testimonials:all -->           every quote in content/testimonials.json
//   <!-- testimonials:ferrero,mars -->  the quotes with those ids
//
// Accessibility: after rendering, every page is checked for the problems a build
// can detect (missing alt text, untitled frames, heading order, empty links and
// buttons, duplicate ids, unlabeled form fields). Any failure stops the build,
// so Netlify keeps the previous version live.

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import crypto from "node:crypto";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const OUT = path.join(ROOT, "_site");
const site = JSON.parse(fs.readFileSync(path.join(ROOT, "content/site.json"), "utf8"));
const quotes = JSON.parse(fs.readFileSync(path.join(ROOT, "content/testimonials.json"), "utf8"));

// Netlify sets URL to the site's main address. Locally the build uses a placeholder.
const BASE = (process.env.URL || site.url || "http://localhost:8080").replace(/\/$/, "");
const TEMPLATE = fs.readFileSync(path.join(ROOT, "templates/base.html"), "utf8");
const TODAY = new Date().toISOString().slice(0, 10);

// Languages: English at the root, others under /<code>/. A translated page names its English page
// in front matter (translation_of: /about/). The language menu links to the translation when there
// is one, and to that language's home page when there is not.
const LANGS = site.languages || [{ code: "en", label: "English", flag: "", home: "/" }];
const strings = (lang) => ({ ...site.strings.en, ...(site.strings[lang] || {}) });
const langOf = (url) => {
  const seg = url.split("/")[1];
  return LANGS.some((l) => l.code === seg && l.code !== "en") ? seg : "en";
};

// A short fingerprint of each shared file goes in its link (site.css?v=1a2b3c4d),
// so browsers fetch a new copy as soon as the file changes.
const version = (rel) => crypto.createHash("sha1").update(fs.readFileSync(path.join(ROOT, "static", rel))).digest("hex").slice(0, 8);
const CSS_V = version("assets/site.css");
const JS_V = version("assets/nav.js");
const LEAD_V = version("assets/lead.js");
const TRACKER_CSS_V = version("assets/tracker-theme.css");

// ---------- helpers ----------

const esc = (s) => String(s ?? "")
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function walk(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    return e.isDirectory() ? walk(p) : [p];
  });
}

function copyDir(src, dest) {
  for (const file of walk(src)) {
    const target = path.join(dest, path.relative(src, file));
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.copyFileSync(file, target);
  }
}

function parse(file) {
  const raw = fs.readFileSync(file, "utf8");
  const m = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/);
  if (!m) throw new Error(`${file}: missing front matter`);
  const meta = {};
  for (const line of m[1].split(/\r?\n/)) {
    const kv = line.match(/^([A-Za-z_]+):\s*(.*)$/);
    if (kv) meta[kv[1]] = kv[2].trim();
  }
  if (!meta.title) throw new Error(`${file}: front matter needs a title`);
  meta.tags = meta.tags ? meta.tags.split(",").map((t) => t.trim().toLowerCase()).filter(Boolean) : [];
  meta.order = meta.order ? Number(meta.order) : 1000;
  return { meta, body: m[2] };
}

function longDate(iso) {
  const d = new Date(iso + "T12:00:00Z");
  return d.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
}

const outputs = new Map(); // url -> html, checked for accessibility before writing

function write(urlPath, content) {
  const file = path.join(OUT, urlPath, /\.(xml|txt)$/.test(urlPath) ? "" : "index.html");
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, content);
}

// ---------- read content ----------

const pagesDir = path.join(ROOT, "content/pages");
const pages = walk(pagesDir).filter((f) => f.endsWith(".html")).map((f) => {
  const rel = path.relative(pagesDir, f).replace(/\\/g, "/");
  // products/index.html -> /products/ ; products/eudr.html -> /products/eudr/
  const url = "/" + rel.replace(/index\.html$/, "").replace(/\.html$/, "/");
  return { ...parse(f), url, section: url.split("/")[1] || "" };
});
const pageUrls = new Set(pages.map((p) => p.url));

// url -> { en: "/about/", fr: "/fr/a-propos/" }
const translations = new Map();
for (const p of pages) {
  const lang = langOf(p.url);
  const key = lang === "en" ? p.url : p.meta.translation_of;
  if (lang !== "en" && !key) continue;
  if (lang !== "en" && !pageUrls.has(key)) throw new Error(`${p.url}: translation_of ${key} is not a page`);
  const group = translations.get(key) || {};
  group[lang] = p.url;
  translations.set(key, group);
}
const groupOf = (url) => [...translations.values()].find((g) => Object.values(g).includes(url)) || {};

function langMenu(url, lang) {
  // The flag shows only on pages that exist in more than one language.
  const group = groupOf(url);
  if (Object.keys(group).length < 2) return "";
  const cur = LANGS.find((l) => l.code === lang);
  const L = strings(lang);
  const items = LANGS.map((l) => {
    const href = group[l.code] || l.home;
    return `<li><a href="${href}" hreflang="${l.code}" lang="${l.code}"${l.code === lang ? ' aria-current="true"' : ""}><span aria-hidden="true">${l.flag}</span> ${esc(l.label)}</a></li>`;
  }).join("");
  return `<div class="has-menu lang"><button type="button" class="sub icon-btn lang-btn" aria-expanded="false" aria-controls="lang-menu"><span aria-hidden="true">${cur.flag}</span><span class="sr-only">${L.language}: ${esc(cur.label)}</span></button><ul id="lang-menu" class="submenu" hidden>${items}</ul></div>`;
}

function alternates(url) {
  const group = groupOf(url);
  const codes = Object.keys(group);
  if (codes.length < 2) return "";
  return codes.map((c) => `<link rel="alternate" hreflang="${c}" href="${BASE + group[c]}">`).join("\n")
    + (group.en ? `\n<link rel="alternate" hreflang="x-default" href="${BASE + group.en}">` : "");
}

const sectionPages = (section) => pages
  .filter((p) => p.section === section && p.url !== `/${section}/`)
  .sort((a, b) => a.meta.order - b.meta.order || a.meta.title.localeCompare(b.meta.title));

const posts = walk(path.join(ROOT, "content/posts")).filter((f) => f.endsWith(".html")).map((f) => {
  const p = parse(f);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(p.meta.date || "")) throw new Error(`${f}: date must be YYYY-MM-DD`);
  for (const t of p.meta.tags) {
    if (!site.tags[t]) throw new Error(`${f}: unknown tag "${t}". Allowed: ${Object.keys(site.tags).join(", ")}`);
  }
  return { ...p, url: `/posts/${path.basename(f, ".html")}/` };
}).filter((p) => p.meta.draft !== "true" && p.meta.date <= TODAY)
  .sort((a, b) => b.meta.date.localeCompare(a.meta.date));

for (const q of quotes) {
  if (!q.id || !q.quote || !q.who) throw new Error(`content/testimonials.json: every quote needs id, quote and who (${JSON.stringify(q).slice(0, 80)})`);
}


// ---------- lead forms ----------
// One form for "Book a demo", "Request a consultation" and "Get in touch". It opens in place
// (static/assets/lead.js), asks for a work email first, turns away free and throwaway email
// providers, then shows the rest. Requests go to the Google Form behind the leads sheet,
// which posts each one to Slack #demo-requests. Field names are the Google Form entry ids,
// so the form still submits if the script does not run.
const LEAD_ENDPOINT = "https://docs.google.com/forms/d/e/1FAIpQLSdaaMzG6w41Gdw0E1lulXqEZCd7qa4PC3qNEICF9CCx7b4FXQ/formResponse";
const ENTRY = { name: "entry.1908064722", email: "entry.514159524", company: "entry.1492191937", role: "entry.435172543",
  request: "entry.599431733", message: "entry.772619566", check: "entry.789080800", page: "entry.2097769473", referrer: "entry.992871004" };
const LEAD_PRIVACY_VERSION = "2026-12-04";
const LEAD_TEXT = {
  en: {
    demo: "Book a demo", consultation: "Request a consultation", contact: "Get in touch",
    lede: { demo: "See how Sourcemap maps your supply chain to the source.", consultation: "Talk to a Sourcemap specialist about your supply chain and the rules that apply to it.", contact: "Ask the Sourcemap team a question." },
    email: "Work email", next: "Continue", interests: "Interests (select all that apply)", name: "Name", company: "Company", role: "Role (optional)", type: "Request",
    first: "First name", last: "Last name", title: "Job title", country: "Country", pick: "Select a country",
    nl: { title: "Get the Sourcemap newsletter", lede: "Supply chain rules, enforcement news, and Sourcemap updates, once a month.", email: "Work email", send: "Subscribe",
      note: "You can unsubscribe at any time. Read our <a href=\"https://www.sourcemap.com/privacy-policy\" rel=\"noopener\">privacy policy</a>.", close: "Close newsletter signup" },
    message: "What would you like to cover? (optional)", marketing: "Email me about Sourcemap products, services, and events. I can unsubscribe at any time.",
    send: "Send request", close: "Close",
    privacy: "Privacy notice",
    notice: [
      "Sourcemap, Inc. is the controller of the details you send. We use them to reply to your request, as a step toward a possible contract with you. We send marketing emails only if you tick the box above, on the basis of your consent, and you can withdraw it at any time.",
      "Google (Forms and Sheets) receives and stores the form, and Slack notifies our team. If you ask for marketing emails, Twilio SendGrid sends them. Netlify hosts this site and logs visitor IP addresses for security. These providers may process data in the United States. Sourcemap participates in the EU-U.S. Data Privacy Framework.",
      "We keep your details while we consider you a prospective customer, and for 10 days after you opt out of marketing emails. To access, correct, or delete your details, email <a href=\"mailto:info@sourcemap.com\">info@sourcemap.com</a>. Read the full <a href=\"https://www.sourcemap.com/privacy-policy\" rel=\"noopener\">privacy policy</a>.",
      "This site sets no cookies and stores nothing in your browser except your theme choice.",
    ],
  },
  fr: {
    demo: "Réserver une démo", consultation: "Demander un rendez-vous", contact: "Nous contacter",
    lede: { demo: "Découvrez comment Sourcemap cartographie votre chaîne d’approvisionnement jusqu’à la source.", consultation: "Échangez avec un spécialiste Sourcemap sur votre chaîne d’approvisionnement et les règles qui s’y appliquent.", contact: "Posez votre question à l’équipe Sourcemap." },
    email: "E-mail professionnel", next: "Continuer", interests: "Centres d’intérêt (plusieurs choix possibles)", name: "Nom", company: "Entreprise", role: "Fonction (facultatif)", type: "Demande",
    first: "Prénom", last: "Nom", title: "Fonction", country: "Pays", pick: "Choisissez un pays",
    nl: { title: "Recevoir la newsletter Sourcemap", lede: "Réglementations de la chaîne d’approvisionnement, contrôles et actualités Sourcemap, une fois par mois.", email: "E-mail professionnel", send: "S’abonner",
      note: "Vous pouvez vous désabonner à tout moment. Lire notre <a href=\"https://www.sourcemap.com/privacy-policy\" rel=\"noopener\" hreflang=\"en\">politique de confidentialité</a> (en anglais).", close: "Fermer l’inscription à la newsletter" },
    message: "Que souhaitez-vous aborder ? (facultatif)", marketing: "Recevoir des e-mails sur les produits, services et événements Sourcemap. Je peux me désinscrire à tout moment.",
    send: "Envoyer la demande", close: "Fermer",
    privacy: "Avis de confidentialité",
    notice: [
      "Sourcemap, Inc. est responsable du traitement des données que vous envoyez. Nous les utilisons pour répondre à votre demande, en vue d’un éventuel contrat avec vous. Nous n’envoyons d’e-mails marketing que si vous cochez la case ci-dessus, sur la base de votre consentement, que vous pouvez retirer à tout moment.",
      "Google (Forms et Sheets) reçoit et conserve le formulaire, et Slack prévient notre équipe. Si vous demandez à recevoir nos e-mails marketing, Twilio SendGrid les envoie. Netlify héberge ce site et enregistre les adresses IP des visiteurs pour des raisons de sécurité. Ces prestataires peuvent traiter les données aux États-Unis. Sourcemap adhère au Data Privacy Framework UE–États-Unis.",
      "Nous conservons vos données tant que nous vous considérons comme un client potentiel, et 10 jours après votre désinscription des e-mails marketing. Pour accéder à vos données, les corriger ou les supprimer, écrivez à <a href=\"mailto:info@sourcemap.com\">info@sourcemap.com</a>. Lire la <a href=\"https://www.sourcemap.com/privacy-policy\" rel=\"noopener\" hreflang=\"en\">politique de confidentialité</a> complète (en anglais).",
      "Ce site ne dépose aucun cookie et ne conserve rien dans votre navigateur, sauf votre choix de thème.",
    ],
  },
};

// Interests, as on the old sourcemap.com request-a-demo form. Values stay in English for the leads sheet.
const LEAD_INTERESTS = [
  ["Operations", "Opérations", [
    ["n-Tier Supply Chain Mapping", "Cartographie de la chaîne d’approvisionnement de rang n"],
    ["Supplier Watchlist Monitoring", "Surveillance des fournisseurs sur listes restrictives"],
    ["Chain of Custody Traceability", "Traçabilité de la chaîne de contrôle"],
    ["Supply Chain Optimization", "Optimisation de la chaîne d’approvisionnement"],
    ["Supply Chain Risk and Resilience Planning", "Risques et résilience de la chaîne d’approvisionnement"]]],
  ["Tariffs", "Droits de douane", [["US Section 232 + Section 301", "Sections 232 et 301 (États-Unis)"]]],
  ["US compliance", "Conformité États-Unis", [
    ["US Forced Labor Ban", "Interdiction du travail forcé (États-Unis)"], ["CTPAT", "CTPAT"],
    ["Conflict Minerals Reporting", "Déclaration des minerais de conflit"], ["Lacey Act", "Lacey Act"]]],
  ["EU compliance", "Conformité UE", [
    ["EU Deforestation Regulation", "Règlement européen sur la déforestation (RDUE)"], ["EU Forced Labor Regulation", "Règlement européen sur le travail forcé"],
    ["EU Battery Regulation", "Règlement européen sur les batteries"], ["Digital Product Passport", "Passeport numérique des produits"],
    ["CSDDD", "CSDDD"], ["CBAM", "MACF (CBAM)"], ["PPWR Packaging and Packaging Waste Regulation", "PPWR (emballages et déchets d’emballages)"]]],
  ["UK compliance", "Conformité Royaume-Uni", [
    ["Modern Slavery Act", "Modern Slavery Act"], ["NHS Procurement, Slavery and Human Trafficking", "Achats NHS, esclavage et traite des êtres humains"]]],
  ["Sustainability", "Développement durable", [
    ["Certified Raw Materials Traceability", "Traçabilité des matières premières certifiées"], ["Responsible Sourcing Platform", "Plateforme d’approvisionnement responsable"],
    ["Scope 3 Carbon Footprint", "Empreinte carbone scope 3"], ["Sustainable Sourcing Program Management", "Gestion de programmes d’approvisionnement durable"]]],
  ["IT", "Informatique", [["ERP Integration", "Intégration ERP"], ["Supply Chain Data Lake", "Lac de données de la chaîne d’approvisionnement"], ["Supply Chain Mapping API", "API de cartographie de la chaîne d’approvisionnement"]]],
];
function leadInterests(id, lang) {
  const fr = lang === "fr";
  let n = 0;
  return LEAD_INTERESTS.map(([group, groupFr, items]) => `<fieldset class="lead-int-group"><legend>${esc(fr ? groupFr : group)}</legend>${items.map(([en, frl]) => {
    const iid = `${id}-i${++n}`;
    return `<span><input type="checkbox" id="${iid}" name="interest" value="${esc(group)}: ${esc(en)}"><label for="${iid}">${esc(fr ? frl : en)}</label></span>`;
  }).join("")}</fieldset>`).join("");
}
const LEAD_KINDS = ["demo", "consultation", "contact"];
let leadCount = 0;

// Countries for the lead form, named in the page language. Values stay in English for the leads sheet.
const COUNTRY_CODES = `AF AL DZ AD AO AG AR AM AU AT AZ BS BH BD BB BY BE BZ BJ BT BO BA BW BR BN BG BF BI KH CM CA CV CF TD CL CN CO KM CG CD CR CI HR CU CY CZ DK DJ DM DO EC EG SV GQ ER EE SZ ET FJ FI FR GA GM GE DE GH GR GD GT GN GW GY HT HN HK HU IS IN ID IR IQ IE IL IT JM JP JO KZ KE KI KW KG LA LV LB LS LR LY LI LT LU MO MG MW MY MV ML MT MH MR MU MX FM MD MC MN ME MA MZ MM NA NR NP NL NZ NI NE NG KP MK NO OM PK PW PS PA PG PY PE PH PL PT PR QA RO RU RW KN LC VC WS SM ST SA SN RS SC SL SG SK SI SB SO ZA KR SS ES LK SD SR SE CH SY TW TJ TZ TH TL TG TO TT TN TR TM TV UG UA AE GB US UY UZ VU VA VE VN YE ZM ZW`.split(/\s+/);
function countryOptions(lang) {
  const en = new Intl.DisplayNames(["en"], { type: "region" });
  const local = new Intl.DisplayNames([lang], { type: "region" });
  return COUNTRY_CODES.map((c) => [en.of(c), local.of(c)])
    .sort((a, b) => a[1].localeCompare(b[1], lang))
    .map(([e, l]) => `<option value="${esc(e)}">${esc(l)}</option>`).join("");
}

// The form itself. `kind` picks the heading and the request type selected at first.
// Every field shows at once. The script checks for a work email when the form is sent.
function leadForm(kind, lang = "en", { heading = true, h = 2 } = {}) {
  const T = LEAD_TEXT[lang] || LEAD_TEXT.en;
  const id = `lead-${++leadCount}`;
  const radios = LEAD_KINDS.map((k) => `<span><input type="radio" id="${id}-${k}" name="${ENTRY.request}" value="${esc(LEAD_TEXT.en[k])}"${k === kind ? " checked" : ""}><label for="${id}-${k}">${esc(T[k])}</label></span>`).join("");
  return `<form class="lead-form" id="${id}" action="${LEAD_ENDPOINT}" method="post" data-kind="${kind}" data-lang="${lang}" data-privacy="${LEAD_PRIVACY_VERSION}" novalidate${heading ? ` aria-labelledby="${id}-t"` : ""}>
  ${heading ? `<h${h} class="lead-title" id="${id}-t">${esc(T[kind])}</h${h}>
  <p class="lead-lede">${esc(T.lede[kind])}</p>` : ""}
  <div class="lead-grid">
    <div><label for="${id}-first">${esc(T.first)}</label><input id="${id}-first" type="text" name="${ENTRY.name}" autocomplete="given-name" required maxlength="80"></div>
    <div><label for="${id}-last">${esc(T.last)}</label><input id="${id}-last" type="text" name="last" autocomplete="family-name" required maxlength="80"></div>
    <div><label for="${id}-email">${esc(T.email)}</label><input id="${id}-email" type="email" name="${ENTRY.email}" autocomplete="email" required maxlength="160" aria-describedby="${id}-emsg"></div>
    <div><label for="${id}-co">${esc(T.company)}</label><input id="${id}-co" type="text" name="${ENTRY.company}" autocomplete="organization" required maxlength="160"></div>
    <p class="full lead-msg" id="${id}-emsg" role="status"></p>
    <div><label for="${id}-role">${esc(T.title)}</label><input id="${id}-role" type="text" name="${ENTRY.role}" autocomplete="organization-title" required maxlength="120"></div>
    <div><label for="${id}-country">${esc(T.country)}</label><select id="${id}-country" name="country" autocomplete="country-name" required><option value="">${esc(T.pick)}</option>${countryOptions(lang)}</select></div>
    <fieldset class="full lead-type"><legend>${esc(T.type)}</legend>${radios}</fieldset>
    <fieldset class="full lead-interests"><legend>${esc(T.interests)}</legend><div class="lead-int-cols">${leadInterests(id, lang)}</div></fieldset>
    <div class="full"><label for="${id}-msg">${esc(T.message)}</label><textarea id="${id}-msg" name="${ENTRY.message}" rows="3" maxlength="2000"></textarea></div>
  </div>
  <div class="lead-hp" aria-hidden="true"><label for="${id}-web">Website</label><input id="${id}-web" type="text" name="website" tabindex="-1" autocomplete="off"></div>
  <div class="lead-consent"><input type="checkbox" id="${id}-mkt" name="marketing" value="yes"><label for="${id}-mkt">${esc(T.marketing)}</label></div>
  <input type="hidden" name="${ENTRY.page}" value="">
  <input type="hidden" name="${ENTRY.check}" value="">
  <input type="hidden" name="${ENTRY.referrer}" value="">
  <details class="lead-privacy"><summary>${esc(T.privacy)}</summary>${T.notice.map((n) => `<p>${n}</p>`).join("")}</details>
  <div class="lead-actions"><button class="btn" type="submit">${esc(T.send)}</button></div>
  <p class="lead-msg lead-status" role="status"></p>
</form>`;
}

// Newsletter signup: one email field. It posts to the same Google Form, marked as a newsletter lead.
function newsletterForm(lang = "en", { h = 2, place = "inline" } = {}) {
  const T = (LEAD_TEXT[lang] || LEAD_TEXT.en).nl;
  const id = `nl-${++leadCount}`;
  return `<form class="nl-form nl-${place}" id="${id}" action="${LEAD_ENDPOINT}" method="post" data-lang="${lang}" data-privacy="${LEAD_PRIVACY_VERSION}" novalidate aria-labelledby="${id}-t">
  <h${h} class="nl-title" id="${id}-t">${esc(T.title)}</h${h}>
  <p class="nl-lede">${esc(T.lede)}</p>
  <div class="nl-row"><label class="nl-label" for="${id}-email">${esc(T.email)}</label><input id="${id}-email" type="email" name="${ENTRY.email}" autocomplete="email" required maxlength="160" placeholder="name@company.com"><button class="btn" type="submit">${esc(T.send)}</button></div>
  <div class="lead-hp" aria-hidden="true"><label for="${id}-web">Website</label><input id="${id}-web" type="text" name="website" tabindex="-1" autocomplete="off"></div>
  <input type="hidden" name="${ENTRY.page}" value="">
  <input type="hidden" name="${ENTRY.referrer}" value="">
  <p class="nl-note">${T.note}</p>
  <p class="lead-msg nl-status" role="status"></p>
</form>`;
}

// A button that reveals the form below it. Without the script, the form shows open.
function leadReveal(kind, lang = "en", h = 2) {
  const T = LEAD_TEXT[lang] || LEAD_TEXT.en;
  leadCount++;
  const pid = `reveal-${leadCount}`;
  return `<div class="lead-reveal">
  <button type="button" class="btn lead-open" aria-expanded="true" aria-controls="${pid}" hidden>${esc(T[kind])}</button>
  <div class="lead-panel" id="${pid}">${leadForm(kind, lang, { h })}</div>
</div>`;
}

// ---------- rendering ----------

const tagLinks = (p) => p.meta.tags.map((t) => `<a class="tag" href="/${t}/">${esc(site.tags[t])}</a>`).join("");

const SINGULAR = { events: "Event", awards: "Award", testimonials: "Customer story", webinars: "Webinar", downloads: "Download" };

// Feed cards: a type label and date, the title, then the source (outlet, customer, or awarding body).
function postCard(p, h, lead = false) {
  const tag = p.meta.tags.find((t) => CATEGORIES.includes(t)) || p.meta.tags[0];
  const img = p.meta.image ? `<img class="thumb" src="${esc(p.meta.image)}" alt="" width="480" height="320" loading="lazy" decoding="async">` : `<span class="thumb" aria-hidden="true"></span>`;
  return `<article class="card post-card${lead ? " lead" : ""}" data-tags="${p.meta.tags.join(" ")}">
  ${img}
  <p class="post-top"><span class="tag">${esc(SINGULAR[tag] || site.tags[tag] || tag)}</span></p>
  <h${h}><a href="${p.url}">${esc(p.meta.title)}</a></h${h}>
  ${lead && p.meta.description ? `<p class="summary">${esc(p.meta.description)}</p>` : ""}
</article>`;
}

// A customer quote shown among the posts (not used by the feed since December 2026).
function quotePost(q) {
  const source = q.source_url ? `<a href="${esc(q.source_url)}" rel="noopener">${esc(q.source || "Source")}</a>` : esc(q.source || "");
  return `<figure class="card post-card quote-post" data-tags="testimonials">
  <p class="post-top"><span class="tag">Testimonial</span></p>
  <blockquote><p>${esc(q.quote)}</p></blockquote>
  <figcaption>${esc(q.who)}${source ? `<span class="src">${source}</span>` : ""}</figcaption>
</figure>`;
}

// Articles and news, newest first. Customer stories and quotes are kept out of the feed:
// they have their own section (<!-- testimonials:... --> and /testimonials/).
// The newest article leads the feed in a larger row.
// Filter buttons appear once the script runs; without it, the first `limit` items show.
const FILTER_ORDER = ["articles", "news", "press", "awards", "events", "webinars", "downloads"];
// Articles carry "articles" plus one category. On /articles/ the filters are the categories.
const CATEGORIES = ["regulatory", "industry", "insights"];
function feed(limit, h, lang = "en", scope = "") {
  const scoped = scope ? posts.filter((p) => p.meta.tags.includes(scope)) : posts.filter((p) => !p.meta.tags.includes("testimonials"));
  const lead = scope ? null : scoped.find((p) => p.meta.tags.includes("articles"));
  const ordered = lead ? [lead, ...scoped.filter((p) => p !== lead)] : scoped;
  const items = ordered.map((p) => ({ html: postCard(p, h, p === lead), tags: p.meta.tags }));
  const present = (scope === "articles" ? CATEGORIES : FILTER_ORDER).filter((t) => items.some((it) => it.tags.includes(t)));
  const L = strings(lang);
  const chips = [`<button type="button" class="chip" data-f="all" aria-pressed="true">${L.all}</button>`]
    .concat(present.map((t) => `<button type="button" class="chip" data-f="${t}" aria-pressed="false">${esc((L.tags || {})[t] || site.tags[t])}</button>`)).join("");
  const cards = items.map((it, i) => (limit && i >= limit ? it.html.replace(/^<(article|figure) /, "<$1 hidden ") : it.html)).join("\n");
  return `<div class="feed"${limit ? ` data-limit="${limit}"` : ""}>
  <div class="filters" role="group" aria-label="${L.filter}" hidden>${chips}</div>
  <p class="sr-only" aria-live="polite" data-feed-status></p>
  <div class="posts"${lang !== "en" ? ' lang="en"' : ""}>
${cards}
  </div>
</div>`;
}

function pageCard(p, h) {
  return `<article class="card">
  <h${h}><a href="${p.url}">${esc(p.meta.title)}</a></h${h}>
  ${p.meta.description ? `<p>${esc(p.meta.description)}</p>` : ""}
</article>`;
}

function quoteCard(q) {
  const source = q.source_url
    ? `<a href="${esc(q.source_url)}" rel="noopener">${esc(q.source || "Source")}</a>`
    : esc(q.source || "");
  return `<figure class="quote">
  <blockquote><p>${esc(q.quote)}</p></blockquote>
  <figcaption>${esc(q.who)}${source ? `<span class="src">${source}</span>` : ""}</figcaption>
</figure>`;
}

// Cards use h2 on pages with no h2 above the marker, h3 under an h2.
const cardLevel = (before) => (/<h2[\s>]/.test(before) ? 3 : 2);

function expandMarkers(body, lang = "en") {
  let out = "";
  let rest = body;
  const re = /<!--\s*(list|posts|testimonials|feed|form):([a-z0-9,:-]+)\s*-->/;
  let m;
  while ((m = rest.match(re))) {
    out += rest.slice(0, m.index);
    const h = cardLevel(out);
    const [kind, arg] = [m[1], m[2]];
    if (kind === "list") {
      // list:section, or list:section:style. Styles for the home page: index (name beside description),
      // columns (two columns of names with descriptions), row (one ruled row of names).
      const [section, style] = arg.split(":");
      const kids = sectionPages(section);
      const link = (p) => `<a href="${p.url}">${esc(p.meta.title)}</a>`;
      if (!kids.length) out += "";
      else if (style === "index") out += `<dl class="index">${kids.map((p) => `<div><dt>${link(p)}</dt><dd>${esc(p.meta.description || "")}</dd></div>`).join("")}</dl>`;
      else if (style === "columns") out += `<ul class="columns">${kids.map((p) => `<li>${link(p)}<span>${esc(p.meta.description || "")}</span></li>`).join("")}</ul>`;
      else if (style === "row") out += `<ul class="row-list">${kids.map((p) => `<li>${link(p)}<span>${esc(p.meta.description || "")}</span></li>`).join("")}</ul>`;
      else out += `<div class="grid">${kids.map((p) => pageCard(p, h)).join("\n")}</div>`;
    } else if (kind === "posts") {
      const [tag, n] = arg.includes(":") ? arg.split(":") : [null, arg];
      const list = posts.filter((p) => !tag || p.meta.tags.includes(tag)).slice(0, Number(n));
      out += list.length ? `<div class="posts">${list.map((p) => postCard(p, h)).join("\n")}</div>` : "";
    } else if (kind === "form") {
      // form:demo, form:consultation or form:contact (open), form:contact:plain (no heading), or form:consultation:button (opens on click)
      const [k, style] = arg.split(":");
      if (!LEAD_KINDS.includes(k)) throw new Error(`Unknown form "${k}"`);
      out += style === "button" ? leadReveal(k, lang, h) : leadForm(k, lang, { h, heading: style !== "plain" });
    } else if (kind === "feed") {
      const [n, scope] = arg.split(":");
      out += feed(n === "all" ? 0 : Number(n), h, lang, scope || "");
    } else {
      const list = arg === "all" ? quotes : arg.split(",").map((id) => {
        const q = quotes.find((x) => x.id === id);
        if (!q) throw new Error(`Unknown testimonial id "${id}"`);
        return q;
      });
      out += `<div class="quotes">${list.map(quoteCard).join("\n")}</div>`;
    }
    rest = rest.slice(m.index + m[0].length);
  }
  return out + rest;
}

// Menus: a top-level link, plus a button that shows its sub-pages (see static/assets/nav.js).
function menuItems(item) {
  if (item.children) return item.children;
  if (item.section) return sectionPages(item.section).map((p) => ({ label: p.meta.menu || p.meta.title, href: p.url }));
  return [];
}

// Each top-level item is one button that opens its dropdown on hover or click (static/assets/nav.js).
// The dropdown starts with the section's own page, so it stays reachable.
function renderNav(url) {
  return site.nav.map((item, i) => {
    const kids = menuItems(item);
    const current = url === item.href ? ' aria-current="page"' : "";
    if (!kids.length) return `<li><a href="${item.href}"${current}>${esc(item.label)}</a></li>`;
    const links = kids.some((k) => k.href === item.href)
      ? kids
      : [{ label: `All ${item.label.toLowerCase()}`, href: item.href }, ...kids];
    const active = links.some((k) => url.startsWith(k.href));
    const id = `menu-${i}`;
    const list = links.map((k) => `<li><a href="${k.href}"${url === k.href ? ' aria-current="page"' : ""}>${esc(k.label)}</a></li>`).join("");
    return `<li class="has-menu"><button type="button" class="sub top${active ? " active" : ""}" aria-expanded="false" aria-controls="${id}">${esc(item.label)}<svg aria-hidden="true" focusable="false" width="12" height="12" viewBox="0 0 12 12"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="2"/></svg></button><ul id="${id}" class="submenu" hidden>${list}</ul></li>`;
  }).join("\n        ");
}

function structuredData({ url, title, description, type, date, image }) {
  const org = { "@type": "Organization", name: "Sourcemap", url: BASE + "/", logo: BASE + "/assets/logo.png" };
  // Offices, for search engines. Keep in step with the footer in templates/base.html.
  const offices = {
    email: "info@sourcemap.com",
    telephone: "+1-212-401-4067",
    address: [
      { "@type": "PostalAddress", streetAddress: "250 Broadway", addressLocality: "New York", addressRegion: "NY", postalCode: "10007", addressCountry: "US" },
      { "@type": "PostalAddress", streetAddress: "3838 N Ravenswood Ave, Suite 263", addressLocality: "Chicago", addressRegion: "IL", postalCode: "60613", addressCountry: "US" },
      { "@type": "PostalAddress", streetAddress: "34 Boulevard des Italiens", addressLocality: "Paris", postalCode: "75009", addressCountry: "FR" },
    ],
  };
  const data = type === "home"
    ? { "@context": "https://schema.org", ...org, ...offices, description }
    : type === "post"
      ? { "@context": "https://schema.org", "@type": "Article", headline: title, description, datePublished: date, dateModified: date, url: BASE + url,
          mainEntityOfPage: BASE + url, ...(image ? { image: BASE + image } : {}), author: org, publisher: org }
      : { "@context": "https://schema.org", "@type": "WebPage", name: title, description, url: BASE + url, publisher: org };
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

// Search engines show about 160 characters. Longer descriptions are cut at the end of a sentence,
// or at a word. The full text still goes to the sharing tags and to llms.txt.
function searchDescription(text) {
  const t = String(text).replace(/\s+/g, " ").trim();
  if (t.length <= 160) return t;
  let out = "";
  for (const s of t.split(/(?<=[.?!])\s+(?=[A-Z0-9“"])/)) {
    if ((out + " " + s).trim().length > 160) break;
    out = (out + " " + s).trim();
  }
  if (out.length >= 70) return out;
  return t.slice(0, 159).replace(/\s+\S*$/, "").replace(/[,;:]$/, "") + "…";
}

function render({ url, title, description, body, type = "page", date, image }) {
  const lang = langOf(url);
  const L = strings(lang);
  const fullTitle = url === "/" ? `Sourcemap | ${title}` : `${title} | Sourcemap`;
  const vars = {
    title: esc(fullTitle),
    og_title: esc(title),
    description: esc(searchDescription(description || site.description)),
    og_description: esc(description || site.description),
    canonical: BASE + url,
    og_image: BASE + (image || site.og_image || "/assets/logo.png"),
    og_type: type === "post" ? "article" : "website",
    robots: site.launched ? "index, follow, max-image-preview:large" : "noindex, nofollow",
    jsonld: structuredData({ url, title, description: description || site.description, type, date, image }),
    nav: renderNav(url),
    demo: lang === "fr" ? "/fr/contact/" : "/contact/",
    js_lead: LEAD_V,
    leadpanel: leadForm("demo", lang, { h: 2 }),
    // Articles end with their own signup, so the footer does not repeat it there.
    newsletter_footer: type === "post" ? "" : `<div class="foot-nl">${newsletterForm(lang, { h: 2, place: "footer" })}</div>`,
    newsletter_popup: type === "post" ? `<dialog class="nl-dialog" id="nl-dialog" aria-labelledby="nl-popup-t">${newsletterForm(lang, { h: 2, place: "popup" }).replace(/id="(nl-\d+)-t"/, 'id="nl-popup-t"').replace(/aria-labelledby="nl-\d+-t"/, 'aria-labelledby="nl-popup-t"')}<button type="button" class="lead-close" aria-label="${esc((LEAD_TEXT[lang] || LEAD_TEXT.en).nl.close)}"><svg aria-hidden="true" focusable="false" width="18" height="18" viewBox="0 0 18 18"><path d="M3 3l12 12M15 3L3 15" stroke="currentColor" stroke-width="2"/></svg></button></dialog>` : "",
    year: TODAY.slice(0, 4),
    css_v: CSS_V,
    js_v: JS_V,
    content: body,
    lang,
    home: (LANGS.find((l) => l.code === lang) || LANGS[0]).home,
    alternates: alternates(url),
    langmenu: langMenu(url, lang),
    nav_lang: lang === "en" ? "" : ' lang="en"',
    ...Object.fromEntries(Object.entries(L).filter(([, v]) => typeof v === "string").map(([k, v]) => [`t_${k}`, esc(v)])),
  };
  const html = TEMPLATE.replace(/\{\{(\w+)\}\}/g, (_, k) => (k in vars ? vars[k] : ""));
  outputs.set(url, html);
  return html;
}

// ---------- accessibility checks ----------

function checkAccessibility(url, html) {
  const problems = [];
  const main = html.replace(/<script[\s\S]*?<\/script>/g, "");
  for (const img of main.match(/<img\b[^>]*>/g) || []) {
    if (!/\salt="[^"]*"/.test(img)) problems.push(`image without alt text: ${img.slice(0, 80)}`);
  }
  for (const f of main.match(/<iframe\b[^>]*>/g) || []) {
    if (!/\stitle="[^"]+"/.test(f)) problems.push(`frame without a title: ${f.slice(0, 80)}`);
  }
  const headings = [...main.matchAll(/<h([1-6])[\s>]/g)].map((m) => Number(m[1]));
  if (headings.filter((h) => h === 1).length !== 1) problems.push(`page needs exactly one h1 (found ${headings.filter((h) => h === 1).length})`);
  for (let i = 1; i < headings.length; i++) {
    if (headings[i] > headings[i - 1] + 1) problems.push(`heading jumps from h${headings[i - 1]} to h${headings[i]}`);
  }
  for (const a of main.matchAll(/<a\b[^>]*>([\s\S]*?)<\/a>/g)) {
    const text = a[1].replace(/<img\b[^>]*alt="([^"]*)"[^>]*>/g, "$1").replace(/<[^>]+>/g, "").trim();
    if (!text && !/aria-label="[^"]+"/.test(a[0])) problems.push(`link without text: ${a[0].slice(0, 80)}`);
  }
  for (const b of main.matchAll(/<button\b[^>]*>([\s\S]*?)<\/button>/g)) {
    const text = b[1].replace(/<[^>]+>/g, "").trim();
    if (!text && !/aria-label="[^"]+"/.test(b[0])) problems.push(`button without a name: ${b[0].slice(0, 80)}`);
  }
  const ids = [...main.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
  for (const id of new Set(ids.filter((id, i) => ids.indexOf(id) !== i))) problems.push(`duplicate id "${id}"`);
  for (const input of main.match(/<(input|select|textarea)\b[^>]*>/g) || []) {
    if (/type="(hidden|submit|button)"/.test(input)) continue;
    const id = (input.match(/\sid="([^"]+)"/) || [])[1];
    const labelled = /aria-label(ledby)?="[^"]+"/.test(input) || (id && new RegExp(`<label[^>]*for="${id}"`).test(main));
    if (!labelled) problems.push(`form field without a label: ${input.slice(0, 80)}`);
  }
  if (!/<html[^>]*\slang="[a-z]{2}/.test(html)) problems.push("page language not set");
  if (!/<main\b/.test(html)) problems.push("no <main> landmark");
  return problems.map((p) => `${url}: ${p}`);
}

// ---------- build ----------

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });

// Standalone pages first, so anything generated below takes precedence on a clash.
copyDir(path.join(ROOT, "site"), OUT);
fs.rmSync(path.join(OUT, "index.html"), { force: true }); // the old GitHub Pages redirect page
copyDir(path.join(ROOT, "static"), OUT);

const sitemap = [];

const CTA_SECTIONS = ["products", "solutions", "industries"];
// Long product, solution and industry pages get a menu of their sections under the page heading.
function inPageMenu(body) {
  const items = [];
  const out = body.replace(/<h2>([\s\S]*?)<\/h2>/g, (m, inner) => {
    const text = inner.replace(/<[^>]+>/g, "").trim();
    const id = text.toLowerCase().replace(/&[a-z]+;/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    if (!id || items.some((i) => i.id === id)) return m;
    items.push({ id, text });
    return `<h2 id="${id}">${inner}</h2>`;
  });
  if (items.length < 5) return body;
  const nav = `\n<nav class="toc" aria-label="On this page"><ul>${items.map((i) => `<li><a href="#${i.id}">${i.text}</a></li>`).join("")}</ul></nav>\n`;
  const end = out.indexOf("</section>");
  return end < 0 ? out : out.slice(0, end + 10) + nav + out.slice(end + 10);
}

// content/related.json lists, for each page, the words that mark an article as related to it.
// The page shows its four newest matching articles.
const relatedWords = JSON.parse(fs.readFileSync(path.join(ROOT, "content/related.json"), "utf8"));
function relatedArticles(url) {
  const words = relatedWords[url];
  if (!words) return "";
  const re = new RegExp(words.join("|"), "i");
  const match = (list) => list.filter((q) => re.test(`${q.meta.title} ${q.meta.description || ""}`));
  let list = match(posts.filter((q) => q.meta.tags.includes("articles")));
  if (list.length < 4) list = [...list, ...match(posts.filter((q) => !q.meta.tags.includes("articles")))];
  list = list.slice(0, 4);
  if (!list.length) return "";
  return `\n<section class="block">\n  <h2>Related articles</h2>\n  <ul class="related">\n${list.map((q) =>
    `    <li><a href="${q.url}">${esc(q.meta.title)}</a><span>${longDate(q.meta.date)}</span></li>`).join("\n")}\n  </ul>\n</section>`;
}

for (const p of pages) {
  let body = expandMarkers(p.body, langOf(p.url));
  // Every product, solution and industry page ends with a consultation request that opens in place.
  if (CTA_SECTIONS.includes(p.section) && langOf(p.url) === "en") body = inPageMenu(body) + relatedArticles(p.url);
  if (CTA_SECTIONS.includes(p.section) && !/lead-form/.test(body)) body += `\n<section class="block lead-cta">\n${leadReveal("consultation", langOf(p.url))}\n</section>`;
  render({ url: p.url, title: p.meta.title, description: p.meta.description, body, type: p.url === "/" ? "home" : "page" });
  sitemap.push(p.url);
}

// content/superseded.json lists posts that have a newer version: { "old-post-slug": "newer-post-slug" }.
// The older post shows a notice that links to the newer one.
const superseded = JSON.parse(fs.readFileSync(path.join(ROOT, "content/superseded.json"), "utf8"));
const newerNotice = (p) => {
  const slug = superseded[p.url.split("/")[2]];
  if (!slug) return "";
  const n = posts.find((q) => q.url === `/posts/${slug}/`);
  if (!n) throw new Error(`content/superseded.json: no post named ${slug}`);
  return `<p class="notice">A newer version of this article is available: <a href="${n.url}">${esc(n.meta.title)}</a>, published ${longDate(n.meta.date)}.</p>`;
};
for (const slug of Object.keys(superseded)) {
  if (!posts.some((q) => q.url === `/posts/${slug}/`)) throw new Error(`content/superseded.json: no post named ${slug}`);
}

for (const p of posts) {
  const body = `<article class="post">
  <p class="meta"><time datetime="${p.meta.date}">${longDate(p.meta.date)}</time>${tagLinks(p)}</p>
  <h1>${esc(p.meta.title)}</h1>
  ${newerNotice(p)}
  ${p.meta.hero ? `<img class="post-image hero" src="${esc(p.meta.hero)}" alt="" width="${esc(p.meta.hero_w || "1200")}" height="${esc(p.meta.hero_h || "800")}">` : p.meta.image ? `<img class="post-image" src="${esc(p.meta.image)}" alt="" width="480" height="320">` : ""}
  ${expandMarkers(p.body)}
</article>
<section class="block nl-end">${newsletterForm(langOf(p.url), { h: 2, place: "article" })}</section>`;
  render({ url: p.url, title: p.meta.title, description: p.meta.description, body, type: "post", date: p.meta.date, image: p.meta.hero || p.meta.image });
  sitemap.push(p.url);
}

// All posts, then one page per tag. A page in content/pages at the same address replaces the generated one.
const listing = (heading, list) => `<section class="hero"><h1>${esc(heading)}</h1></section>
<section class="block">
${list.length ? `<div class="posts">${list.map((p) => postCard(p, 2)).join("\n")}</div>` : "<p>No posts yet.</p>"}
</section>`;

if (!pageUrls.has("/posts/")) {
  render({ url: "/posts/", title: "News, press, and customer stories", description: site.posts_description,
    body: `<section class="hero"><p class="eyebrow">Resources</p><h1>Articles and news</h1></section>\n<section class="block">\n${feed(0, 2)}\n</section>` });
  sitemap.push("/posts/");
}
for (const [tag, label] of Object.entries(site.tags)) {
  const url = `/${tag}/`;
  if (pageUrls.has(url)) continue;
  const list = posts.filter((p) => p.meta.tags.includes(tag));
  if (!list.length) continue;
  render({ url, title: label, description: (site.tag_descriptions || {})[tag] || `${label} from Sourcemap.`, body: listing(label, list) });
  sitemap.push(url);
}

const problems = [...outputs].flatMap(([url, html]) => checkAccessibility(url, html));
if (problems.length) {
  console.error(`Accessibility check failed. Nothing was published.\n${problems.join("\n")}`);
  process.exit(1);
}
for (const [url, html] of outputs) write(url, html);

// The rules trackers in site/ keep their own design. The build adds the theme switch, the language
// menu and a white logo for the dark theme, so pages uploaded to site/ get them without edits.
// A tracker in site/<lang>/<path>/ is the translation of site/<path>/.
const trackerFiles = walk(path.join(ROOT, "site")).map((f) => path.relative(path.join(ROOT, "site"), f).replace(/\\/g, "/")).filter((r) => r.endsWith("/index.html"));
for (const rel of trackerFiles) {
  const lang = rel.split("/")[0];
  if (!LANGS.some((l) => l.code === lang && l.code !== "en")) continue;
  const en = "/" + rel.slice(lang.length + 1).replace(/index\.html$/, "");
  if (!trackerFiles.includes(en.slice(1) + "index.html")) continue;
  const group = translations.get(en) || { en };
  group[lang] = "/" + rel.replace(/index\.html$/, "");
  translations.set(en, group);
  // A changed deadline or a new rule in the English page means the translation needs the same change.
  const keys = (f) => {
    const src = fs.readFileSync(path.join(ROOT, "site", f), "utf8");
    return [...src.matchAll(/\bd: "(\d{4}-\d{2}-\d{2})", rule: "(\w+)"/g)].map((m) => m[1] + " " + m[2])
      .concat([...src.matchAll(/^\s*id: "(\w+)", short:/gm)].map((m) => "rule " + m[1])).sort().join("\n");
  };
  if (keys(en.slice(1) + "index.html") !== keys(rel)) {
    console.warn(`Translation check: site/${rel} has different deadlines or rules from site${en}index.html. Update the translation.`);
  }
}

// Search engines and AI crawlers that do not run scripts read the static text in the rules pages.
// This runs the page's own code against updates.json, so that text is never older than the page.
function prerenderRules(html, updatesFile, url) {
  if (!fs.existsSync(updatesFile)) return html;
  const data = JSON.parse(fs.readFileSync(updatesFile, "utf8"));
  const script = html.match(/<script>\n(\/\/ Settings\.[\s\S]*?)<\/script>/);
  if (!script) throw new Error(url + ": the page script was not found, so its static text cannot be updated.");
  const els = {};
  const el = () => ({ innerHTML: "", textContent: "", addEventListener() {}, style: {}, classList: { add() {}, remove() {} } });
  const ctx = vm.createContext({
    document: { getElementById: (id) => (els[id] ||= el()), querySelectorAll: () => [], addEventListener() {}, referrer: "" },
    window: { addEventListener() {} }, fetch: () => new Promise(() => {}), console, URLSearchParams, FormData: class {}, DATA: data,
  });
  vm.runInContext(script[1] + "\nstart(DATA);", ctx);
  const clean = (s) => s.replace(/<span class="new"[^>]*>New<\/span>/g, "")
    .replace(/<button class="chip more"[\s\S]*?<\/button>/g, "").replace(/\s*\n\s*/g, " ");
  for (const id of ["dates", "log", "rules"]) {
    const re = new RegExp(`<!--static:${id}-->[\\s\\S]*?<!--/static:${id}-->`);
    if (!re.test(html) || !els[id].innerHTML) throw new Error(`${url}: no static block for ${id}.`);
    html = html.replace(re, () => `<!--static:${id}-->${clean(els[id].innerHTML)}<!--/static:${id}-->`);
  }
  const seed = JSON.stringify({ generated: data.generated, entries: data.entries }).replace(/</g, "\\u003c");
  return html.replace(/const SEED = \{.*\};/, () => `const SEED = ${seed};`)
    .replace(/"dateModified": "[\d-]+"/, `"dateModified": "${data.generated}"`);
}

const THEME_BTN = TEMPLATE.match(/<button type="button" class="icon-btn theme-btn"[\s\S]*?<\/button>/)[0];
for (const f of walk(path.join(ROOT, "site"))) {
  const rel = path.relative(path.join(ROOT, "site"), f).replace(/\\/g, "/");
  if (!rel.endsWith("/index.html")) continue;
  const url = "/" + rel.replace(/index\.html$/, "");
  let html = fs.readFileSync(f, "utf8");
  if (!html.includes('<nav class="hnav">')) continue;
  // The French tracker reads the same update list as the English one.
  const tracker = rel.replace(/^fr\//, "").replace(/index\.html$/, "");
  if (/^(us-trade-rules|eu-supply-chain-rules)\/$/.test(tracker)) html = prerenderRules(html, path.join(ROOT, "site", tracker, "updates.json"), url);
  const lang = langOf(url);
  const L = strings(lang);
  const head = `<script>try{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t)}catch(e){}</script>
<link rel="stylesheet" href="/assets/tracker-theme.css?v=${TRACKER_CSS_V}">
<script src="/assets/nav.js?v=${JS_V}" defer></script>
</head>`;
  const btn = THEME_BTN.replace(/\{\{t_(\w+)\}\}/g, (_, k) => esc(L[k]));
  // Visitors can now save a theme choice in the browser, so the privacy notice says so.
  if (html.includes("This page sets no cookies and stores nothing in your browser.")) {
    html = html.replace("This page sets no cookies and stores nothing in your browser.", "This page sets no cookies. If you pick a light or dark theme, your browser remembers that choice.")
      .replace(/const PRIVACY_NOTICE_VERSION = "[^"]*";/, 'const PRIVACY_NOTICE_VERSION = "2026-12-04";');
  }
  const alt = alternates(url);
  html = html.replace("</head>", (alt ? alt + "\n" : "") + head)
    .replace(/(<header class="site">[\s\S]*?<img )(src="data:image\/png;base64,[^"]*" alt="([^"]*)")>/, '$1class="on-light" $2><img class="on-dark" src="/assets/logo-white.png" alt="$3" width="160">')
    .replace('<nav class="hnav">', `<nav class="hnav"><div class="tools">${langMenu(url, lang)}${btn}</div>`);
  write(url, html);
}

// Standalone pages go in the sitemap too.
for (const f of walk(path.join(ROOT, "site"))) {
  const rel = path.relative(path.join(ROOT, "site"), f).replace(/\\/g, "/");
  if (rel.endsWith("/index.html")) sitemap.push("/" + rel.replace(/index\.html$/, ""));
}

// Before launch, only the standalone pages are open to search engines.
const openPaths = site.launched ? sitemap : sitemap.filter((u) => site.indexed_before_launch.some((p) => u.startsWith(p)));

write("/sitemap.xml", `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${openPaths.map((u) => `  <url><loc>${BASE}${u}</loc></url>`).join("\n")}
</urlset>
`);

write("/robots.txt", site.launched
  ? `User-agent: *\nAllow: /\n\nSitemap: ${BASE}/sitemap.xml\n`
  : `User-agent: *\n${site.indexed_before_launch.map((p) => `Allow: ${p}`).join("\n")}\nDisallow: /\n\nSitemap: ${BASE}/sitemap.xml\n`);

// A plain-text guide to the site for AI tools (llmstxt.org).
const llmLine = (p) => `- [${p.meta.title}](${BASE}${p.url})${p.meta.description ? `: ${p.meta.description}` : ""}`;
let llms = `# Sourcemap\n\n> ${site.description}\n\n`;
for (const item of site.nav.filter((n) => n.section)) {
  const list = sectionPages(item.section);
  if (list.length) llms += `## ${item.label}\n\n${list.map(llmLine).join("\n")}\n\n`;
}
const company = pages.filter((p) => ["about", "testimonials", "accessibility"].includes(p.section));
if (company.length) llms += `## Company\n\n${company.map(llmLine).join("\n")}\n\n`;
// Every post, grouped by type, newest first.
const listed = new Set();
for (const [tag, label] of Object.entries(site.tags)) {
  const list = posts.filter((p) => p.meta.tags.includes(tag) && !listed.has(p.url) && tag !== "articles");
  list.forEach((p) => listed.add(p.url));
  if (list.length) llms += `## ${label}\n\n${list.map((p) => llmLine(p).replace("](", ` (${p.meta.date})](`)).join("\n")}\n\n`;
}
const rest = posts.filter((p) => !listed.has(p.url));
if (rest.length) llms += `## Articles\n\n${rest.map(llmLine).join("\n")}\n\n`;
llms += `## Policies\n\n- [Privacy policy](${BASE}/privacy-policy/)\n- [Terms and conditions](${BASE}/terms-conditions/)\n`;
write("/llms.txt", llms);

// Reminder: the Free ESG Scorecard is closed to search engines while its scores are under review.
if (/name="robots" content="noindex/.test(fs.readFileSync(path.join(ROOT, "site/esg-scores/index.html"), "utf8"))) {
  console.warn(`${site.launched ? "WARNING: the site is launched, but " : "Note: "}/esg-scores/ is set to noindex. Before go-live, replace the robots tag in scripts/esg_page_template.py and remove the X-Robots-Tag rule in netlify.toml.`);
}
console.log(`Built ${pages.length} pages and ${posts.length} posts into _site/ for ${BASE} (launched: ${site.launched}). Accessibility checks passed.`);
