// Builds the Sourcemap website into _site/.
//
// Run: node build/build.mjs
// Netlify runs it on every push (see netlify.toml). It uses only Node's
// standard library, so there are no packages to install or update.
//
// Inputs
//   content/site.json      site name, nav, post tags, launch switch
//   content/pages/**.html  pages wrapped in the shared template; the folder path is the URL
//   content/posts/*.html   one file per post; the file name is the URL slug
//   templates/base.html    shared header, footer and <head>
//   static/                copied to the site root unchanged (CSS, fonts, logo, _redirects)
//   site/                  standalone pages copied unchanged (us-trade-rules)
//
// Each page and post starts with a front matter block:
//   ---
//   title: Page title
//   description: One sentence for search results and link previews
//   date: 2026-11-24          (posts)
//   tags: news, events        (posts)
//   order: 10                 (optional, sorts pages within a section)
//   ---
//
// Markers a page body can use:
//   <!-- list:products -->    cards for every page in content/pages/products/
//   <!-- posts:3 -->          the 3 latest posts
//   <!-- posts:news:5 -->     the 5 latest posts tagged news

import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const OUT = path.join(ROOT, "_site");
const site = JSON.parse(fs.readFileSync(path.join(ROOT, "content/site.json"), "utf8"));

// Netlify sets URL to the site's main address. Locally the build uses a placeholder.
const BASE = (process.env.URL || site.url || "http://localhost:8080").replace(/\/$/, "");
const TEMPLATE = fs.readFileSync(path.join(ROOT, "templates/base.html"), "utf8");
const TODAY = new Date().toISOString().slice(0, 10);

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

function write(urlPath, html) {
  const file = path.join(OUT, urlPath, urlPath.endsWith(".xml") || urlPath.endsWith(".txt") ? "" : "index.html");
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, html);
}

// ---------- read content ----------

const pagesDir = path.join(ROOT, "content/pages");
const pages = walk(pagesDir).filter((f) => f.endsWith(".html")).map((f) => {
  const rel = path.relative(pagesDir, f).replace(/\\/g, "/");
  // products/index.html -> /products/ ; products/traceability.html -> /products/traceability/
  const url = "/" + rel.replace(/index\.html$/, "").replace(/\.html$/, "/");
  return { ...parse(f), url, section: url.split("/")[1] || "" };
});

const posts = walk(path.join(ROOT, "content/posts")).filter((f) => f.endsWith(".html")).map((f) => {
  const p = parse(f);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(p.meta.date || "")) throw new Error(`${f}: date must be YYYY-MM-DD`);
  for (const t of p.meta.tags) {
    if (!site.tags[t]) throw new Error(`${f}: unknown tag "${t}". Allowed: ${Object.keys(site.tags).join(", ")}`);
  }
  const slug = path.basename(f, ".html");
  return { ...p, url: `/posts/${slug}/` };
}).filter((p) => p.meta.draft !== "true" && p.meta.date <= TODAY)
  .sort((a, b) => b.meta.date.localeCompare(a.meta.date));

// ---------- rendering ----------

function postCard(p) {
  const tags = p.meta.tags.map((t) => `<a class="tag" href="/${t}/">${esc(site.tags[t])}</a>`).join("");
  return `<article class="card">
  <p class="meta"><time datetime="${p.meta.date}">${longDate(p.meta.date)}</time>${tags}</p>
  <h3><a href="${p.url}">${esc(p.meta.title)}</a></h3>
  ${p.meta.description ? `<p>${esc(p.meta.description)}</p>` : ""}
</article>`;
}

function pageCard(p) {
  return `<article class="card">
  <h3><a href="${p.url}">${esc(p.meta.title)}</a></h3>
  ${p.meta.description ? `<p>${esc(p.meta.description)}</p>` : ""}
</article>`;
}

function expandMarkers(body) {
  return body
    .replace(/<!--\s*list:([a-z0-9-]+)\s*-->/g, (_, section) => {
      const kids = pages.filter((p) => p.section === section && p.url !== `/${section}/`)
        .sort((a, b) => a.meta.order - b.meta.order || a.meta.title.localeCompare(b.meta.title));
      return kids.length ? `<div class="grid">${kids.map(pageCard).join("\n")}</div>` : "";
    })
    .replace(/<!--\s*posts:(?:([a-z]+):)?(\d+)\s*-->/g, (_, tag, n) => {
      const list = posts.filter((p) => !tag || p.meta.tags.includes(tag)).slice(0, Number(n));
      return list.length ? `<div class="grid">${list.map(postCard).join("\n")}</div>` : "";
    });
}

function structuredData({ url, title, description, type, date }) {
  const org = {
    "@type": "Organization",
    name: "Sourcemap",
    url: BASE + "/",
    logo: BASE + "/assets/logo.png",
  };
  const data = type === "home"
    ? { "@context": "https://schema.org", ...org, description }
    : type === "post"
      ? { "@context": "https://schema.org", "@type": "Article", headline: title, description, datePublished: date, url: BASE + url, publisher: org }
      : { "@context": "https://schema.org", "@type": "WebPage", name: title, description, url: BASE + url, publisher: org };
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

function render({ url, title, description, body, type = "page", date }) {
  const fullTitle = url === "/" ? `Sourcemap | ${title}` : `${title} | Sourcemap`;
  const nav = site.nav.map((n) => {
    const current = url.startsWith(n.href) && n.href !== "/" ? ' aria-current="page"' : "";
    return `<a href="${n.href}"${current}>${esc(n.label)}</a>`;
  }).join("\n        ");
  const vars = {
    title: esc(fullTitle),
    og_title: esc(title),
    description: esc(description || site.description),
    canonical: BASE + url,
    og_image: BASE + (site.og_image || "/assets/logo.png"),
    og_type: type === "post" ? "article" : "website",
    robots: site.launched ? "index, follow, max-image-preview:large" : "noindex, nofollow",
    jsonld: structuredData({ url, title, description: description || site.description, type, date }),
    nav,
    demo: esc(site.demo_url),
    year: TODAY.slice(0, 4),
    content: body,
  };
  return TEMPLATE.replace(/\{\{(\w+)\}\}/g, (_, k) => (k in vars ? vars[k] : ""));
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
  write(p.url, render({ url: p.url, title: p.meta.title, description: p.meta.description, body: expandMarkers(p.body), type: p.url === "/" ? "home" : "page" }));
  sitemap.push(p.url);
}

for (const p of posts) {
  const tags = p.meta.tags.map((t) => `<a class="tag" href="/${t}/">${esc(site.tags[t])}</a>`).join("");
  const body = `<article class="post">
  <p class="meta"><time datetime="${p.meta.date}">${longDate(p.meta.date)}</time>${tags}</p>
  <h1>${esc(p.meta.title)}</h1>
  ${expandMarkers(p.body)}
</article>`;
  write(p.url, render({ url: p.url, title: p.meta.title, description: p.meta.description, body, type: "post", date: p.meta.date }));
  sitemap.push(p.url);
}

// All posts, then one page per tag that has posts.
const listing = (heading, list) => `<section class="hero"><h1>${esc(heading)}</h1></section>
<section class="block">
${list.length ? `<div class="grid">${list.map(postCard).join("\n")}</div>` : "<p>No posts yet.</p>"}
</section>`;

write("/posts/", render({ url: "/posts/", title: "News and insights", description: site.posts_description, body: listing("News and insights", posts) }));
sitemap.push("/posts/");
for (const [tag, label] of Object.entries(site.tags)) {
  const list = posts.filter((p) => p.meta.tags.includes(tag));
  if (!list.length) continue;
  write(`/${tag}/`, render({ url: `/${tag}/`, title: label, description: `${label} from Sourcemap.`, body: listing(label, list) }));
  sitemap.push(`/${tag}/`);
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
const sections = site.nav.filter((n) => n.href.startsWith("/") && n.href !== "/posts/");
let llms = `# Sourcemap\n\n> ${site.description}\n\n`;
for (const n of sections) {
  const list = pages.filter((p) => p.url.startsWith(n.href));
  if (list.length) llms += `## ${n.label}\n\n${list.map(llmLine).join("\n")}\n\n`;
}
if (posts.length) llms += `## Posts\n\n${posts.slice(0, 30).map(llmLine).join("\n")}\n`;
write("/llms.txt", llms);

console.log(`Built ${pages.length} pages and ${posts.length} posts into _site/ for ${BASE} (launched: ${site.launched})`);
