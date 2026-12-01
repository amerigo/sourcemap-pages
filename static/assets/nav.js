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

  toggles.forEach(function (button) {
    button.addEventListener("click", function () {
      var open = button.getAttribute("aria-expanded") !== "true";
      if (button.classList.contains("sub")) closeSubmenus(button);
      setOpen(button, open);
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
      if (!e.target.closest || !e.target.closest("li.has-menu")) closeSubmenus(null);
    });
  });

  // The small-screen menu starts closed only when this script runs.
  var menu = document.getElementById("site-nav");
  var toggle = document.querySelector("header.site .menu-toggle");
  if (menu && toggle && window.matchMedia("(max-width: 1000px)").matches) setOpen(toggle, false);
})();
