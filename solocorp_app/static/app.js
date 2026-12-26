// Modules page: refresh live status from the runtime without a reload.
// Cosmetic only — the server-rendered HTML is always correct on its own, and a
// failed fetch leaves the last rendered state in place.
(function () {
  "use strict";

  var cards = document.querySelectorAll("[data-module]");
  if (!cards.length) {
    return;
  }

  var POLL_INTERVAL_MS = 5000;

  function setText(selector, id, value) {
    document.querySelectorAll(selector + '="' + id + '"').forEach(function (element) {
      element.textContent = value;
    });
  }

  function setStatus(id, value) {
    document.querySelectorAll('[data-status="' + id + '"]').forEach(function (element) {
      element.textContent = value;
      element.className = "status status--" + value;
    });
  }

  function shortTimestamp(value) {
    if (!value || typeof value !== "string") {
      return "—";
    }
    return value.slice(0, 19).replace("T", " ");
  }

  function applyModule(module) {
    setStatus(module.id, module.status_text);
    setText("[data-checked", module.id, shortTimestamp(module.last_checked));
    setText(
      "[data-response",
      module.id,
      module.response_time_ms === null || module.response_time_ms === undefined
        ? "—"
        : module.response_time_ms + " ms"
    );
    setText("[data-intent", module.id, module.intent);
    setText("[data-connection", module.id, module.observation || "—");

    document.querySelectorAll('[data-error="' + module.id + '"]').forEach(function (error) {
      if (module.last_error) {
        error.textContent = module.last_error;
        error.hidden = false;
      } else {
        error.textContent = "—";
        error.hidden = false;
      }
    });
  }

  // The summary chips come from the same payload: leaving them at their
  // first-render value while cards say "connected" is the page contradicting
  // itself, which reads as a status bug.
  function applyCounts(counts) {
    if (!counts) {
      return;
    }
    setText("[data-count", "total", counts.total + " modules");
    setText("[data-count", "enabled", counts.enabled + " enabled");
    setText("[data-count", "connected", counts.connected + " connected");
    setText("[data-count", "error", counts.error + " error");
  }

  function refresh() {
    fetch("/api/modules", { headers: { Accept: "application/json" } })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (payload) {
        if (!payload || !payload.modules) {
          return;
        }
        payload.modules.forEach(applyModule);
        applyCounts(payload.counts);
      })
      .catch(function () {
        // Runtime unavailable: keep showing the last rendered state.
      });
  }

  window.setInterval(refresh, POLL_INTERVAL_MS);
})();

// MCP catalog (B8): expand cards + filter by name/id. Server-rendered content
// remains the source of truth; this only shows/hides it.
(function () {
  "use strict";

  var expandButtons = document.querySelectorAll("[data-module-expand]");
  expandButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      var id = button.getAttribute("data-module-expand");
      var body = document.getElementById("module-body-" + id);
      if (!body) {
        return;
      }
      var open = body.hidden;
      body.hidden = !open;
      button.setAttribute("aria-expanded", String(open));
    });
  });

  var search = document.getElementById("modules-search");
  if (!search) {
    return;
  }
  var cards = Array.prototype.slice.call(
    document.querySelectorAll(".modules-pc .module-card-v2")
  );
  search.addEventListener("input", function () {
    var query = (search.value || "").trim().toLowerCase();
    cards.forEach(function (card) {
      card.hidden = Boolean(query) && card.textContent.toLowerCase().indexOf(query) === -1;
    });
  });
})();

// MCP hub tabs (#modules / #tools). Both panels are server-rendered; without
// JS they stay visible stacked and the tabs are plain anchors. With JS the
// selected panel is shown and the hash stays shareable.
(function () {
  "use strict";

  var tabs = Array.prototype.slice.call(
    document.querySelectorAll("[data-hub-tab]")
  );
  var panels = Array.prototype.slice.call(
    document.querySelectorAll("[data-hub-panel]")
  );
  if (!tabs.length || !panels.length) {
    return;
  }

  function activate(name, scroll) {
    var found = false;
    panels.forEach(function (panel) {
      var on = panel.getAttribute("data-hub-panel") === name;
      panel.hidden = !on;
      if (on) {
        found = true;
      }
    });
    if (!found) {
      return false;
    }
    tabs.forEach(function (tab) {
      var on = tab.getAttribute("data-hub-tab") === name;
      tab.classList.toggle("is-active", on);
      tab.setAttribute("aria-selected", String(on));
    });
    if (scroll) {
      var panel = document.getElementById(name);
      if (panel) {
        panel.scrollIntoView({ block: "start" });
      }
    }
    return true;
  }

  function fromHash() {
    return window.location.hash === "#tools" ? "tools" : "modules";
  }

  tabs.forEach(function (tab) {
    tab.addEventListener("click", function (event) {
      var name = tab.getAttribute("data-hub-tab");
      if (!name) {
        return;
      }
      event.preventDefault();
      activate(name, true);
      try {
        window.history.replaceState(null, "", "#" + name);
      } catch (error) {
        window.location.hash = name;
      }
    });
  });

  activate(fromHash(), window.location.hash === "#tools");
  window.addEventListener("hashchange", function () {
    activate(fromHash(), true);
  });
})();

// CEO Chat: pre-run cost estimate (Rung 1 E7). Cosmetic and fail-open: the
// server-rendered line stays if the fetch fails, and nothing is sent to a
// provider — /api/chat/estimate is a pure calculation.
(function () {
  "use strict";

  var line = document.getElementById("estimate-line");
  var input = document.querySelector('textarea[name="brief"]');
  if (!line || !input) {
    return;
  }

  var endpoint = line.getAttribute("data-endpoint") || "/api/chat/estimate";
  var timer = null;

  function render(data) {
    if (!data || !data.formatted) {
      return;
    }
    line.textContent =
      "ประมาณการ: " + data.formatted +
      " · เป็นการประมาณ (in ≈ ตัวอักษร/4, out ~800) ยังไม่เรียก provider";
  }

  function ask() {
    fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify({ brief: input.value })
    })
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(render)
      .catch(function () {
        /* fail-open: keep the last rendered estimate */
      });
  }

  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(ask, 350);
  });
})();

// Tools page: client-side filter over the server-rendered catalog. No fetch,
// no inline script — CSP is script-src 'self'.
(function () {
  "use strict";

  var search = document.getElementById("tools-search");
  if (!search) {
    return;
  }

  var modules = Array.prototype.slice.call(
    document.querySelectorAll("[data-tool-module]")
  );
  var note = document.getElementById("tools-filter-note");

  function apply() {
    var query = (search.value || "").trim().toLowerCase();
    var visible = 0;

    modules.forEach(function (module) {
      var cards = Array.prototype.slice.call(
        module.querySelectorAll("[data-tool-name]")
      );
      var shown = 0;
      cards.forEach(function (card) {
        var name = (card.getAttribute("data-tool-name") || "").toLowerCase();
        var desc = (card.getAttribute("data-tool-desc") || "").toLowerCase();
        var match = !query || name.indexOf(query) !== -1 || desc.indexOf(query) !== -1;
        card.hidden = !match;
        if (match) {
          shown += 1;
        }
      });
      module.hidden = Boolean(query) && shown === 0;
      visible += shown;
    });

    if (note) {
      note.hidden = !query;
      if (query) {
        note.textContent = "แสดง " + visible + ' tool ที่ตรงกับ "' + search.value.trim() + '"';
      }
    }
  }

  search.addEventListener("input", apply);
})();

// Settings: copy a provider preset's base URL into the input (F07).
// The presets themselves are rendered server-side; this only copies the
// data-base-url attribute so no endpoint list is duplicated here.
(function () {
  "use strict";

  var select = document.getElementById("preset-select");
  var input = document.getElementById("base_url_input");
  if (!select || !input) {
    return;
  }

  function valueOf(option) {
    return option ? option.getAttribute("data-base-url") || "" : "";
  }

  function apply() {
    var option = select.options[select.selectedIndex];
    var value = valueOf(option);
    if (select.value === "custom") {
      input.value = "";
      input.focus();
    } else if (value) {
      input.value = value;
    }
  }

  select.addEventListener("change", apply);

  // Reflect a stored base URL back into the select so the page opens in sync.
  var current = (input.value || "").trim();
  for (var i = 0; i < select.options.length; i += 1) {
    if (valueOf(select.options[i]) && valueOf(select.options[i]) === current) {
      select.selectedIndex = i;
      return;
    }
  }
  if (!select.value && current) {
    select.value = "custom";
  }
})();


// UNIFIED SHELL (P1b-1): sidebar collapse + mobile drawer + right panel toggle
// + resizable panes + theme toggle. Loaded on every page; each block exits when
// its elements are absent (e.g. no panel on /modules).
(function () {
  "use strict";

  var app = document.getElementById("app");
  if (!app) {
    return;
  }

  var isMobile = function () {
    return window.matchMedia("(max-width: 720px)").matches;
  };

  // ---- sidebar show/hide with persistence -------------------------------
  // The topbar toggle (#mobileSidebar) is the single toggle on every
  // viewport: on desktop it hides the sidebar entirely (sb-hidden; no
  // rail — home.css scopes it to >=721px, so the mobile drawer below is
  // untouched); on mobile it toggles the drawer (sb-open).
  // Persistence key is unchanged: "hidden" is the new closed value,
  // "expanded" is open, and the legacy rail value "collapsed" is read as
  // closed and migrated to "hidden" on load.
  var SIDEBAR_KEY = "axis-sidebar";
  var mobileSidebar = document.getElementById("mobileSidebar");

  function syncSidebarToggleAria(open) {
    if (mobileSidebar) {
      mobileSidebar.setAttribute("aria-expanded", String(open));
    }
  }

  function setSidebarHidden(hidden) {
    app.classList.toggle("sb-hidden", hidden);
    syncSidebarToggleAria(!hidden);
    try {
      localStorage.setItem(SIDEBAR_KEY, hidden ? "hidden" : "expanded");
    } catch (error) {
      /* storage disabled */
    }
  }

  try {
    var storedSidebar = localStorage.getItem(SIDEBAR_KEY);
    var startHidden =
      storedSidebar === "hidden" || storedSidebar === "collapsed";
    app.classList.toggle("sb-hidden", startHidden);
    if (storedSidebar === "collapsed") {
      localStorage.setItem(SIDEBAR_KEY, "hidden");
    }
    syncSidebarToggleAria(
      isMobile() ? app.classList.contains("sb-open") : !startHidden
    );
  } catch (error) {
    /* storage disabled: fall back to the server-rendered open state */
    syncSidebarToggleAria(
      isMobile()
        ? app.classList.contains("sb-open")
        : !app.classList.contains("sb-hidden")
    );
  }

  mobileSidebar?.addEventListener("click", function () {
    if (isMobile()) {
      var open = app.classList.toggle("sb-open");
      // sb-hidden only takes effect at >=721px (home.css), so keeping the
      // desktop preference class on cannot hide the mobile drawer.
      syncSidebarToggleAria(open);
    } else {
      setSidebarHidden(!app.classList.contains("sb-hidden"));
    }
  });

  var backdrop = document.getElementById("sbBackdrop");
  backdrop?.addEventListener("click", function () {
    app.classList.remove("sb-open");
    syncSidebarToggleAria(false);
  });

  // Crossing the 720px boundary swaps which state the toggle describes:
  // the drawer on mobile, the desktop sidebar otherwise.
  window
    .matchMedia("(max-width: 720px)")
    .addEventListener?.("change", function (event) {
      syncSidebarToggleAria(
        event.matches
          ? app.classList.contains("sb-open")
          : !app.classList.contains("sb-hidden")
      );
    });

  // ---- history list: first 7 visible, the rest behind "show more" -------
  // One visibility pass owns both the collapse limit and the search filter:
  // searching always searches everything (the limit only applies with an
  // empty query), and group labels hide when all their items are hidden.
  var historySearch = document.getElementById("historySearch");
  var historyList = document.getElementById("historyList");
  var historyShowMore = document.getElementById("historyShowMore");
  var HISTORY_LIMIT = 7;
  var historyItems = Array.prototype.slice.call(
    document.querySelectorAll(".history-item")
  );
  var historyExpanded = false;

  function syncHistoryGroupLabels() {
    document.querySelectorAll(".group-label").forEach(function (label) {
      var node = label.nextElementSibling;
      var anyVisible = false;
      while (node && !node.classList.contains("group-label")) {
        if (node.classList.contains("history-item") && !node.hidden) {
          anyVisible = true;
        }
        node = node.nextElementSibling;
      }
      label.hidden = !anyVisible;
    });
  }

  function applyHistoryVisibility() {
    var q = historySearch ? historySearch.value.trim().toLowerCase() : "";
    historyItems.forEach(function (item, index) {
      var matches = !q || item.textContent.toLowerCase().includes(q);
      var withinLimit = historyExpanded || index < HISTORY_LIMIT || Boolean(q);
      item.hidden = !(matches && withinLimit);
    });
    syncHistoryGroupLabels();
  }

  function syncHistoryButton() {
    if (!historyShowMore) return;
    var extra = Math.max(0, historyItems.length - HISTORY_LIMIT);
    var moreTemplate =
      historyShowMore.dataset.moreTemplate ||
      "แสดงเพิ่มเติม (อีก {count} รายการ)";
    historyShowMore.textContent = historyExpanded
      ? historyShowMore.dataset.lessText || "แสดงน้อยลง"
      : moreTemplate.replace("{count}", String(extra));
    historyShowMore.setAttribute("aria-expanded", String(historyExpanded));
    historyShowMore.hidden = extra === 0;
  }

  // If the open room sits beyond the fold, start expanded so it stays visible.
  if (
    historyItems.findIndex(function (item) {
      return item.classList.contains("active");
    }) >= HISTORY_LIMIT
  ) {
    historyExpanded = true;
  }
  if (historyList && historyItems.length) {
    applyHistoryVisibility();
    syncHistoryButton();
  }
  historyShowMore?.addEventListener("click", function () {
    historyExpanded = !historyExpanded;
    applyHistoryVisibility();
    syncHistoryButton();
  });
  historySearch?.addEventListener("input", applyHistoryVisibility);

  // ---- right panel toggle (only pages that render a panel) --------------
  // One toggle per window: the topbar (or mobile header) button both opens
  // and closes the panel. The X in the panel header is only a secondary
  // close affordance (Owner request: in overlay mode the panel covers the
  // topbar toggle, so there must always be a way to close it). bindToggle is
  // the reusable pattern for every future feature window.
  // Default closed on every load. Open on load only for (a) the one-time
  // ?panel=result signal the server sends right after a turn that produced
  // a completed task with a real artifact, or (b) the user's own toggle
  // choice kept in sessionStorage for this tab (never localStorage, so a
  // fresh tab always starts closed). On mobile (<= 720px) every load
  // starts closed, signal or not; the user can still open it by hand.
  function bindToggle(button, isOpen, setOpen) {
    button.addEventListener("click", function () {
      setOpen(!isOpen());
    });
  }

  var panelButtons = [
    document.getElementById("panelBtn"),
    document.getElementById("panelBtnMobile"),
  ].filter(Boolean);
  var PANEL_PREF_KEY = "axis-panel";
  function setPanelExpanded(open) {
    panelButtons.forEach(function (btn) {
      btn.setAttribute("aria-expanded", String(open));
    });
  }
  function readPanelPref() {
    try {
      return sessionStorage.getItem(PANEL_PREF_KEY);
    } catch (error) {
      /* storage disabled */
      return null;
    }
  }
  function writePanelPref(open) {
    try {
      sessionStorage.setItem(PANEL_PREF_KEY, open ? "open" : "closed");
    } catch (error) {
      /* storage disabled */
    }
  }
  function applyPanel(open, persist) {
    app.classList.toggle("rp-closed", !open);
    setPanelExpanded(open);
    if (persist) writePanelPref(open);
  }
  if (panelButtons.length) {
    var panelSignalOpen = false;
    var panelTaskSignal = "";
    try {
      var panelParams = new URLSearchParams(window.location.search);
      panelSignalOpen = panelParams.get("panel") === "result";
      panelTaskSignal = panelParams.get("task") || "";
      // Shared with home.js before the signal is stripped: home.js binds the
      // panel to this task (after checking it is rendered in this room).
      window.AXIS_PANEL_SIGNAL = { open: panelSignalOpen, task: panelTaskSignal };
      if (panelSignalOpen || panelTaskSignal) {
        // One-time: strip the signal so a reload or a later visit to this
        // room does not re-open from the old artifact. Keep ?c=... etc.
        panelParams.delete("panel");
        panelParams.delete("task");
        var cleanSearch = panelParams.toString();
        window.history.replaceState(
          null,
          "",
          window.location.pathname +
            (cleanSearch ? "?" + cleanSearch : "") +
            window.location.hash
        );
      }
    } catch (error) {
      /* URL APIs unavailable: fall back to the server-rendered state */
    }
    if (isMobile()) {
      applyPanel(false, false);
    } else if (panelSignalOpen) {
      applyPanel(true, false);
    } else if (readPanelPref() === "open") {
      applyPanel(true, false);
    } else if (readPanelPref() === "closed") {
      applyPanel(false, false);
    }
    // No signal and no stored preference: keep the server-rendered
    // closed state (aria-expanded="false" + rp-closed).
  }
  panelButtons.forEach(function (btn) {
    bindToggle(
      btn,
      function () {
        return !app.classList.contains("rp-closed");
      },
      function (open) {
        applyPanel(open, true);
      }
    );
  });

  // Secondary close button in the panel header. Same path as the toggle so
  // rp-closed, every toggle's aria-expanded and the stored preference stay
  // in sync; it exists because the overlay panel covers the topbar toggle.
  var rpCloseBtn = document.getElementById("rpClose");
  if (rpCloseBtn) {
    rpCloseBtn.addEventListener("click", function () {
      applyPanel(false, true);
    });
  }

  var mobileMq = window.matchMedia("(max-width: 720px)");
  function closePanelOnMobile(matches) {
    if (!panelButtons.length) return;
    if (matches) {
      applyPanel(false, false);
    } else if (readPanelPref() === "open") {
      applyPanel(true, false);
    }
  }
  mobileMq.addEventListener?.("change", function (event) {
    closePanelOnMobile(event.matches);
  });

  // ---- resizable panes (drag like OpenCode) -----------------------------
  var leftHandle = document.getElementById("resizeSidebar");
  var rightHandle = document.getElementById("resizePanel");
  var clamp = function (value, min, max) {
    return Math.min(max, Math.max(min, value));
  };
  try {
    var savedSidebar = Number(localStorage.getItem("axis.home.sidebarW") || 0);
    var savedPanel = Number(localStorage.getItem("axis.home.panelW") || 0);
    if (savedSidebar) {
      app.style.setProperty("--sidebar-expanded-w", savedSidebar + "px");
      leftHandle?.setAttribute("aria-valuenow", String(savedSidebar));
    }
    if (savedPanel) {
      app.style.setProperty("--panel-expanded-w", savedPanel + "px");
      rightHandle?.setAttribute("aria-valuenow", String(savedPanel));
    }
  } catch (error) {
    /* storage disabled */
  }

  function startResize(kind, event) {
    if (event.button !== undefined && event.button !== 0) return;
    event.preventDefault();
    var pane = kind === "sidebar"
      ? document.querySelector(".sidebar")
      : document.querySelector(".rightpanel");
    if (!pane) return;
    var startW = pane.getBoundingClientRect().width;
    if (kind === "sidebar" && app.classList.contains("sb-hidden")) {
      app.classList.remove("sb-hidden");
      syncSidebarToggleAria(true);
      app.style.setProperty("--sidebar-expanded-w", "280px");
      startW = 280;
    }
    var startX = event.clientX;
    app.classList.add("resizing");
    document.body.style.cursor = "col-resize";

    var lastSidebarW = startW;
    var lastPanelW = startW;
    var move = function (e) {
      var dx = e.clientX - startX;
      if (kind === "sidebar") {
        var w = clamp(startW + dx, 220, 420);
        app.style.setProperty("--sidebar-expanded-w", w + "px");
        leftHandle?.setAttribute("aria-valuenow", String(w));
        lastSidebarW = w;
      } else {
        var pw = clamp(startW - dx, 300, 640);
        app.style.setProperty("--panel-expanded-w", pw + "px");
        rightHandle?.setAttribute("aria-valuenow", String(pw));
        lastPanelW = pw;
      }
    };
    var stop = function () {
      app.classList.remove("resizing");
      document.body.style.cursor = "";
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
      // Save to localStorage only on pointerup (not every frame)
      try {
        if (kind === "sidebar") localStorage.setItem("axis.home.sidebarW", String(lastSidebarW));
        else localStorage.setItem("axis.home.panelW", String(lastPanelW));
      } catch (err) {}
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", stop, { once: true });
    window.addEventListener("pointercancel", stop, { once: true });
  }

  leftHandle?.addEventListener("pointerdown", function (e) { startResize("sidebar", e); });
  rightHandle?.addEventListener("pointerdown", function (e) { startResize("panel", e); });

  function nudge(kind, delta) {
    var pane = kind === "sidebar"
      ? document.querySelector(".sidebar")
      : document.querySelector(".rightpanel");
    if (!pane) return;
    var current = pane.getBoundingClientRect().width;
    if (kind === "sidebar") {
      var w = clamp(current + delta, 220, 420);
      app.classList.remove("sb-hidden");
      syncSidebarToggleAria(true);
      app.style.setProperty("--sidebar-expanded-w", w + "px");
      leftHandle?.setAttribute("aria-valuenow", String(w));
      try { localStorage.setItem("axis.home.sidebarW", String(w)); } catch (err) {}
    } else {
      var pw = clamp(current - delta, 300, 640);
      app.style.setProperty("--panel-expanded-w", pw + "px");
      rightHandle?.setAttribute("aria-valuenow", String(pw));
      try { localStorage.setItem("axis.home.panelW", String(pw)); } catch (err) {}
    }
  }
  leftHandle?.addEventListener("keydown", function (e) {
    if (e.key === "ArrowLeft") { e.preventDefault(); nudge("sidebar", -10); }
    if (e.key === "ArrowRight") { e.preventDefault(); nudge("sidebar", 10); }
  });
  rightHandle?.addEventListener("keydown", function (e) {
    if (e.key === "ArrowLeft") { e.preventDefault(); nudge("panel", 10); }
    if (e.key === "ArrowRight") { e.preventDefault(); nudge("panel", -10); }
  });

  leftHandle?.addEventListener("dblclick", function () {
    app.classList.remove("sb-hidden");
    syncSidebarToggleAria(true);
    app.style.setProperty("--sidebar-expanded-w", "280px");
    leftHandle?.setAttribute("aria-valuenow", "280");
    try { localStorage.removeItem("axis.home.sidebarW"); } catch (err) {}
  });
  rightHandle?.addEventListener("dblclick", function () {
    applyPanel(true, true);
    app.style.setProperty("--panel-expanded-w", "380px");
    rightHandle?.setAttribute("aria-valuenow", "380");
    try { localStorage.removeItem("axis.home.panelW"); } catch (err) {}
  });

  // ---- theme toggle (every page with a sidebar) -------------------------
  var themeBtn = document.getElementById("themeBtn");
  var themeLabel = document.getElementById("themeLabel");
  var themeIcon = document.getElementById("themeIcon");
  if (themeBtn && themeLabel && themeIcon) {
    var applyThemeUi = function () {
      var dark = document.documentElement.getAttribute("data-theme") === "dark";
      themeLabel.textContent = dark
        ? themeBtn.dataset.labelLight || "โหมดสว่าง"
        : themeBtn.dataset.labelDark || "โหมดมืด";
      themeIcon.querySelector("use").setAttribute("href", dark ? "#i-sun" : "#i-moon");
    };
    applyThemeUi();
    themeBtn.addEventListener("click", function () {
      var html = document.documentElement;
      var toLight = html.getAttribute("data-theme") === "dark";
      html.setAttribute("data-theme", toLight ? "light" : "dark");
      try {
        localStorage.setItem("axis-theme", toLight ? "light" : "dark");
      } catch (error) {
        /* storage disabled */
      }
      applyThemeUi();
    });
  }

  // ---- theme choice on Settings (light / dark / system) ------------------
  var themeChoiceBtns = document.querySelectorAll("[data-theme-choice]");
  if (themeChoiceBtns.length) {
    var storedThemeChoice = function () {
      try {
        var value = localStorage.getItem("axis-theme");
        return value === "dark" || value === "system" ? value : "light";
      } catch (error) {
        return "light";
      }
    };
    var syncThemeChoiceUi = function () {
      var choice = storedThemeChoice();
      themeChoiceBtns.forEach(function (btn) {
        btn.setAttribute(
          "aria-pressed",
          String(btn.getAttribute("data-theme-choice") === choice)
        );
      });
    };
    var applyThemeChoice = function (choice) {
      var dark =
        choice === "dark" ||
        (choice === "system" &&
          window.matchMedia("(prefers-color-scheme: dark)").matches);
      document.documentElement.setAttribute(
        "data-theme",
        dark ? "dark" : "light"
      );
      try {
        localStorage.setItem("axis-theme", choice);
      } catch (error) {
        /* storage disabled */
      }
      syncThemeChoiceUi();
    };
    themeChoiceBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        applyThemeChoice(btn.getAttribute("data-theme-choice") || "light");
      });
    });
    syncThemeChoiceUi();
  }
})();

// MCP status pill: a two-way shortcut. Everywhere except the hub it opens the
// hub; on the hub it goes back to the last chat room this tab was in, or Home
// when the tab never opened one. The remembered value is path+search only
// (never a full URL), kept in sessionStorage so it dies with the tab and never
// leaks across tabs, and re-validated on every read so a hand-edited value
// cannot turn the pill into an open redirect or a broken link.
(function () {
  "use strict";

  var LAST_CHAT_KEY = "axis-last-chat";
  var CONVERSATION_ID_RE = /^c-[a-f0-9]{12}$/;
  var LAST_CHAT_RE = /^\/\?c=(c-[a-f0-9]{12})$/;

  function readLastChat() {
    try {
      var value = sessionStorage.getItem(LAST_CHAT_KEY);
      return typeof value === "string" && LAST_CHAT_RE.test(value) ? value : null;
    } catch (error) {
      return null;
    }
  }

  function writeLastChat(value) {
    try {
      sessionStorage.setItem(LAST_CHAT_KEY, value);
    } catch (error) {
      /* storage disabled */
    }
  }

  // Remember the room only from the chat page itself, and only the app's own
  // URL shape: pathname "/" plus a conversation id the server would accept.
  // Other query params (e.g. the one-time panel=result signal) are dropped.
  if (window.location.pathname === "/") {
    try {
      var chatId = new URLSearchParams(window.location.search).get("c") || "";
      if (CONVERSATION_ID_RE.test(chatId)) {
        writeLastChat("/?c=" + chatId);
      }
    } catch (error) {
      /* URL API unavailable */
    }
  }

  var pills = [
    document.getElementById("homeStatusPill"),
    document.querySelector(".mh-status"),
  ].filter(Boolean);
  if (!pills.length) {
    return;
  }

  function setDestination(pill, href, label) {
    pill.setAttribute("href", href);
    pill.setAttribute("title", label);
    var hint = pill.querySelector(".sr-only");
    if (hint) {
      hint.textContent = " · " + label;
    }
  }

  // pathname only, so /modules#tools is the hub too.
  var pillLabels = pills[0].dataset || {};
  if (window.location.pathname === "/modules") {
    var lastChat = readLastChat();
    pills.forEach(function (pill) {
      setDestination(
        pill,
        lastChat || "/",
        lastChat
          ? pillLabels.labelLastChat || "กลับไปแชทล่าสุด"
          : pillLabels.labelHome || "กลับไปหน้าแรก"
      );
    });
    return;
  }

  pills.forEach(function (pill) {
    setDestination(pill, "/modules", pillLabels.labelHub || "ไปหน้า MCP hub");
  });
})();
