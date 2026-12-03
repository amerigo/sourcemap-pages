// Lead forms: "Book a demo", "Request a consultation" and "Get in touch".
// 1. Buttons open their form in place: the header drawer, or the panel below a button.
// 2. The form asks for a work email first. Free and throwaway email providers are turned away.
// 3. The rest of the form appears, with the company guessed from the email domain.
// 4. The request goes to the Google Form behind the leads sheet (see leadForm in build/build.mjs).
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
      missing: "Still needed: ", name: "your name", company: "your company",
      sending: "Sending.", sent: "Thank you. A member of the Sourcemap team will reply by email, usually within one business day.",
      failed: "The request could not be sent. Please email info@sourcemap.com.",
    },
    fr: {
      format: "Saisissez une adresse e-mail valide.",
      free: "Merci d’utiliser votre e-mail professionnel. Nous répondons uniquement aux adresses d’entreprise. À défaut, écrivez à info@sourcemap.com.",
      missing: "Il manque : ", name: "votre nom", company: "votre entreprise",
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

  function setup(form) {
    const T = TEXT[form.dataset.lang] || TEXT.en;
    const email = form.querySelector('input[type="email"]');
    const next = form.querySelector(".lead-next");
    const step2 = form.querySelector(".lead-step2");
    const emsg = form.querySelector(".lead-step1 .lead-msg");
    const status = form.querySelector(".lead-status");
    const field = (label) => form.querySelector(`[autocomplete="${label}"]`);

    // With the script running, the rest of the form waits for a work email.
    step2.hidden = true;
    next.hidden = false;

    const checkEmail = () => {
      const value = email.value.trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value)) return T.format;
      if (isFree(domainOf(value))) return T.free;
      return "";
    };
    const proceed = () => {
      const problem = checkEmail();
      emsg.textContent = problem;
      email.setAttribute("aria-invalid", problem ? "true" : "false");
      if (problem) { email.focus(); return false; }
      if (step2.hidden) {
        step2.hidden = false;
        next.hidden = true;
        const company = field("organization");
        if (!company.value) company.value = guessCompany(domainOf(email.value.trim()));
        field("name").focus();
      }
      return true;
    };
    next.addEventListener("click", proceed);
    email.addEventListener("keydown", (e) => { if (e.key === "Enter" && step2.hidden) { e.preventDefault(); proceed(); } });
    // Changing the email to a free address after the form opened is caught on submit.
    email.addEventListener("input", () => { if (emsg.textContent) emsg.textContent = ""; });

    // The radio buttons change the heading, so the form says what it will send.
    const title = form.querySelector(".lead-title");
    form.querySelectorAll(".lead-type input").forEach((r) => r.addEventListener("change", () => {
      if (title) title.textContent = r.parentElement.textContent.trim();
    }));

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!proceed()) return;
      const data = new FormData(form);
      const missing = [];
      if (!field("name").value.trim()) missing.push(["name", T.name]);
      if (!field("organization").value.trim()) missing.push(["organization", T.company]);
      if (missing.length) {
        status.textContent = T.missing + missing.map((m) => m[1]).join(", ") + ".";
        field(missing[0][0]).focus();
        return;
      }
      const type = form.querySelector(".lead-type input:checked")?.value || "";
      const interests = [...form.querySelectorAll('input[name="interest"]:checked')].map((c) => c.value);
      // The request type and interests share one column in the leads sheet.
      const req = form.querySelector(".lead-type input:checked");
      if (req) req.value = interests.length ? `${type} | Interests: ${interests.join("; ")}` : type;
      const consent = data.get("marketing") === "yes" ? "yes" : "no";
      const hidden = form.querySelectorAll('input[type="hidden"]');
      // page | check | referrer, in the order build.mjs writes them
      hidden[0].value = `${location.href} | ${type} | Marketing consent: ${consent} | Privacy notice ${form.dataset.privacy}`;
      hidden[1].value = `Work email check: passed (${domainOf(email.value.trim())})`;
      hidden[2].value = document.referrer;

      const button = form.querySelector('button[type="submit"]');
      button.disabled = true;
      status.textContent = T.sending;
      try {
        // Only automated senders fill in the hidden "website" field. Their requests are dropped.
        if (!form.elements.website.value) {
          const body = new URLSearchParams();
          for (const [key, value] of new FormData(form)) {
            if (key.startsWith("entry.")) body.append(key, String(value).slice(0, 2000));
          }
          // Google Forms does not answer cross-site checks, so the page cannot read its reply.
          await fetch(form.action, { method: "POST", mode: "no-cors", body });
        }
        if (req) req.value = type;
        form.reset();
        step2.hidden = true;
        next.hidden = false;
        emsg.textContent = "";
        status.textContent = "";
        const done = document.createElement("p");
        done.className = "lead-done";
        done.setAttribute("role", "status");
        done.tabIndex = -1;
        done.textContent = T.sent;
        form.replaceChildren(done);
        done.focus();
      } catch {
        if (req) req.value = type;
        status.textContent = T.failed;
        button.disabled = false;
      }
    });
  }

  document.querySelectorAll("form.lead-form").forEach(setup);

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
      if (open) panel.querySelector('input[type="email"]')?.focus();
    });
  });

  // "Book a demo" links open the drawer under the header instead of leaving the page.
  const drawer = document.getElementById("lead-drawer");
  if (drawer) {
    let opener = null;
    const close = () => {
      drawer.hidden = true;
      document.querySelectorAll("[data-drawer]").forEach((a) => a.setAttribute("aria-expanded", "false"));
      opener?.focus();
    };
    document.querySelectorAll("[data-drawer]").forEach((a) => {
      a.setAttribute("aria-controls", "lead-drawer");
      a.setAttribute("aria-expanded", "false");
      a.setAttribute("role", "button");
      a.addEventListener("click", (e) => {
        e.preventDefault();
        if (!drawer.hidden) { close(); return; }
        opener = a;
        drawer.hidden = false;
        a.setAttribute("aria-expanded", "true");
        window.scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
        drawer.querySelector('input[type="email"]')?.focus({ preventScroll: true });
      });
    });
    drawer.querySelector(".lead-close").addEventListener("click", close);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !drawer.hidden) close(); });
  }
})();
