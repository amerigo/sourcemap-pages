// Main menu: buttons open and close each sub-menu and, on small screens, the whole menu.
// Without this script, every top-level link still leads to a page listing its sub-pages.
(function () {
  var toggles = document.querySelectorAll("header.site button[aria-controls]");

  function setOpen(button, open) {
    var panel = document.getElementById(button.getAttribute("aria-controls"));
    button.setAttribute("aria-expanded", open ? "true" : "false");
    if (panel) panel.hidden = !open;
  }

  function closeSubmenus(except) {
    document.querySelectorAll("header.site button.sub[aria-expanded='true']").forEach(function (b) {
      if (b !== except) setOpen(b, false);
    });
  }

  // On screens with a mouse, a dropdown opens when the pointer rests on it and closes shortly after it leaves.
  // A click opens it too; a click on a dropdown that hover opened keeps it open.
  var canHover = window.matchMedia("(hover: hover) and (min-width: 1001px)");
  var byHover = null;
  toggles.forEach(function (button) {
    button.addEventListener("click", function () {
      var open = button.getAttribute("aria-expanded") !== "true";
      if (byHover === button) { open = true; byHover = null; }
      if (button.classList.contains("sub")) closeSubmenus(button);
      setOpen(button, open);
    });
  });
  document.querySelectorAll("header.site .has-menu").forEach(function (item) {
    var button = item.querySelector("button.sub");
    var timer;
    item.addEventListener("mouseenter", function () {
      if (!canHover.matches) return;
      clearTimeout(timer);
      if (button.getAttribute("aria-expanded") !== "true") {
        closeSubmenus(button);
        setOpen(button, true);
        byHover = button;
      }
    });
    item.addEventListener("mouseleave", function () {
      if (!canHover.matches) return;
      timer = setTimeout(function () {
        if (item.contains(document.activeElement) && byHover !== button) return;
        setOpen(button, false);
        if (byHover === button) byHover = null;
      }, 250);
    });
  });

  // Escape closes the open sub-menu and returns focus to its button.
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var open = document.querySelector("header.site button.sub[aria-expanded='true']");
    if (open) { setOpen(open, false); open.focus(); }
  });

  // A click or focus outside the menu closes any open sub-menu.
  ["click", "focusin"].forEach(function (type) {
    document.addEventListener(type, function (e) {
      if (!e.target.closest || !e.target.closest(".has-menu")) closeSubmenus(null);
    });
  });

  // The small-screen menu starts closed only when this script runs.
  var menu = document.getElementById("site-nav");
  var toggle = document.querySelector("header.site .menu-toggle");
  if (menu && toggle && window.matchMedia("(max-width: 1000px)").matches) setOpen(toggle, false);
})();

// Theme: follows the device until the visitor picks one; the choice stays in this browser only.
(function () {
  var btn = document.querySelector(".theme-btn");
  if (!btn) return;
  var root = document.documentElement;
  var media = window.matchMedia("(prefers-color-scheme: dark)");
  function current() { return root.getAttribute("data-theme") || (media.matches ? "dark" : "light"); }
  function label() {
    btn.setAttribute("aria-label", current() === "dark" ? btn.dataset.labelLight : btn.dataset.labelDark);
  }
  btn.hidden = false;
  label();
  btn.addEventListener("click", function () {
    var next = current() === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (e) {}
    label();
  });
  if (media.addEventListener) media.addEventListener("change", label);
})();

// Post feeds: filter buttons by type. Without this script, the first items show with no filters.
document.querySelectorAll(".feed").forEach(function (feed) {
  var bar = feed.querySelector(".filters");
  var status = feed.querySelector("[data-feed-status]");
  var items = Array.prototype.slice.call(feed.querySelectorAll(".post-card"));
  var limit = Number(feed.getAttribute("data-limit")) || 0;
  var lang = document.documentElement.lang;
  var words = lang === "fr" ? "{n} éléments affichés" : "Showing {n} items";
  function apply(f) {
    var shown = 0;
    items.forEach(function (it) {
      var match = f === "all" || it.getAttribute("data-tags").split(" ").indexOf(f) > -1;
      var show = match && (!limit || shown < limit);
      it.hidden = !show;
      if (show) shown++;
    });
    bar.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-f") === f ? "true" : "false"); });
    if (status) status.textContent = words.replace("{n}", shown);
  }
  bar.hidden = false;
  bar.addEventListener("click", function (e) {
    var b = e.target.closest("button[data-f]");
    if (b) apply(b.getAttribute("data-f"));
  });
});

// Videos load from YouTube only after the visitor presses play.
document.querySelectorAll(".video[data-src]").forEach(function (box) {
  var btn = box.querySelector("button");
  if (!btn) return;
  btn.addEventListener("click", function () {
    var f = document.createElement("iframe");
    f.src = box.getAttribute("data-src") + "?autoplay=1";
    f.title = box.getAttribute("data-title");
    f.allow = "autoplay; fullscreen";
    f.allowFullscreen = true;
    box.textContent = "";
    box.appendChild(f);
    f.focus();
  });
});
