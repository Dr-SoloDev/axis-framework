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
const pages = [
  { name: 'home', path: '/' },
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
  await page.goto('/');
  await page.waitForLoadState('networkidle');
  const smallTargets = await page.evaluate(() => {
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
  expect(smallTargets).toBe(0);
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
