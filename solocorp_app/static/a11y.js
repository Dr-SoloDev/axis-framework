// ── Accessibility: Focus Trap, Escape, Keyboard Nav ────────

(function () {
  "use strict";

  // ── Focus Trap for Modals/Drawers ─────────────────────────
  function trapFocus(container) {
    var focusable = container.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    );
    if (!focusable.length) return;
    var first = focusable[0];
    var last = focusable[focusable.length - 1];

    container.addEventListener("keydown", function (e) {
      if (e.key !== "Tab") return;
      if (e.shiftKey) {
        if (document.activeElement === first) {
          e.preventDefault();
          last.focus();
        }
      } else {
        if (document.activeElement === last) {
          e.preventDefault();
          first.focus();
        }
      }
    });
    first.focus();
  }

  // ── Escape Key Handler ────────────────────────────────────
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;

    // Close onboarding overlay
    var onboarding = document.getElementById("onboardingOverlay");
    if (onboarding) {
      onboarding.remove();
      try { localStorage.setItem("axis-onboarding-done", "1"); } catch (err) {}
      return;
    }

    // Close drawer
    var drawer = document.querySelector(".drawer.open");
    if (drawer) {
      drawer.classList.remove("open");
      var backdrop = document.querySelector(".drawer-backdrop.show");
      if (backdrop) backdrop.classList.remove("show");
      document.body.classList.remove("modal-open");
      return;
    }

    // Close modal
    var modal = document.querySelector(".modal-overlay.show");
    if (modal) {
      modal.classList.remove("show");
      document.body.classList.remove("modal-open");
      return;
    }
  });

  // ── Keyboard Navigation for Sidebar ────────────────────────
  var sidebar = document.querySelector(".sidebar");
  if (sidebar) {
    sidebar.addEventListener("keydown", function (e) {
      var items = Array.from(sidebar.querySelectorAll(".sidebar-nav a"));
      var current = items.indexOf(document.activeElement);
      if (current === -1) return;

      if (e.key === "ArrowDown") {
        e.preventDefault();
        var next = items[current + 1] || items[0];
        next.focus();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        var prev = items[current - 1] || items[items.length - 1];
        prev.focus();
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        document.activeElement.click();
      }
    });
  }

  // ── Inert Background Management ───────────────────────────
  function setInert(open) {
    var body = document.body;
    if (open) {
      body.classList.add("modal-open");
    } else {
      body.classList.remove("modal-open");
    }
  }

  // ── Drawer Toggle ─────────────────────────────────────────
  var drawerToggles = document.querySelectorAll("[data-drawer-toggle]");
  drawerToggles.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var drawerId = btn.getAttribute("data-drawer-toggle");
      var drawer = document.getElementById(drawerId);
      var backdrop = document.querySelector(".drawer-backdrop");
      if (drawer) {
        var isOpen = drawer.classList.toggle("open");
        if (backdrop) backdrop.classList.toggle("show", isOpen);
        setInert(isOpen);
        if (isOpen) trapFocus(drawer);
      }
    });
  });

  // ── Modal Toggle ──────────────────────────────────────────
  var modalToggles = document.querySelectorAll("[data-modal-toggle]");
  modalToggles.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var modalId = btn.getAttribute("data-modal-toggle");
      var modal = document.getElementById(modalId);
      if (modal) {
        modal.classList.toggle("show");
        setInert(modal.classList.contains("show"));
        if (modal.classList.contains("show")) trapFocus(modal);
      }
    });
  });

  // ── Command Palette (Cmd+K / Ctrl+K) ─────────────────────
  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key === "k") {
      e.preventDefault();
      var palette = document.getElementById("commandPalette");
      if (palette) {
        palette.classList.toggle("show");
        if (palette.classList.contains("show")) {
          var input = palette.querySelector("input");
          if (input) input.focus();
          setInert(true);
        } else {
          setInert(false);
        }
      }
    }
  });

  // ── Live Region for Dynamic Content ──────────────────────
  var liveRegion = document.createElement("div");
  liveRegion.setAttribute("aria-live", "polite");
  liveRegion.setAttribute("aria-atomic", "true");
  liveRegion.className = "sr-only";
  liveRegion.id = "liveRegion";
  document.body.appendChild(liveRegion);

  window.AxisA11y = {
    announce: function (message) {
      var region = document.getElementById("liveRegion");
      if (region) {
        region.textContent = message;
        setTimeout(function () { region.textContent = ""; }, 3000);
      }
    },
    trapFocus: trapFocus,
    setInert: setInert,
  };
})();
