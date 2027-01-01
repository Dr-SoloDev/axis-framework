// axe-core accessibility audit for SoloCorp App
// Run: node axe-audit.js (requires @axe-core/playwright)

const { chromium } = require('playwright');
const { AxeBuilder } = require('@axe-core/playwright');

const pages = ['/', '/modules', '/tasks', '/settings'];
const viewports = [
  { width: 320, height: 568, name: 'mobile' },
  { width: 768, height: 1024, name: 'tablet' },
  { width: 1280, height: 800, name: 'desktop' },
];

(async () => {
  const browser = await chromium.launch();
  let totalViolations = 0;

  for (const viewport of viewports) {
    const context = await browser.newContext({ viewport });
    const page = await context.newPage();

    for (const path of pages) {
      await page.goto(`http://127.0.0.1:8000${path}`);
      await page.waitForLoadState('networkidle');

      const results = await new AxeBuilder({ page })
        .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
        .analyze();

      const violations = results.violations;
      totalViolations += violations.length;

      console.log(`\n[${viewport.name}] ${path}: ${violations.length} violations`);
      for (const v of violations) {
        console.log(`  - ${v.id}: ${v.description} (${v.nodes.length} nodes)`);
        console.log(`    Impact: ${v.impact}`);
      }
    }

    await context.close();
  }

  await browser.close();
  console.log(`\n=== Total violations: ${totalViolations} ===`);
  process.exit(totalViolations > 0 ? 1 : 0);
})();
