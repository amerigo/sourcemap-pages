// Lead forms: "Book a demo", "Request a consultation" and "Get in touch", plus newsletter signups.
// 1. "Book a demo" opens the form in a window. Other buttons open their form in place.
// 2. Every field shows at once. Free and throwaway email providers are turned away when the form is sent.
// 3. The company is guessed from the email domain when that field is still empty.
// 4. Requests go to the Google Form behind the leads sheet (see leadForm and newsletterForm in build/build.mjs).
// 5. On articles, a newsletter window opens once per page view, halfway down. Nothing is stored in the browser.
(() => {
  // Consumer and throwaway email domains. A request from one of these is not sent.
  const FREE = new Set(`gmail.com googlemail.com yahoo.com yahoo.co.uk yahoo.fr yahoo.it yahoo.es yahoo.de yahoo.ca yahoo.co.in yahoo.com.br ymail.com rocketmail.com
    hotmail.com hotmail.co.uk hotmail.fr hotmail.it hotmail.es hotmail.de outlook.com outlook.fr outlook.it outlook.es outlook.de live.com live.fr live.it live.co.uk msn.com passport.com
    aol.com aim.com icloud.com me.com mac.com proton.me protonmail.com protonmail.ch pm.me tutanota.com tuta.io tutamail.com fastmail.com fastmail.fm hey.com
    gmx.com gmx.net gmx.de gmx.fr gmx.at gmx.ch web.de t-online.de freenet.de mail.com email.com inbox.com zoho.com zohomail.com yandex.com yandex.ru ya.ru mail.ru bk.ru list.ru inbox.ru rambler.ru
    qq.com 163.com 126.com yeah.net sina.com sina.cn sohu.com aliyun.com foxmail.com naver.com daum.net hanmail.net
    orange.fr wanadoo.fr free.fr sfr.fr neuf.fr laposte.net bbox.fr numericable.fr club-internet.fr aliceadsl.fr
    libero.it virgilio.it alice.it tin.it tiscali.it email.it fastwebnet.it inwind.it iol.it
    btinternet.com sky.com virginmedia.com talktalk.net ntlworld.com blueyonder.co.uk
    comcast.net verizon.net att.net sbcglobal.net bellsouth.net cox.net charter.net earthlink.net optonline.net frontier.com juno.com netzero.net windstream.net
    telenet.be skynet.be ziggo.nl planet.nl home.nl kpnmail.nl hetnet.nl xs4all.nl bluewin.ch wp.pl o2.pl onet.pl interia.pl seznam.cz centrum.cz
    terra.com.br uol.com.br bol.com.br ig.com.br rediffmail.com shaw.ca rogers.com sympatico.ca bigpond.com optusnet.com.au
    mailinator.com guerrillamail.com guerrillamail.net sharklasers.com 10minutemail.com tempmail.com temp-mail.org yopmail.com yopmail.fr trashmail.com
    getnada.com dispostable.com maildrop.cc throwawaymail.com mohmal.com mailnesia.com spamgourmet.com emailondeck.com burnermail.io duck.com mozmail.com
    simplelogin.com anonaddy.me`.split(/\s+/).filter(Boolean));

  const TEXT = {
    en: {
      format: "Enter a valid email address.",
      free: "Please use your work email. We reply to company addresses only. If you do not have one, write to info@sourcemap.com.",
      missing: "Still needed: ", first: "first name", last: "last name", company: "company", role: "job title", country: "country",
      subscribed: "Thank you. You are subscribed to the Sourcemap newsletter.",
      sending: "Sending.", sent: "Thank you. A member of the Sourcemap team will reply by email, usually within one business day.",
      failed: "The request could not be sent. Please email info@sourcemap.com.",
    },
    fr: {
      format: "Saisissez une adresse e-mail valide.",
      free: "Merci d’utiliser votre e-mail professionnel. Nous répondons uniquement aux adresses d’entreprise. À défaut, écrivez à info@sourcemap.com.",
      missing: "Il manque : ", first: "prénom", last: "nom", company: "entreprise", role: "fonction", country: "pays",
      subscribed: "Merci. Vous êtes inscrit à la newsletter Sourcemap.",
      sending: "Envoi en cours.", sent: "Merci. Un membre de l’équipe Sourcemap vous répondra par e-mail, en général sous un jour ouvré.",
      failed: "La demande n’a pas pu être envoyée. Écrivez à info@sourcemap.com.",
    },
  };

  const domainOf = (email) => email.split("@")[1]?.toLowerCase().replace(/\.$/, "") || "";
  const isFree = (domain) => {
    if (FREE.has(domain)) return true;
    // Regional variants such as yahoo.com.mx or hotmail.co.jp
    return /^(yahoo|hotmail|outlook|live|gmx|yandex|aol)\.[a-z.]+$/.test(domain);
  };
  // acme-corp.co.uk becomes "Acme Corp", as a starting point the person can change.
  const guessCompany = (domain) => {
    const parts = domain.split(".");
    let core = parts[0];
    if (["mail", "email", "corp", "us", "eu", "uk", "fr"].includes(core) && parts.length > 2) core = parts[1];
    return core.split(/[-_]/).map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
  };

  const send = async (form) => {
    const body = new URLSearchParams();
    for (const [key, value] of new FormData(form)) {
      if (key.startsWith("entry.")) body.append(key, String(value).slice(0, 2000));
    }
    // Google Forms does not answer cross-site checks, so the page cannot read its reply.
    await fetch(form.action, { method: "POST", mode: "no-cors", body });
  };
  const done = (form, text) => {
    const p = document.createElement("p");
    p.className = "lead-done";
    p.setAttribute("role", "status");
    p.tabIndex = -1;
    p.textContent = text;
    form.replaceChildren(p);
    p.focus();
  };
  let subscribed = false;

  function setup(form) {
    const T = TEXT[form.dataset.lang] || TEXT.en;
    const email = form.querySelector('input[type="email"]');
    const emsg = form.querySelector(`#${email.getAttribute("aria-describedby")}`);
    const status = form.querySelector(".lead-status");
    const by = (name) => form.querySelector(`[autocomplete="${name}"]`);

    const checkEmail = () => {
      const value = email.value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value)) return T.format;
      if (isFree(domainOf(value))) return T.free;
      return "";
    };
    // Leaving the email field checks it and fills in the company if it is empty.
    email.addEventListener("blur", () => {
      if (!email.value.trim()) return;
      const problem = checkEmail();
      emsg.textContent = problem;
      email.setAttribute("aria-invalid", problem ? "true" : "false");
      const company = by("organization");
      if (!problem && !company.value) company.value = guessCompany(domainOf(email.value.trim()));
    });
    email.addEventListener("input", () => { if (emsg.textContent) { emsg.textContent = ""; email.removeAttribute("aria-invalid"); } });

    // The radio buttons change the heading, so the form says what it will send.
    const title = form.querySelector(".lead-title");
    form.querySelectorAll(".lead-type input").forEach((r) => r.addEventListener("change", () => {
      if (title) title.textContent = r.parentElement.textContent.trim();
    }));

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const problem = checkEmail();
      emsg.textContent = problem;
      email.setAttribute("aria-invalid", problem ? "true" : "false");
      if (problem) { email.focus(); return; }
      const required = [["given-name", T.first], ["family-name", T.last], ["organization", T.company], ["organization-title", T.role], ["country-name", T.country]];
      const missing = required.filter(([a]) => !by(a).value.trim());
      if (missing.length) {
        status.textContent = T.missing + missing.map((m) => m[1]).join(", ") + ".";
        by(missing[0][0]).focus();
        return;
      }
      const first = by("given-name");
      const firstValue = first.value.trim();
      const fullName = `${firstValue} ${by("family-name").value.trim()}`;
      const type = form.querySelector(".lead-type input:checked")?.value || "";
      const interests = [...form.querySelectorAll('input[name="interest"]:checked')].map((c) => c.value);
      // The request type and interests share one column in the leads sheet.
      const req = form.querySelector(".lead-type input:checked");
      if (req) req.value = interests.length ? `${type} | Interests: ${interests.join("; ")}` : type;
      first.value = fullName;
      const consent = form.elements.marketing.checked ? "yes" : "no";
      const hidden = form.querySelectorAll('input[type="hidden"]');
      // page | check | referrer, in the order build.mjs writes them
      // The lead type names the row in the Sources tab of the Sourcemap Leads workbook.
      const leadType = { "Book a demo": "Demo request", "Request a consultation": "Consultation", "Get in touch": "Contact" }[type] || "Page form";
      hidden[0].value = `${location.href} | Lead type: ${leadType} | Form: ${type} | Marketing consent: ${consent} | Privacy notice ${form.dataset.privacy}`;
      hidden[1].value = `Country: ${by("country-name").value} | Work email check: passed (${domainOf(email.value.trim())})`;
      hidden[2].value = document.referrer;

      const button = form.querySelector('button[type="submit"]');
      button.disabled = true;
      status.textContent = T.sending;
      try {
        // Only automated senders fill in the hidden "website" field. Their requests are dropped.
        if (!form.elements.website.value) await send(form);
        done(form, T.sent);
      } catch {
        if (req) req.value = type;
        first.value = firstValue;
        status.textContent = T.failed;
        button.disabled = false;
      }
    });
  }

  function setupNewsletter(form) {
    const T = TEXT[form.dataset.lang] || TEXT.en;
    const email = form.querySelector('input[type="email"]');
    const status = form.querySelector(".nl-status");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const value = email.value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value)) {
        status.textContent = T.format;
        email.setAttribute("aria-invalid", "true");
        email.focus();
        return;
      }
      email.removeAttribute("aria-invalid");
      const hidden = form.querySelectorAll('input[type="hidden"]');
      // Signing up is consent to receive the newsletter.
      hidden[0].value = `${location.href} | Lead type: Newsletter | Form: ${form.classList.contains("nl-popup") ? "newsletter popup" : form.classList.contains("nl-footer") ? "newsletter footer" : "newsletter article"} | Marketing consent: yes | Privacy notice ${form.dataset.privacy}`;
      hidden[1].value = document.referrer;
      const button = form.querySelector('button[type="submit"]');
      button.disabled = true;
      status.textContent = T.sending;
      try {
        if (!form.elements.website.value) await send(form);
        subscribed = true;
        done(form, T.subscribed);
      } catch {
        status.textContent = T.failed;
        button.disabled = false;
      }
    });
  }

  document.querySelectorAll("form.lead-form").forEach(setup);
  document.querySelectorAll("form.nl-form").forEach(setupNewsletter);

  // Buttons that reveal a form below them. Without the script, the form shows open.
  document.querySelectorAll(".lead-open").forEach((btn) => {
    const panel = document.getElementById(btn.getAttribute("aria-controls"));
    btn.hidden = false;
    btn.setAttribute("aria-expanded", "false");
    panel.hidden = true;
    btn.addEventListener("click", () => {
      const open = btn.getAttribute("aria-expanded") !== "true";
      btn.setAttribute("aria-expanded", String(open));
      panel.hidden = !open;
      if (open) panel.querySelector("input")?.focus();
    });
  });

  // Windows: Escape closes them, and so does a click on the dimmed page around them.
  const wire = (dialog) => {
    dialog.querySelector(".lead-close").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (e) => {
      const r = dialog.getBoundingClientRect();
      if (e.target === dialog && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) dialog.close();
    });
  };

  // "Book a demo" links open the form in a window. Without the script they go to the contact page.
  const leadDialog = document.getElementById("lead-drawer");
  if (leadDialog && leadDialog.showModal) {
    wire(leadDialog);
    document.querySelectorAll("[data-drawer]").forEach((a) => {
      a.setAttribute("aria-haspopup", "dialog");
      a.addEventListener("click", (e) => {
        e.preventDefault();
        leadDialog.showModal();
        leadDialog.querySelector("input")?.focus();
      });
    });
  }

  // Newsletter window on articles: once per page view, after the reader passes the middle of the article.
  const nlDialog = document.getElementById("nl-dialog");
  const article = document.querySelector("article.post");
  if (nlDialog && nlDialog.showModal && article) {
    wire(nlDialog);
    let shown = false;
    const busy = () => document.querySelector("dialog[open]") || document.activeElement?.closest("form");
    const onScroll = () => {
      if (shown || subscribed) return;
      const r = article.getBoundingClientRect();
      if (r.top + r.height / 2 > window.innerHeight) return;
      if (busy()) return;
      shown = true;
      window.removeEventListener("scroll", onScroll);
      nlDialog.showModal();
    };
    window.addEventListener("scroll", onScroll, { passive: true });
  }
})();
