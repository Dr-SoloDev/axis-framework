
  const tabs = [...document.querySelectorAll('.rp-tab')];
  function activateTab(tab) {
    tabs.forEach((t) => {
      const on = t === tab;
      t.classList.toggle('active', on);
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
    });
    document.querySelectorAll('.rp-view').forEach(v => v.classList.toggle('active', v.dataset.view === tab.dataset.tab));
    if (tab.dataset.tab === 'terminal') loadTerminal();
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => activateTab(tab));
    tab.addEventListener('keydown', (e) => {
      if (!['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) return;
      e.preventDefault();
      let next;
      if (e.key === 'Home') next = tabs[0];
      else if (e.key === 'End') next = tabs[tabs.length - 1];
      else next = tabs[(index + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length];
      next.focus();
      activateTab(next);
    });
  });

  document.querySelectorAll('.nav-item').forEach((item) => {
    item.addEventListener('click', () => {
      document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
      item.classList.add('active');
      if (window.matchMedia('(max-width: 720px)').matches) {
        document.getElementById('app')?.classList.remove('sb-open');
      }
    });
  });

  // Home composer: submit the brief to the existing CEO chat route.
  const composer = document.getElementById('homeComposer');
  const brief = document.getElementById('brief');
  brief?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      composer?.requestSubmit();
    }
  });
  document.querySelectorAll('.suggestion').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!brief) return;
      brief.value = btn.dataset.fill || btn.textContent.trim();
      brief.focus();
    });
  });


  // ---------- Phase 3: read-only terminal status ----------
  async function loadTerminal() {
    const out = document.getElementById('terminalOutput');
    if (!out) return;
    try {
      const res = await fetch('/api/home/terminal', { headers: { Accept: 'application/json' } });
      if (!res.ok) throw new Error('http');
      const data = await res.json();
      out.textContent = '';
      (data.lines || []).forEach((line) => {
        const row = document.createElement('div');
        row.className = 'line-' + (line.kind || 'info');
        row.textContent = line.text || '';
        out.appendChild(row);
      });
    } catch (e) {
      out.textContent = 'โหลดสถานะไม่ได้ — ลองรีเฟรช';
    }
  }
  document.getElementById('termRefresh')?.addEventListener('click', loadTerminal);

  // ---------- Phase 3: local page launcher (no iframe until CSP review) ----------
  const browserPath = document.getElementById('browserPath');
  const browserOpen = document.getElementById('browserOpen');
  function openLocalPage() {
    if (!browserPath) return;
    const raw = browserPath.value.trim();
    try {
      const url = new URL(raw, window.location.origin);
      if (url.origin !== window.location.origin) throw new Error('external');
      const target = url.pathname + url.search + url.hash;
      window.open(target, '_blank', 'noopener');
    } catch (e) {
      browserPath.setCustomValidity('เปิดได้เฉพาะหน้าในเครื่องนี้');
      browserPath.reportValidity();
      window.setTimeout(() => browserPath.setCustomValidity(''), 1800);
    }
  }
  browserOpen?.addEventListener('click', openLocalPage);
  browserPath?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); openLocalPage(); }
    if (e.key === 'Escape') browserPath.setCustomValidity('');
  });
  browserPath?.addEventListener('input', () => browserPath.setCustomValidity(''));

  // ---------- Phase 3: live status refresh ----------
  function setInspect(key, value, tone) {
    const row = document.querySelector('[data-inspect="' + key + '"]');
    if (!row) return;
    const dot = row.querySelector('.dot-ok, .dot-warn, .dot-bad');
    if (dot) dot.className = 'dot-' + tone;
    const target = row.querySelector('b');
    if (target) target.textContent = value;
  }

  let refreshing = false;
  async function refreshHome() {
    if (document.hidden || refreshing) return;
    refreshing = true;
    try {
      const res = await fetch('/api/home/summary', { headers: { Accept: 'application/json' } });
      if (!res.ok) return;
      const data = await res.json();
      const pill = document.getElementById('homeStatusPill');
      const label = document.getElementById('homeStatusLabel');
      if (pill) pill.className = 'status-pill status-pill--' + data.status_tone;
      if (label) label.textContent = data.status_label;

      const summary = document.querySelector('[data-card="mcp"] .summary-value');
      if (summary) summary.textContent = data.mcp.count;

      setInspect('registry', data.registry_ok ? 'valid' : 'invalid', data.registry_ok ? 'ok' : 'bad');
      setInspect('modules', String(data.counts.total), 'ok');
      setInspect('connected', String(data.counts.connected), data.counts.connected ? 'ok' : 'warn');
      setInspect('errors', String(data.counts.error), data.counts.error ? 'bad' : 'ok');
      setInspect('provider', data.provider_state, data.provider_state === 'configured' ? 'ok' : 'warn');
      setInspect('tasks', String(data.task_count), 'ok');
    } catch (e) {
      // Keep the last rendered state; this is a local status widget.
    } finally {
      refreshing = false;
    }
  }
  // M2.3: composer autosize 1–5 lines (spec §2). No inline handlers.
  if (brief) {
    const lineHeight = parseFloat(getComputedStyle(brief).lineHeight) || 21;
    const maxHeight = lineHeight * 5;
    const autosizeBrief = () => {
      brief.style.height = 'auto';
      brief.style.height = Math.min(brief.scrollHeight, maxHeight) + 'px';
    };
    brief.addEventListener('input', autosizeBrief);
    autosizeBrief();
  }

  // Chat thread: a long thread opens on its latest message, once, at load.
  // #threadTurns is the thread's own scroller (the page does not scroll in
  // thread mode), so set its scroll position directly in the first frame
  // after layout — no animated travel through the history. Short threads
  // (no overflow) keep the default top position. This is load-only: the
  // summary refresh below must never pull a reader back to the bottom.
  const threadTurns = document.getElementById('threadTurns');
  if (threadTurns) {
    window.requestAnimationFrame(() => {
      if (threadTurns.scrollHeight > threadTurns.clientHeight) {
        threadTurns.scrollTop = threadTurns.scrollHeight;
      }
    });
  }

  // Scroll-to-latest button (thread pages only): appears above the composer
  // only while the reader has scrolled away from the bottom, and hides again
  // at the bottom. Clicking is the only way back down — nothing here pulls
  // the reader down automatically while they read history (the load-only
  // positioning above is the single exception). Reduced-motion users get an
  // instant jump instead of a smooth scroll.
  const scrollLatestBtn = document.getElementById('scrollLatestBtn');
  if (threadTurns && scrollLatestBtn) {
    const BOTTOM_THRESHOLD_PX = 48;
    const syncScrollLatestBtn = () => {
      const distanceFromBottom =
        threadTurns.scrollHeight - threadTurns.scrollTop - threadTurns.clientHeight;
      scrollLatestBtn.hidden =
        distanceFromBottom <= BOTTOM_THRESHOLD_PX ||
        threadTurns.scrollHeight <= threadTurns.clientHeight;
    };
    threadTurns.addEventListener('scroll', syncScrollLatestBtn, { passive: true });
    window.addEventListener('resize', syncScrollLatestBtn);
    syncScrollLatestBtn();
    scrollLatestBtn.addEventListener('click', () => {
      const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      threadTurns.scrollTo({
        top: threadTurns.scrollHeight,
        behavior: reduceMotion ? 'auto' : 'smooth',
      });
    });
  }

  // Whole chat frame wheel: wheel events only moved the thread when the
  // pointer was directly over #threadTurns, because the head and the
  // composer zone are not scrollers and every ancestor above them is
  // overflow:hidden, so a wheel there had nowhere to go. Forward vertical
  // wheel events from anywhere inside the chat frame — the thread page
  // section that owns the thread, below the topbar and outside the
  // sidebar — to #threadTurns, so the messages move under the pointer
  // wherever in the frame it rests. Inner scrollers keep priority (below),
  // and the programmatic move fires the same scroll event the direct
  // scroller produces, so the scroll-to-latest button stays in sync.
  const threadFrame =
    threadTurns?.closest('.chat-thread') || threadTurns?.closest('.thread');
  if (threadTurns && threadFrame) {
    const canScrollInDirection = (el, delta) => {
      const maxScrollTop = el.scrollHeight - el.clientHeight;
      if (maxScrollTop <= 0) return false;
      return delta > 0 ? el.scrollTop < maxScrollTop : el.scrollTop > 0;
    };
    // Nearest inner scroller between the pointer target and the frame
    // that can still move in the wheel direction: a textarea / input /
    // select, the args form's own overflow area, or any other element
    // that scrolls itself. While such an element can move, it wins and
    // the thread must not be dragged along with it.
    const innerScrollerFrom = (target, delta) => {
      let el = target;
      while (el && el !== threadFrame && el !== threadTurns) {
        const isFormControl = el.matches?.('textarea, input, select');
        // Only a real scroll container counts: content merely
        // overflowing a visible-overflow ancestor must not block the
        // forward to the thread.
        const overflowY = getComputedStyle(el).overflowY;
        const scrollsItself = overflowY === 'auto' || overflowY === 'scroll';
        if (
          (isFormControl || scrollsItself) &&
          canScrollInDirection(el, delta)
        ) {
          return el;
        }
        el = el.parentElement;
      }
      return null;
    };
    threadFrame.addEventListener('wheel', (event) => {
      if (event.defaultPrevented || !event.deltaY || event.ctrlKey) return;
      // A mainly-horizontal wheel is not a vertical scroll command.
      if (Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
      const target = event.target instanceof Element ? event.target : null;
      if (!target) return;
      // Over the message list itself the native scroll already does
      // the right thing (and feeds the scroll-to-latest button).
      if (target.closest('#threadTurns')) return;

      // Normalise delta units: 0 = pixels, 1 = lines, 2 = pages.
      let deltaY = event.deltaY;
      if (event.deltaMode === 1) deltaY *= 24;
      else if (event.deltaMode === 2) deltaY *= threadTurns.clientHeight;

      if (innerScrollerFrom(target, deltaY)) return;

      const maxScrollTop = threadTurns.scrollHeight - threadTurns.clientHeight;
      if (maxScrollTop <= 0) return;
      if (deltaY > 0 && threadTurns.scrollTop >= maxScrollTop) return;
      if (deltaY < 0 && threadTurns.scrollTop <= 0) return;

      // Only now, when the thread itself will actually move, take
      // over the wheel — inner scrollers had their turn first, and
      // at the thread's own edges nothing chains outwards.
      event.preventDefault();
      threadTurns.scrollBy({ top: deltaY, behavior: 'auto' });
    }, { passive: false });
  }

  window.setInterval(refreshHome, 10000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshHome(); });
