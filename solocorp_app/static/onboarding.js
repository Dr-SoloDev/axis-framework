// ── Onboarding Flow (3-step guided setup) ─────────────────
// Stored in localStorage: 'axis-onboarding-done'
// Steps: 1) Welcome, 2) How AXIS works, 3) First task

(function () {
  "use strict";

  var ONBOARDING_KEY = "axis-onboarding-done";
  var ONBOARDING_STEP = "axis-onboarding-step";

  function isDone() {
    try { return localStorage.getItem(ONBOARDING_KEY) === "1"; } catch (e) { return false; }
  }

  function markDone() {
    try { localStorage.setItem(ONBOARDING_KEY, "1"); } catch (e) {}
  }

  function getStep() {
    try { return parseInt(localStorage.getItem(ONBOARDING_STEP) || "0", 10); } catch (e) { return 0; }
  }

  function setStep(n) {
    try { localStorage.setItem(ONBOARDING_STEP, String(n)); } catch (e) {}
  }

  var steps = [
    {
      icon: "👋",
      title: "ยินดีต้อนรับสู่ AXIS",
      desc: "AXIS คือทีม AI ที่ทำงานให้คุณ — พิมพ์สิ่งที่อยากให้ทำ แล้ว AXIS จะจัดการที่เหลือให้",
      cta: "เริ่มต้น",
      skip: "ข้าม",
    },
    {
      icon: "🤖",
      title: "AXIS ทำงานอย่างไร",
      desc: "คุณพิมพ์ brief → CEO (เทอโบ) วิเคราะห์ → มอบหมายให้แผนกที่เหมาะสม (CFO, Legal, Content, etc.) → แผนกทำงาน → คุณได้ผลลัพธ์",
      cta: "เข้าใจแล้ว",
      skip: "ข้าม",
    },
    {
      icon: "🚀",
      title: "ลองใช้เลย",
      desc: "พิมพ์สิ่งที่อยากให้ AXIS ช่วย เช่น \"ช่วยตรวจงบประมาณ Q4\" หรือ \"เขียน brief สำหรับแคมเปญใหม่\"",
      cta: "เริ่มใช้งาน",
      skip: "ภายหลัง",
    },
  ];

  function createOverlay(stepIndex) {
    var step = steps[stepIndex];
    var total = steps.length;

    var overlay = document.createElement("div");
    overlay.className = "onboarding-overlay";
    overlay.id = "onboardingOverlay";

    var card = document.createElement("div");
    card.className = "onboarding-card";

    // Step indicator
    var indicator = document.createElement("div");
    indicator.className = "step-indicator";
    for (var i = 0; i < total; i++) {
      var dot = document.createElement("div");
      dot.className = "step-dot";
      if (i < stepIndex) dot.classList.add("done");
      if (i === stepIndex) dot.classList.add("active");
      indicator.appendChild(dot);
    }

    // Icon
    var icon = document.createElement("div");
    icon.className = "step-icon";
    icon.textContent = step.icon;

    // Title
    var title = document.createElement("h2");
    title.textContent = step.title;

    // Description
    var desc = document.createElement("p");
    desc.textContent = step.desc;

    // Actions
    var actions = document.createElement("div");
    actions.className = "actions";

    var ctaBtn = document.createElement("button");
    ctaBtn.className = "btn btn-primary";
    ctaBtn.textContent = step.cta;
    ctaBtn.addEventListener("click", function () {
      if (stepIndex < total - 1) {
        setStep(stepIndex + 1);
        showStep(stepIndex + 1);
      } else {
        markDone();
        removeOverlay();
        // Focus on composer
        var composer = document.querySelector("textarea, input[type=text]");
        if (composer) composer.focus();
      }
    });

    var skipBtn = document.createElement("button");
    skipBtn.className = "btn btn-ghost";
    skipBtn.textContent = step.skip;
    skipBtn.addEventListener("click", function () {
      markDone();
      removeOverlay();
    });

    actions.appendChild(ctaBtn);
    actions.appendChild(skipBtn);

    card.appendChild(indicator);
    card.appendChild(icon);
    card.appendChild(title);
    card.appendChild(desc);
    card.appendChild(actions);
    overlay.appendChild(card);

    return overlay;
  }

  function showStep(index) {
    removeOverlay();
    if (index >= steps.length) {
      markDone();
      return;
    }
    var overlay = createOverlay(index);
    document.body.appendChild(overlay);
    setStep(index);
  }

  function removeOverlay() {
    var existing = document.getElementById("onboardingOverlay");
    if (existing) existing.remove();
  }

  function init() {
    if (isDone()) return;
    var step = getStep();
    // Small delay to let page render first
    setTimeout(function () {
      showStep(step);
    }, 500);
  }

  // Expose for manual trigger
  window.AxisOnboarding = {
    start: function () { showStep(0); },
    reset: function () { localStorage.removeItem(ONBOARDING_KEY); localStorage.removeItem(ONBOARDING_STEP); },
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
