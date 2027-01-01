/* AXIS mobile viewport (B5 fix): keep the composer above the soft keyboard. */
(function () {
  "use strict";
  var root = document.documentElement;
  function keyboardInset(vv) {
    if (vv) {
      var offset = (window.innerHeight - vv.height - (vv.offsetTop || 0));
      return offset > 0 ? offset : 0;
    }
    var h = window.innerHeight;
    if (!window.__solocorpBaselineH || h > window.__solocorpBaselineH) {
      window.__solocorpBaselineH = h;
    }
    var diff = window.__solocorpBaselineH - h;
    return diff > 80 ? diff : 0;
  }
  function update() {
    var vv = window.visualViewport;
    var height = vv ? vv.height : window.innerHeight;
    var inset = keyboardInset(vv);
    root.style.setProperty("--solocorp-vv-height", Math.round(height) + "px");
    root.style.setProperty("--solocorp-kb-inset", Math.round(inset) + "px");
    if (inset > 0) root.classList.add("kb-open");
    else root.classList.remove("kb-open");
  }
  function bind() {
    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", update);
      window.visualViewport.addEventListener("scroll", update);
    } else {
      window.addEventListener("resize", update);
    }
    window.addEventListener("orientationchange", function () {
      window.__solocorpBaselineH = 0;
      setTimeout(update, 150);
    });
  }
  function focusHandler(e) {
    var t = e.target;
    if (!t || !(t.tagName === "TEXTAREA" || t.tagName === "INPUT" || t.isContentEditable)) return;
    setTimeout(function () {
      try { t.scrollIntoView({ block: "nearest", behavior: "smooth" }); } catch (err) { try { t.scrollIntoView(); } catch (e2) {} }
      update();
    }, 120);
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      bind(); update();
      document.addEventListener("focusin", focusHandler);
    });
  } else {
    bind(); update();
    document.addEventListener("focusin", focusHandler);
  }
  window.addEventListener("resize", update);
})();