// Theme bootstrap — runs in <head> before the stylesheet paints.
// Default is light (Owner decision); localStorage `axis-theme` may force
// light/dark, or "system" to follow the OS preference (Settings choice).
(function () {
  "use strict";
  try {
    var theme = localStorage.getItem("axis-theme");
    if (theme !== "light" && theme !== "dark") {
      // migrate the pre-P1a key once, then drop it
      var legacy = localStorage.getItem("axis.home.theme");
      if (legacy === "light" || legacy === "dark") {
        theme = legacy;
        localStorage.setItem("axis-theme", legacy);
        localStorage.removeItem("axis.home.theme");
      }
    }
    if (theme === "light" || theme === "dark") {
      document.documentElement.setAttribute("data-theme", theme);
    } else if (theme === "system") {
      var prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      document.documentElement.setAttribute(
        "data-theme",
        prefersDark ? "dark" : "light"
      );
    }
  } catch (error) {
    /* private mode / storage disabled: markup default (light) wins */
  }
})();
