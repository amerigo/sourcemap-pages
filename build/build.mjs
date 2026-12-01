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
import crypto from "node:crypto";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const OUT = path.join(ROOT, "_site");
const site = JSON.parse(fs.readFileSync(path.join(ROOT, "content/site.json"), "utf8"));
const quotes = JSON.parse(fs.readFileSync(path.join(ROOT, "content/testimonials.json"), "utf8"));

// Netlify sets URL to the site's main address. Locally the build uses a placeholder.
const BASE = (process.env.URL || site.url || "http://localhost:8080").replace(/\/$/, "");
const TEMPLATE = fs.readFileSync(path.join(ROOT, "templates/base.html"), "utf8");
const TODAY = new Date().toISOString().slice(0, 10);

// A short fingerprint of each shared file goes in its link (site.css?v=1a2b3c4d),
// so browsers fetch a new copy as soon as the file changes.
const version = (rel) => crypto.createHash("sha1").update(fs.readFileSync(path.join(ROOT, "static", rel))).digest("hex").slice(0, 8);
const CSS_V = version("assets/site.css");
const JS_V = version("assets/nav.js");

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

// ---------- rendering ----------

const tagLinks = (p) => p.meta.tags.map((t) => `<a class="tag" href="/${t}/">${esc(site.tags[t])}</a>`).join("");

function postCard(p, h) {
  return `<article class="card">
  <p class="meta"><time datetime="${p.meta.date}">${longDate(p.meta.date)}</time>${tagLinks(p)}</p>
  <h${h}><a href="${p.url}">${esc(p.meta.title)}</a></h${h}>
  ${p.meta.description ? `<p>${esc(p.meta.description)}</p>` : ""}
</article>`;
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

function expandMarkers(body) {
  let out = "";
  let rest = body;
  const re = /<!--\s*(list|posts|testimonials):([a-z0-9,:-]+)\s*-->/;
  let m;
  while ((m = rest.match(re))) {
    out += rest.slice(0, m.index);
    const h = cardLevel(out);
    const [kind, arg] = [m[1], m[2]];
    if (kind === "list") {
      const kids = sectionPages(arg);
      out += kids.length ? `<div class="grid">${kids.map((p) => pageCard(p, h)).join("\n")}</div>` : "";
    } else if (kind === "posts") {
      const [tag, n] = arg.includes(":") ? arg.split(":") : [null, arg];
      const list = posts.filter((p) => !tag || p.meta.tags.includes(tag)).slice(0, Number(n));
      out += list.length ? `<div class="grid">${list.map((p) => postCard(p, h)).join("\n")}</div>` : "";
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

function renderNav(url) {
  return site.nav.map((item, i) => {
    const kids = menuItems(item);
    const active = url.startsWith(item.href) || kids.some((k) => url.startsWith(k.href));
    const current = url === item.href ? ' aria-current="page"' : "";
    const top = `<a href="${item.href}"${current}${active ? ' class="active"' : ""}>${esc(item.label)}</a>`;
    if (!kids.length) return `<li>${top}</li>`;
    const id = `menu-${i}`;
    const list = kids.map((k) => `<li><a href="${k.href}"${url === k.href ? ' aria-current="page"' : ""}>${esc(k.label)}</a></li>`).join("");
    return `<li class="has-menu">${top}<button type="button" class="sub" aria-expanded="false" aria-controls="${id}"><span class="sr-only">${esc(item.label)} pages</span><svg aria-hidden="true" focusable="false" width="12" height="12" viewBox="0 0 12 12"><path d="M2 4l4 4 4-4" fill="none" stroke="currentColor" stroke-width="2"/></svg></button><ul id="${id}" class="submenu" hidden>${list}</ul></li>`;
  }).join("\n        ");
}

function structuredData({ url, title, description, type, date }) {
  const org = { "@type": "Organization", name: "Sourcemap", url: BASE + "/", logo: BASE + "/assets/logo.png" };
  const data = type === "home"
    ? { "@context": "https://schema.org", ...org, description }
    : type === "post"
      ? { "@context": "https://schema.org", "@type": "Article", headline: title, description, datePublished: date, url: BASE + url, publisher: org }
      : { "@context": "https://schema.org", "@type": "WebPage", name: title, description, url: BASE + url, publisher: org };
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

function render({ url, title, description, body, type = "page", date }) {
  const fullTitle = url === "/" ? `Sourcemap | ${title}` : `${title} | Sourcemap`;
  const vars = {
    title: esc(fullTitle),
    og_title: esc(title),
    description: esc(description || site.description),
    canonical: BASE + url,
    og_image: BASE + (site.og_image || "/assets/logo.png"),
    og_type: type === "post" ? "article" : "website",
    robots: site.launched ? "index, follow, max-image-preview:large" : "noindex, nofollow",
    jsonld: structuredData({ url, title, description: description || site.description, type, date }),
    nav: renderNav(url),
    demo: esc(site.demo_url),
    year: TODAY.slice(0, 4),
    css_v: CSS_V,
    js_v: JS_V,
    content: body,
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

for (const p of pages) {
  render({ url: p.url, title: p.meta.title, description: p.meta.description, body: expandMarkers(p.body), type: p.url === "/" ? "home" : "page" });
  sitemap.push(p.url);
}

for (const p of posts) {
  const body = `<article class="post">
  <p class="meta"><time datetime="${p.meta.date}">${longDate(p.meta.date)}</time>${tagLinks(p)}</p>
  <h1>${esc(p.meta.title)}</h1>
  ${expandMarkers(p.body)}
</article>`;
  render({ url: p.url, title: p.meta.title, description: p.meta.description, body, type: "post", date: p.meta.date });
  sitemap.push(p.url);
}

// All posts, then one page per tag. A page in content/pages at the same address replaces the generated one.
const listing = (heading, list) => `<section class="hero"><h1>${esc(heading)}</h1></section>
<section class="block">
${list.length ? `<div class="grid">${list.map((p) => postCard(p, 2)).join("\n")}</div>` : "<p>No posts yet.</p>"}
</section>`;

if (!pageUrls.has("/posts/")) {
  render({ url: "/posts/", title: "All posts", description: site.posts_description, body: listing("All posts", posts) });
  sitemap.push("/posts/");
}
for (const [tag, label] of Object.entries(site.tags)) {
  const url = `/${tag}/`;
  if (pageUrls.has(url)) continue;
  const list = posts.filter((p) => p.meta.tags.includes(tag));
  if (!list.length) continue;
  render({ url, title: label, description: `${label} from Sourcemap.`, body: listing(label, list) });
  sitemap.push(url);
}

const problems = [...outputs].flatMap(([url, html]) => checkAccessibility(url, html));
if (problems.length) {
  console.error(`Accessibility check failed. Nothing was published.\n${problems.join("\n")}`);
  process.exit(1);
}
for (const [url, html] of outputs) write(url, html);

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
if (posts.length) llms += `## Posts\n\n${posts.slice(0, 30).map(llmLine).join("\n")}\n`;
write("/llms.txt", llms);

console.log(`Built ${pages.length} pages and ${posts.length} posts into _site/ for ${BASE} (launched: ${site.launched}). Accessibility checks passed.`);
