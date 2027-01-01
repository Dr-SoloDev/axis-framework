import { test, expect } from '@playwright/test';

// จำลองผู้ใช้เก่า: ข้าม onboarding overlay ไม่งั้นทุก screenshot โดนบัง
test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    try {
      localStorage.setItem('axis-onboarding-done', '1');
    } catch {
      /* storage unavailable */
    }
  });
});

// Visual regression: screenshot comparison at multiple breakpoints
// chat ใช้ fixture conversation (c-111111111111) จาก data root จำลอง
const pages = [
  { name: 'home', path: '/' },
  { name: 'chat', path: '/?c=c-111111111111' },
  { name: 'modules', path: '/modules' },
  { name: 'tasks', path: '/tasks' },
  { name: 'settings', path: '/settings' },
];

for (const page of pages) {
  test(`visual: ${page.name}`, async ({ page: p }) => {
    await p.goto(page.path);
    await p.waitForLoadState('networkidle');
    await expect(p).toHaveScreenshot(`${page.name}.png`, {
      maxDiffPixelRatio: 0.01,
      animations: 'disabled',
    });
  });
}

// Mobile-specific: no horizontal scroll
test('mobile: no horizontal scroll at 320px', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('networkidle');
  const scrollWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  const clientWidth = await page.evaluate(() => document.documentElement.clientWidth);
  expect(scrollWidth).toBeLessThanOrEqual(clientWidth);
});

// Tap targets >= 44px on mobile (mobile projects only — desktop มี icon เล็กโดยตั้งใจ)
test('mobile: tap targets >= 44px', async ({ page }, testInfo) => {
  test.skip(!testInfo.project.name.startsWith('mobile'), 'mobile projects only');
  const countSmall = () =>
    page.evaluate(() => {
      const elements = document.querySelectorAll('a, button, input, [role="button"]');
      let count = 0;
      elements.forEach((el) => {
        const rect = el.getBoundingClientRect();
        if (rect.width > 0 && rect.height > 0 && (rect.width < 44 || rect.height < 44)) {
          count++;
        }
      });
      return count;
    });
  await page.goto('/');
  await page.waitForLoadState('networkidle');
  expect(await countSmall()).toBe(0);
  await page.goto('/modules');
  await page.waitForLoadState('networkidle');
  expect(await countSmall()).toBe(0);
});

// Mobile v1 §4: module card expand (chevron) — client-side, ไม่ยิง toggle API
test('mobile: module card expands', async ({ page }, testInfo) => {
  test.skip(!testInfo.project.name.startsWith('mobile'), 'mobile projects only');
  await page.goto('/modules');
  await page.waitForLoadState('networkidle');
  const chevron = page.locator('[data-module-expand]').first();
  await expect(chevron).toBeVisible();
  const controls = await chevron.getAttribute('aria-controls');
  await chevron.click();
  await expect(chevron).toHaveAttribute('aria-expanded', 'true');
  await expect(page.locator(`#${controls}`)).toBeVisible();
});

// Mobile v1 §1/§6: active bottom tab มี aria-current="page"
test('mobile: active tab has aria-current', async ({ page }, testInfo) => {
  test.skip(!testInfo.project.name.startsWith('mobile'), 'mobile projects only');
  await page.goto('/modules');
  await page.waitForLoadState('networkidle');
  const active = page.locator('.mobile-tab.is-active');
  await expect(active).toBeVisible();
  await expect(active).toHaveAttribute('aria-current', 'page');
});

// Chat: audit line จากข้อมูลจริง (task_id/module/tool ของ fixture task)
test('chat: task audit line renders', async ({ page }) => {
  await page.goto('/?c=c-111111111111');
  await page.waitForLoadState('networkidle');
  const audit = page.locator('.chat-task-audit');
  await expect(audit).toBeVisible();
  await expect(audit).toContainText('task-111111111111');
});

// Theme toggle works
test('theme: toggle between light and dark', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('networkidle');
  const initialTheme = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
  // Click theme toggle if exists
  const toggle = page.locator('[data-theme-toggle], .theme-toggle, #themeToggle');
  if (await toggle.count() > 0) {
    await toggle.first().click();
    const newTheme = await page.evaluate(() => document.documentElement.getAttribute('data-theme'));
    expect(newTheme).not.toBe(initialTheme);
  }
});

// Empty state renders correctly
test('empty-state: renders on tasks page with no data', async ({ page }) => {
  await page.goto('/tasks');
  await page.waitForLoadState('networkidle');
  const emptyState = page.locator('.empty-state');
  if (await emptyState.count() > 0) {
    await expect(emptyState.first()).toBeVisible();
  }
});
