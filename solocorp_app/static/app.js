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

  // ---- sidebar collapse (280 ↔ 72) with persistence ---------------------
  var collapseBtn = document.getElementById("collapseBtn");
  var SIDEBAR_KEY = "axis-sidebar";
  try {
    if (localStorage.getItem(SIDEBAR_KEY) === "collapsed") {
      app.classList.add("sb-collapsed");
      if (collapseBtn) collapseBtn.setAttribute("aria-expanded", "false");
    }
  } catch (error) {
    /* storage disabled */
  }

  function setSidebarCollapsed(collapsed) {
    app.classList.toggle("sb-collapsed", collapsed);
    if (collapseBtn) collapseBtn.setAttribute("aria-expanded", String(!collapsed));
    try {
      localStorage.setItem(SIDEBAR_KEY, collapsed ? "collapsed" : "expanded");
    } catch (error) {
      /* storage disabled */
    }
  }

  collapseBtn?.addEventListener("click", function () {
    if (isMobile()) {
      app.classList.remove("sb-open");
      return;
    }
    setSidebarCollapsed(!app.classList.contains("sb-collapsed"));
  });

  var mobileSidebar = document.getElementById("mobileSidebar");
  mobileSidebar?.addEventListener("click", function () {
    if (isMobile()) {
      var open = app.classList.toggle("sb-open");
      if (open) app.classList.remove("sb-collapsed");
    } else {
      setSidebarCollapsed(!app.classList.contains("sb-collapsed"));
    }
  });

  var backdrop = document.getElementById("sbBackdrop");
  backdrop?.addEventListener("click", function () {
    app.classList.remove("sb-open");
  });

  // ---- history search (sidebar exists on every page) --------------------
  var historySearch = document.getElementById("historySearch");
  historySearch?.addEventListener("input", function () {
    var q = historySearch.value.trim().toLowerCase();
    document.querySelectorAll(".history-item").forEach(function (item) {
      item.hidden = Boolean(q) && !item.textContent.toLowerCase().includes(q);
    });
  });

  // ---- right panel toggle (only pages that render a panel) --------------
  var panelButtons = [
    document.getElementById("panelBtn"),
    document.getElementById("panelBtnMobile"),
  ].filter(Boolean);
  function setPanelExpanded(open) {
    panelButtons.forEach(function (btn) {
      btn.setAttribute("aria-expanded", String(open));
    });
  }
  panelButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      app.classList.toggle("rp-closed");
      setPanelExpanded(!app.classList.contains("rp-closed"));
    });
  });

  var mobileMq = window.matchMedia("(max-width: 720px)");
  function closePanelOnMobile(matches) {
    if (!matches || !panelButtons.length) return;
    app.classList.add("rp-closed");
    setPanelExpanded(false);
  }
  closePanelOnMobile(mobileMq.matches);
  mobileMq.addEventListener?.("change", function (event) {
    closePanelOnMobile(event.matches);
  });

  document.getElementById("rpClose")?.addEventListener("click", function () {
    app.classList.add("rp-closed");
    setPanelExpanded(false);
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
    if (savedSidebar) app.style.setProperty("--sidebar-expanded-w", savedSidebar + "px");
    if (savedPanel) app.style.setProperty("--panel-expanded-w", savedPanel + "px");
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
    if (kind === "sidebar" && app.classList.contains("sb-collapsed")) {
      app.classList.remove("sb-collapsed");
      app.style.setProperty("--sidebar-expanded-w", "72px");
      startW = 72;
    }
    var startX = event.clientX;
    app.classList.add("resizing");
    document.body.style.cursor = "col-resize";

    var move = function (e) {
      var dx = e.clientX - startX;
      if (kind === "sidebar") {
        var w = clamp(startW + dx, 220, 420);
        app.style.setProperty("--sidebar-expanded-w", w + "px");
        try { localStorage.setItem("axis.home.sidebarW", String(w)); } catch (err) {}
      } else {
        var pw = clamp(startW - dx, 300, 640);
        app.style.setProperty("--panel-expanded-w", pw + "px");
        try { localStorage.setItem("axis.home.panelW", String(pw)); } catch (err) {}
      }
    };
    var stop = function () {
      app.classList.remove("resizing");
      document.body.style.cursor = "";
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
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
      app.classList.remove("sb-collapsed");
      app.style.setProperty("--sidebar-expanded-w", w + "px");
      try { localStorage.setItem("axis.home.sidebarW", String(w)); } catch (err) {}
    } else {
      var pw = clamp(current - delta, 300, 640);
      app.style.setProperty("--panel-expanded-w", pw + "px");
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
    app.classList.remove("sb-collapsed");
    app.style.setProperty("--sidebar-expanded-w", "280px");
    try { localStorage.removeItem("axis.home.sidebarW"); } catch (err) {}
  });
  rightHandle?.addEventListener("dblclick", function () {
    app.classList.remove("rp-closed");
    app.style.setProperty("--panel-expanded-w", "380px");
    try { localStorage.removeItem("axis.home.panelW"); } catch (err) {}
    setPanelExpanded(true);
  });

  // ---- theme toggle (every page with a sidebar) -------------------------
  var themeBtn = document.getElementById("themeBtn");
  var themeLabel = document.getElementById("themeLabel");
  var themeIcon = document.getElementById("themeIcon");
  if (themeBtn && themeLabel && themeIcon) {
    var applyThemeUi = function () {
      var dark = document.documentElement.getAttribute("data-theme") === "dark";
      themeLabel.textContent = dark ? "โหมดสว่าง" : "โหมดมืด";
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
})();
