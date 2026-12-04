/**
 * SendGrid sync and rule update emails for the Sourcemap Leads workbook.
 *
 * Add this file to the Apps Script project bound to the Sourcemap Leads sheet.
 * Every function name starts with sg_, so nothing here collides with the lead intake code.
 *
 * What it does
 * 1. sg_syncContacts (hourly): sends every lead with marketing consent to SendGrid.
 *    Consent on a rules page goes to the Regulatory updates list. Any other consent goes to the Newsletter list.
 * 2. sg_pullUnsubscribes (hourly, same run): copies unsubscribes from the two SendGrid groups into the Suppression tab.
 * 3. sg_checkRuleUpdates (daily): reads the update lists behind the US and EU rules pages. When a new document
 *    has appeared, it saves an email in SendGrid as a Single Send draft and emails you a link to review it.
 *    Nothing is sent to subscribers by this script. You send the draft from SendGrid.
 *
 * Setup
 * 1. Project Settings, Script Properties: add SENDGRID_API_KEY. Give the key Restricted Access with
 *    Marketing: Full Access and Suppressions: Read Access.
 * 2. Run sg_test once. It checks the key, the lists, the custom fields, the sender, and the feeds. Read the result in the Log tab.
 * 3. Run sg_setup once. It creates the hourly and daily triggers and records the documents already on the pages,
 *    so the first email covers only documents published after setup.
 */

const SG = {
  API: "https://api.sendgrid.com/v3",
  LISTS: {
    newsletter: "6a0247e4-ce41-4747-97b9-e0ad0b1990a6",
    regulatory: "7ea059db-b466-4072-bbd8-73f8b760135f",
  },
  GROUPS: { newsletter: 361147, regulatory: 361148 },
  GROUP_NAMES: { 361147: "Newsletter", 361148: "Regulatory updates" },
  SENDER_EMAIL: "updates@sourcemap.com",
  // A source page whose address contains one of these is a rules page.
  RULES_PAGES: ["us-trade-rules", "eu-supply-chain-rules", "supply-chain-rules"],
  FEEDS: [
    { key: "us", name: "US supply chain rules",
      page: "https://amerigo.github.io/sourcemap-pages/us-trade-rules/",
      feed: "https://amerigo.github.io/sourcemap-pages/us-trade-rules/updates.json" },
    { key: "eu", name: "EU supply chain rules",
      page: "https://amerigo.github.io/sourcemap-pages/eu-supply-chain-rules/",
      feed: "https://amerigo.github.io/sourcemap-pages/eu-supply-chain-rules/updates.json" },
  ],
  LOGO: "https://amerigo.github.io/sourcemap-pages/assets/logo-white.png",
  ADDRESS: "Sourcemap Inc., 250 Broadway 24th Floor, New York, NY 10007, USA",
  STATE_TAB: "Update emails",
  TZ: "America/New_York",
};

/* ---------- Setup and checks ---------- */

function sg_setup() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (/^sg_/.test(t.getHandlerFunction())) ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger("sg_hourly").timeBased().everyHours(1).create();
  ScriptApp.newTrigger("sg_checkRuleUpdates").timeBased().everyDays(1).atHour(9).inTimezone(SG.TZ).create();
  const seeded = sg_seedSeen_();
  sg_log_("SendGrid setup", "Triggers created. " + seeded + " documents already on the pages were recorded and will not be emailed.");
}

function sg_test() {
  const out = [];
  try {
    const fields = sg_fieldIds_();
    out.push("Custom fields found: " + Object.keys(fields).join(", "));
    Object.keys(SG.LISTS).forEach(function (k) {
      const l = sg_call_("get", "/marketing/lists/" + SG.LISTS[k]);
      out.push("List " + l.name + ": " + l.contact_count + " contacts");
    });
    out.push("Sender ID: " + sg_senderId_());
    Object.keys(SG.GROUPS).forEach(function (k) {
      out.push("Group " + SG.GROUPS[k] + ": " + sg_call_("get", "/asm/groups/" + SG.GROUPS[k] + "/suppressions").length + " unsubscribes");
    });
    SG.FEEDS.forEach(function (f) { out.push(f.name + " feed: " + sg_feed_(f).length + " documents"); });
    out.push("Leads with consent: " + sg_consented_().length);
    sg_log_("SendGrid test", out.join(" | "));
  } catch (err) {
    sg_log_("SendGrid test FAILED", out.join(" | ") + " | " + err.message);
    throw err;
  }
}

function sg_hourly() {
  sg_pullUnsubscribes();
  sg_syncContacts();
}

/* ---------- 1. Contacts ---------- */

// One entry per email address with marketing consent, read from the Leads tab.
function sg_consented_() {
  const ss = SpreadsheetApp.getActive();
  const rows = ss.getSheetByName("Leads").getDataRange().getValues();
  const head = rows.shift().map(String);
  const col = function (name) {
    const i = head.indexOf(name);
    if (i < 0) throw new Error('The Leads tab has no "' + name + '" column.');
    return i;
  };
  const c = { received: col("Received (New York)"), type: col("Lead type"), page: col("Source page or video"),
    name: col("Name"), email: col("Email"), topics: col("Topics"), consent: col("Marketing consent"),
    notice: col("Privacy notice version") };
  const blocked = sg_suppressed_();
  const people = {};
  rows.forEach(function (r) {
    const email = String(r[c.email] || "").trim().toLowerCase();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || blocked[email]) return;
    if (!/^yes/i.test(String(r[c.consent]).trim())) return;
    const page = String(r[c.page] || "");
    const isRules = SG.RULES_PAGES.some(function (p) { return page.indexOf(p) >= 0; });
    const p = people[email] || (people[email] = { email: email, lists: {} });
    p.lists[isRules ? "regulatory" : "newsletter"] = true;
    // The latest consenting submission supplies the details.
    const parts = String(r[c.name] || "").trim().split(/\s+/);
    p.first = parts.shift() || "";
    p.last = parts.join(" ");
    p.source_page = page.slice(0, 250);
    p.consent_date = sg_day_(r[c.received]);
    p.notice_version = String(r[c.notice] || "");
    p.topic = isRules ? String(r[c.topics] || "").slice(0, 250) : "newsletter";
  });
  return Object.keys(people).map(function (k) { return people[k]; });
}

function sg_syncContacts() {
  try {
    const people = sg_consented_();
    const props = PropertiesService.getScriptProperties();
    const digest = sg_md5_(JSON.stringify(people));
    if (digest === props.getProperty("SG_LAST_SYNC")) return;   // Nothing new since the last run.
    const fields = sg_fieldIds_();
    let sent = 0;
    Object.keys(SG.LISTS).forEach(function (key) {
      const batch = people.filter(function (p) { return p.lists[key]; }).map(function (p) {
        const custom = {};
        ["source_page", "consent_date", "notice_version", "topic"].forEach(function (f) {
          if (p[f]) custom[fields[f]] = p[f];
        });
        return { email: p.email, first_name: p.first, last_name: p.last, custom_fields: custom };
      });
      for (let i = 0; i < batch.length; i += 1000) {
        sg_call_("put", "/marketing/contacts", { list_ids: [SG.LISTS[key]], contacts: batch.slice(i, i + 1000) });
      }
      sent += batch.length;
    });
    props.setProperty("SG_LAST_SYNC", digest);
    sg_log_("SendGrid sync", people.length + " consenting contacts sent to SendGrid (" + sent + " list memberships).");
  } catch (err) {
    sg_log_("SendGrid sync FAILED", err.message);
    throw err;
  }
}

/* ---------- 2. Unsubscribes ---------- */

function sg_suppressed_() {
  const sh = SpreadsheetApp.getActive().getSheetByName("Suppression");
  const out = {};
  sh.getDataRange().getValues().slice(1).forEach(function (r) {
    const e = String(r[0] || "").trim().toLowerCase();
    if (e) out[e] = true;
  });
  return out;
}

function sg_pullUnsubscribes() {
  try {
    const sh = SpreadsheetApp.getActive().getSheetByName("Suppression");
    const known = sg_suppressed_();
    const add = [];
    Object.keys(SG.GROUPS).forEach(function (key) {
      const id = SG.GROUPS[key];
      sg_call_("get", "/asm/groups/" + id + "/suppressions").forEach(function (email) {
        const e = String(email).trim().toLowerCase();
        if (!e || known[e]) return;
        known[e] = true;
        add.push([e, new Date(), "Unsubscribed from " + SG.GROUP_NAMES[id] + " emails", "SendGrid"]);
      });
    });
    if (add.length) {
      sh.getRange(sh.getLastRow() + 1, 1, add.length, 4).setValues(add);
      sg_log_("SendGrid unsubscribes", add.length + " added to Suppression.");
    }
  } catch (err) {
    sg_log_("SendGrid unsubscribes FAILED", err.message);
    throw err;
  }
}

/* ---------- 3. Rule update emails ---------- */

function sg_feed_(f) {
  const res = UrlFetchApp.fetch(f.feed, { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) throw new Error(f.name + " feed returned " + res.getResponseCode());
  return (JSON.parse(res.getContentText()).entries || []).map(function (e) {
    return { key: f.key + ":" + (e.doc || e.url), page: f.key, date: e.date || "", type: e.type || "",
      title: e.title || "", summary: e.summary || "", url: e.url || "", added: e.added || "" };
  });
}

function sg_stateTab_() {
  const ss = SpreadsheetApp.getActive();
  let sh = ss.getSheetByName(SG.STATE_TAB);
  if (!sh) {
    sh = ss.insertSheet(SG.STATE_TAB);
    sh.appendRow(["Key", "Page", "Published", "Type", "Title", "Link", "Recorded", "Email draft"]);
    sh.setFrozenRows(1);
  }
  return sh;
}

function sg_seen_() {
  const out = {};
  sg_stateTab_().getDataRange().getValues().slice(1).forEach(function (r) { out[String(r[0])] = true; });
  return out;
}

function sg_record_(items, draft) {
  if (!items.length) return;
  const sh = sg_stateTab_();
  const rows = items.map(function (e) {
    return [e.key, e.page.toUpperCase(), e.date, e.type, sg_cell_(e.title), e.url, new Date(), draft];
  });
  sh.getRange(sh.getLastRow() + 1, 1, rows.length, 8).setValues(rows);
}

// Records everything on the pages today, so only later documents are emailed.
function sg_seedSeen_() {
  const seen = sg_seen_();
  let fresh = [];
  SG.FEEDS.forEach(function (f) { fresh = fresh.concat(sg_feed_(f).filter(function (e) { return !seen[e.key]; })); });
  sg_record_(fresh, "Already on the page at setup");
  return fresh.length;
}

function sg_checkRuleUpdates() {
  try {
    const seen = sg_seen_();
    const sections = [];
    let fresh = [];
    SG.FEEDS.forEach(function (f) {
      const items = sg_feed_(f).filter(function (e) { return !seen[e.key]; })
        .sort(function (a, b) { return a.date < b.date ? 1 : -1; });
      if (items.length) sections.push({ feed: f, items: items });
      fresh = fresh.concat(items);
    });
    if (!fresh.length) return;   // No change on either page: no email.

    const today = Utilities.formatDate(new Date(), SG.TZ, "MMMM d, yyyy");
    const subject = fresh.length === 1
      ? "Supply chain rule update: " + sg_short_(fresh[0].title, 70)
      : fresh.length + " supply chain rule updates, " + today;
    const draft = sg_call_("post", "/marketing/singlesends", {
      name: "Rule updates " + Utilities.formatDate(new Date(), SG.TZ, "yyyy-MM-dd"),
      send_to: { list_ids: [SG.LISTS.regulatory] },
      email_config: {
        subject: subject,
        html_content: sg_html_(sections, today),
        generate_plain_content: true,
        suppression_group_id: SG.GROUPS.regulatory,
        sender_id: sg_senderId_(),
        editor: "code",
      },
    });
    const link = "https://mc.sendgrid.com/single-sends/" + draft.id + "/review";
    sg_record_(fresh, link);
    MailApp.sendEmail({
      to: Session.getEffectiveUser().getEmail(),
      subject: "Rule update email ready for review: " + fresh.length + " new " + (fresh.length === 1 ? "document" : "documents"),
      body: "A draft email to the Regulatory updates list is waiting in SendGrid.\n\n" +
        fresh.map(function (e) { return "- " + e.title + " (" + e.page.toUpperCase() + ", " + e.date + ")"; }).join("\n") +
        "\n\nReview and send: " + link +
        "\nIf the link does not open, go to Marketing > Single Sends in SendGrid.\n\nNothing has been sent to subscribers.",
    });
    sg_log_("SendGrid rule updates", fresh.length + " new documents. Draft saved: " + link);
  } catch (err) {
    sg_log_("SendGrid rule updates FAILED", err.message);
    throw err;
  }
}

function sg_html_(sections, today) {
  const font = "font-family:Montserrat,Arial,Helvetica,sans-serif;";
  const body = sections.map(function (s) {
    const rows = s.items.map(function (e) {
      return '<tr><td style="padding:14px 0;border-top:1px solid #e3e8ef;' + font + '">' +
        '<div style="font-size:12px;color:#5b6b7f;text-transform:uppercase;letter-spacing:.04em;">' +
        sg_esc_(sg_longDate_(e.date)) + (e.type ? " &middot; " + sg_esc_(e.type) : "") + "</div>" +
        '<div style="font-size:16px;font-weight:700;line-height:1.35;margin-top:4px;">' +
        '<a href="' + sg_esc_(e.url) + '" style="color:#0b1f3a;text-decoration:underline;">' + sg_esc_(e.title) + "</a></div>" +
        (e.summary ? '<div style="font-size:14px;color:#33445a;line-height:1.5;margin-top:4px;">' + sg_esc_(e.summary) + "</div>" : "") +
        "</td></tr>";
    }).join("");
    return '<tr><td style="padding:26px 0 8px;' + font + 'font-size:20px;font-weight:700;color:#0b1f3a;' +
      'border-left:4px solid #38b6ff;padding-left:12px;">' + sg_esc_(s.feed.name) + "</td></tr>" + rows +
      '<tr><td style="padding:6px 0 4px;' + font + 'font-size:14px;"><a href="' + s.feed.page +
      '" style="color:#0b6bcb;">Open the ' + sg_esc_(s.feed.name) + " tracker</a></td></tr>";
  }).join("");
  return '<!doctype html><html><body style="margin:0;background:#f3f5f8;">' +
    '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f3f5f8;"><tr><td align="center" style="padding:24px 12px;">' +
    '<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;">' +
    '<tr><td style="background:#0b1f3a;padding:22px 28px;"><img src="' + SG.LOGO + '" width="150" alt="Sourcemap" style="display:block;border:0;"></td></tr>' +
    '<tr><td style="padding:26px 28px 30px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0">' +
    '<tr><td style="' + font + 'font-size:15px;color:#33445a;line-height:1.55;">New documents were published on the rules Sourcemap tracks. ' +
    "Each title links to the official text.</td></tr>" + body + "</table></td></tr>" +
    '<tr><td style="background:#f3f5f8;padding:20px 28px;' + font + 'font-size:12px;color:#5b6b7f;line-height:1.6;">' +
    "You receive this email because you asked Sourcemap for rule updates. " + sg_esc_(today) + ".<br>" + SG.ADDRESS + "<br>" +
    '<a href="<%asm_group_unsubscribe_raw_url%>" style="color:#5b6b7f;">Unsubscribe from rule updates</a> &middot; ' +
    '<a href="<%asm_preferences_raw_url%>" style="color:#5b6b7f;">Email preferences</a></td></tr>' +
    "</table></td></tr></table></body></html>";
}

/* ---------- Helpers ---------- */

function sg_call_(method, path, payload) {
  const key = PropertiesService.getScriptProperties().getProperty("SENDGRID_API_KEY");
  if (!key) throw new Error("Add SENDGRID_API_KEY in Project Settings, Script Properties.");
  const opt = { method: method, headers: { Authorization: "Bearer " + key }, muteHttpExceptions: true };
  if (payload) { opt.contentType = "application/json"; opt.payload = JSON.stringify(payload); }
  const res = UrlFetchApp.fetch(SG.API + path, opt);
  const code = res.getResponseCode();
  const text = res.getContentText();
  if (code < 200 || code >= 300) throw new Error("SendGrid " + method.toUpperCase() + " " + path + " returned " + code + ": " + text.slice(0, 300));
  return text ? JSON.parse(text) : {};
}

// SendGrid addresses custom fields by ID, not by name.
function sg_fieldIds_() {
  const defs = sg_call_("get", "/marketing/field_definitions").custom_fields || [];
  const out = {};
  defs.forEach(function (d) { out[d.name] = d.id; });
  ["source_page", "consent_date", "notice_version", "topic"].forEach(function (n) {
    if (!out[n]) throw new Error('SendGrid has no custom field named "' + n + '".');
  });
  return out;
}

function sg_senderId_() {
  const list = sg_call_("get", "/marketing/senders");
  const hit = (Array.isArray(list) ? list : list.results || []).filter(function (s) {
    return s.from && String(s.from.email).toLowerCase() === SG.SENDER_EMAIL;
  })[0];
  if (!hit) throw new Error("No SendGrid sender with the address " + SG.SENDER_EMAIL + ".");
  if (hit.verified && hit.verified.status === false) throw new Error("The sender " + SG.SENDER_EMAIL + " is not verified.");
  return hit.id;
}

function sg_log_(event, detail) {
  const sh = SpreadsheetApp.getActive().getSheetByName("Log");
  if (sh) sh.appendRow([Utilities.formatDate(new Date(), SG.TZ, "M/d/yyyy HH:mm:ss"), event, detail]);
  console.log(event + ": " + detail);
}

function sg_day_(v) {
  const d = v instanceof Date ? v : new Date(v);
  return isNaN(d) ? "" : Utilities.formatDate(d, SG.TZ, "yyyy-MM-dd");
}

function sg_longDate_(iso) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (!m) return iso;
  const names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  return names[Number(m[2]) - 1] + " " + Number(m[3]) + ", " + m[1];
}

function sg_short_(s, n) { return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, "") + "…" : s; }

function sg_esc_(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

// A cell that starts with =, +, - or @ would run as a formula. The apostrophe keeps it as text.
function sg_cell_(v) { return /^[=+\-@]/.test(v) ? "'" + v : v; }

function sg_md5_(s) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.MD5, s, Utilities.Charset.UTF_8)
    .map(function (b) { return ((b + 256) % 256).toString(16).padStart(2, "0"); }).join("");
}
