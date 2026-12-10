/* MCP Catalog hero — rotates the recommended slides.
   No-JS fallback: every slide stays visible in a stack.
   Pauses on hover/focus and honours prefers-reduced-motion. */
(function () {
  var root = document.querySelector("[data-catalog-hero]");
  if (!root) return;
  var slides = Array.prototype.slice.call(root.querySelectorAll("[data-hero-slide]"));
  if (slides.length < 2) return;
  var dots = Array.prototype.slice.call(root.querySelectorAll("[data-hero-dot]"));
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var current = 0;
  var timer = null;

  root.classList.add("js-enabled");

  function show(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach(function (slide, i) {
      var active = i === current;
      slide.classList.toggle("is-active", active);
      slide.setAttribute("aria-hidden", active ? "false" : "true");
    });
    dots.forEach(function (dot, i) {
      var active = i === current;
      dot.classList.toggle("is-active", active);
      dot.setAttribute("aria-selected", active ? "true" : "false");
    });
  }

  function stop() {
    if (timer !== null) {
      window.clearInterval(timer);
      timer = null;
    }
  }

  function play() {
    stop();
    if (reduceMotion) return;
    timer = window.setInterval(function () {
      show(current + 1);
    }, 5000);
  }

  dots.forEach(function (dot, i) {
    dot.addEventListener("click", function () {
      show(i);
      play();
    });
  });
  root.addEventListener("mouseenter", stop);
  root.addEventListener("mouseleave", play);
  root.addEventListener("focusin", stop);
  root.addEventListener("focusout", play);
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) stop();
    else play();
  });

  show(0);
  play();
})();
