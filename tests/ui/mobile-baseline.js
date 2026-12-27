// B3-วัด (Mobile-A PWA D1 §8) — baseline measurement harness.
// วัดด้วย Playwright bounding-box: (a) tap target <44px, (b) horizontal scroll,
// (c) keyboard/composer attributes + focus visibility. ไม่แก้โค้ดแอปใด ๆ
// รัน: node tests/ui/mobile-baseline.js (spawn fixture server บน :8000 เอง)
// ออก: bus/evidence/mobile-a/b3-baseline.json + .md (ตารางสรุป)

const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const { chromium } = require(path.join(__dirname, 'node_modules', 'playwright'));

const ROOT = path.resolve(__dirname, '..', '..');
const BASE = 'http://127.0.0.1:8000';
const DATA_DIR = '/tmp/opencode/mobile-a-fixture-data';
const OUT_DIR = path.join(ROOT, 'bus', 'evidence', 'mobile-a');
const VIEWPORTS = [
  { width: 320, height: 568 },
  { width: 360, height: 740 },
  { width: 390, height: 844 },
  { width: 412, height: 915 },
  { width: 768, height: 1024 },
  { width: 1280, height: 800 },
];
const PAGES = [
  { name: 'home', path: '/' },
  { name: 'chat', path: '/?c=c-111111111111' },
  { name: 'modules', path: '/modules' },
  { name: 'catalog', path: '/catalog' },
  { name: 'tasks', path: '/tasks' },
  { name: 'automations', path: '/automations' },
  { name: 'live', path: '/live' },
  { name: 'settings', path: '/settings' },
  { name: 'settings/provider', path: '/settings/provider' },
];

const MEASURE_JS = () => {
  const vw = window.innerWidth;
  const de = document.documentElement;
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden';
  };
  const label = (el) =>
    (el.getAttribute('aria-label') || el.title || (el.innerText || el.value || '').trim().slice(0, 40)) ;
  const describe = (el) => ({
    tag: el.tagName.toLowerCase(),
    cls: (el.getAttribute('class') || '').slice(0, 60),
    id: el.id || '',
    text: label(el),
    role: el.getAttribute('role') || '',
  });
  // (a) tap targets <44
  const sel = 'a, button, input, select, textarea, [role="button"], [role="switch"], [role="tab"]';
  const small = [];
  let totalInteractive = 0;
  document.querySelectorAll(sel).forEach((el) => {
    if (!visible(el)) return;
    if (el.disabled) return;
    totalInteractive++;
    const r = el.getBoundingClientRect();
    if (r.width < 44 || r.height < 44) small.push({ ...describe(el), w: +r.width.toFixed(1), h: +r.height.toFixed(1) });
  });
  // (b) h-scroll offenders (ชิ้นที่ล้นขวาสุด 5 อัน)
  const offenders = [];
  document.querySelectorAll('body *').forEach((el) => {
    if (!visible(el)) return;
    const r = el.getBoundingClientRect();
    if (r.right > vw + 1 && r.width > 0) offenders.push({ ...describe(el), right: Math.round(r.right), w: Math.round(r.width) });
  });
  offenders.sort((a, b) => b.right - a.right);
  // (c) keyboard/composer
  const brief = document.querySelector('#brief');
  const composer = document.querySelector('.composer, #homeComposer');
  let kb = null;
  if (brief) {
    kb = {
      enterkeyhint: brief.getAttribute('enterkeyhint'),
      autofocus: brief.hasAttribute('autofocus'),
      hasVisualViewport: !!window.visualViewport,
      vvHeight: window.visualViewport ? Math.round(window.visualViewport.height) : null,
      metaViewport: document.querySelector('meta[name="viewport"]')?.content || null,
    };
  }
  // จุดต้องสงสัยที่ D1 ชี้ (mobile.css:184, home.css:764-791) — วัด render จริงรายตัว
  const suspects = {};
  for (const [name, sel2] of Object.entries({
    mhPanel: '.mh-panel', modelChip: '.model-chip', sendBtn: '.send-btn',
    suggestionFirst: '.suggestion', brief: '#brief', mobileTabFirst: '.mobile-tab',
  })) {
    const el = document.querySelector(sel2);
    if (!el || !visible(el)) { suspects[name] = null; continue; }
    const r = el.getBoundingClientRect();
    suspects[name] = { w: +r.width.toFixed(1), h: +r.height.toFixed(1), count: document.querySelectorAll(sel2).length };
  }
  return {
    suspects,
    innerWidth: vw, innerHeight: window.innerHeight,
    scrollWidth: de.scrollWidth, clientWidth: de.clientWidth,
    bodyScrollWidth: document.body ? document.body.scrollWidth : null,
    hOverflow: Math.max(0, de.scrollWidth - de.clientWidth),
    totalInteractive, small, offenders: offenders.slice(0, 5),
    keyboard: kb,
    composerPresent: !!composer,
  };
};

async function waitHealth(proc, ms = 30000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    try {
      const r = await fetch(BASE + '/healthz');
      if (r.ok) return true;
    } catch { /* retry */ }
    if (proc.exitCode !== null) return false;
    await new Promise((s) => setTimeout(s, 500));
  }
  return false;
}

(async () => {
  fs.rmSync(DATA_DIR, { recursive: true, force: true });
  fs.cpSync(path.join(ROOT, 'tests/ui/fixtures/data'), DATA_DIR, { recursive: true });
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const env = { ...process.env, SOLOCORP_DATA_DIR: DATA_DIR, MAXPLUS_FREE_CREDITS_API_KEY: '', PYTHONPATH: '.' };
  const proc = spawn('.venv/bin/python', ['-m', 'solocorp_app', '--port', '8000'], { cwd: ROOT, env, stdio: ['ignore', 'pipe', 'pipe'] });
  let serverLog = '';
  proc.stdout.on('data', (d) => { serverLog += d; });
  proc.stderr.on('data', (d) => { serverLog += d; });
  const results = { startedAt: new Date().toISOString(), base: BASE, dataDir: DATA_DIR, pages: {}, errors: [] };
  let exitCode = 0;
  try {
    if (!(await waitHealth(proc))) throw new Error('fixture server did not become healthy: ' + serverLog.slice(-500));
    const browser = await chromium.launch();
    const ctx0 = await browser.newContext({ viewport: VIEWPORTS[5] });
    const p0 = await ctx0.newPage();
    await p0.addInitScript(() => { try { localStorage.setItem('axis-onboarding-done', '1'); } catch {} });
    await p0.goto(BASE + '/catalog', { waitUntil: 'networkidle' });
    const detailHref = await p0.evaluate(() => {
      const a = [...document.querySelectorAll('a[href^="/catalog/"]')][0];
      return a ? a.getAttribute('href') : null;
    });
    await ctx0.close();
    const pages = [...PAGES];
    if (detailHref) pages.push({ name: 'catalog-detail', path: detailHref });
    results.catalogDetailPath = detailHref;
    for (const vp of VIEWPORTS) {
      const key = `${vp.width}x${vp.height}`;
      results.pages[key] = {};
      const ctx = await browser.newContext({ viewport: vp });
      const page = await ctx.newPage();
      await page.addInitScript(() => { try { localStorage.setItem('axis-onboarding-done', '1'); } catch {} });
      for (const pg of pages) {
        try {
          const resp = await page.goto(BASE + pg.path, { waitUntil: 'networkidle', timeout: 20000 });
          const m = await page.evaluate(MEASURE_JS);
          // keyboard focus test: ตัววัดเดิม (c) — focus #brief แล้วเช็คว่าอยู่ในจอ
          let focusInfo = null;
          if (m.composerPresent) {
            focusInfo = await page.evaluate(() => {
              const b = document.querySelector('#brief');
              if (!b) return null;
              const before = window.scrollY;
              b.focus();
              const r = b.getBoundingClientRect();
              return {
                activeIsBrief: document.activeElement === b,
                briefRect: { top: Math.round(r.top), bottom: Math.round(r.bottom), height: Math.round(r.height) },
                inViewport: r.bottom <= window.innerHeight && r.top >= 0,
                scrollYBefore: before, scrollYAfter: window.scrollY,
                vvHeight: window.visualViewport ? Math.round(window.visualViewport.height) : null,
                innerHeight: window.innerHeight,
              };
            });
          }
          results.pages[key][pg.name] = { path: pg.path, httpStatus: resp ? resp.status() : null, ...m, focus: focusInfo };
        } catch (e) {
          results.pages[key][pg.name] = { path: pg.path, error: String(e).split('\n')[0] };
          results.errors.push(`${key} ${pg.path}: ${e}`);
        }
      }
      await ctx.close();
    }
    await browser.close();
  } catch (e) {
    results.errors.push(String(e));
    exitCode = 1;
  } finally {
    proc.kill('SIGTERM');
  }
  results.finishedAt = new Date().toISOString();
  results.serverLogTail = serverLog.slice(-1000);
  const sum = [];
  for (const [vp, pages] of Object.entries(results.pages)) {
    for (const [name, r] of Object.entries(pages)) {
      sum.push({ vp, page: name, status: r.httpStatus ?? r.error, hOverflow: r.hOverflow ?? null, smallCount: r.small ? r.small.length : null, totalInteractive: r.totalInteractive ?? null });
    }
  }
  results.summary = sum;
  fs.writeFileSync(path.join(OUT_DIR, 'b3-baseline.json'), JSON.stringify(results, null, 2));
  // สร้างตาราง MD อัตโนมัติจากตัวเลขจริง (ลด transcription error)
  const lines = [];
  lines.push('# B3-วัด Baseline — Mobile-A PWA (D1 §8)', '');
  lines.push(`- สร้าง: ${results.finishedAt} · base: ${BASE} (fixture: tests/ui/fixtures/data → ${DATA_DIR})`);
  lines.push(`- catalog detail ที่พบจากลิงก์จริง: ${results.catalogDetailPath || '(ไม่พบ)'}`);
  lines.push(`- errors: ${results.errors.length ? results.errors.join(' ;; ') : 'none'}`, '');
  lines.push('## (a)+(b) สรุปต่อ viewport × หน้า: hOverflow(px) / tap<44 (นับจาก interactive ที่มองเห็นทั้งหมด)', '');
  lines.push('| viewport | ' + PAGES.map((p) => p.name).join(' | ') + (results.catalogDetailPath ? ' | catalog-detail' : '') + ' |');
  lines.push('|:--|' + Array(sum.filter((s) => s.vp === Object.keys(results.pages)[0]).length).fill(':--:').join('|') + '|');
  for (const vp of Object.keys(results.pages)) {
    const cells = Object.entries(results.pages[vp]).map(([n, r]) => r.error ? 'ERR' : `${r.hOverflow}px/${r.small.length}/${r.totalInteractive}`);
    lines.push(`| ${vp} | ${cells.join(' | ')} |`);
  }
  lines.push('', '## รายละเอียด tap<44 แยกหน้า (เฉพาะ viewport แรกของแต่ละหน้า — ดู JSON ฉบับเต็ม)', '');
  for (const pg of [...PAGES.map((p) => p.name), ...(results.catalogDetailPath ? ['catalog-detail'] : [])]) {
    const r = results.pages['320x568'][pg];
    if (!r || !r.small) { lines.push(`### ${pg}: (ไม่มีข้อมูล/ERR)`); continue; }
    lines.push(`### ${pg} @320 — ${r.small.length} จุด (จาก ${r.totalInteractive} interactive)`);
    const groups = {};
    for (const s of r.small) { const k = `${s.tag}.${s.cls} "${s.text}" ${s.w}x${s.h}`; groups[k] = (groups[k] || 0) + 1; }
    for (const [k, c] of Object.entries(groups)) lines.push(`- ${k} ×${c}`);
    lines.push('');
  }
  lines.push('## (c) Keyboard/composer (หน้า home เท่านั้นที่มี #brief)', '');
  for (const vp of Object.keys(results.pages)) {
    const r = results.pages[vp]['home'];
    if (r && r.keyboard) lines.push(`- ${vp}: ${JSON.stringify(r.keyboard)} focus=${JSON.stringify(r.focus)}`);
  }
  lines.push('', '## h-scroll offenders @320 (5 อันดับต่อหน้า)', '');
  for (const [n, r] of Object.entries(results.pages['320x568'])) {
    if (r.offenders && r.offenders.length) lines.push(`- ${n}: ` + r.offenders.map((o) => `${o.tag}.${o.cls} right=${o.right}`).join('; '));
  }
  fs.writeFileSync(path.join(OUT_DIR, 'b3-baseline.md'), lines.join('\n') + '\n');
  console.log(JSON.stringify({ exitCode, summary: sum, errors: results.errors }, null, 2));
  process.exit(exitCode);
})();
