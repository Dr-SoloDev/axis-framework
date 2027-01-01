import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './specs',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://127.0.0.1:8000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  // หมายเหตุ: mobile/tablet ใช้ Chromium (browserName ทับ device) เพราะ
  // WebKit ของ Playwright ต้องใช้ system deps ที่ติดตั้งแบบไม่ sudo ไม่ได้
  // บนเครื่องนี้ — viewport ยังคง 320/390/768 ตามเดิม
  projects: [
    {
      name: 'mobile-320',
      use: { ...devices['iPhone SE'], browserName: 'chromium', viewport: { width: 320, height: 568 } },
    },
    {
      name: 'mobile-390',
      use: { ...devices['iPhone 14'], browserName: 'chromium', viewport: { width: 390, height: 844 } },
    },
    {
      name: 'tablet-768',
      use: { ...devices['iPad Mini'], browserName: 'chromium', viewport: { width: 768, height: 1024 } },
    },
    {
      name: 'desktop-1280',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } },
    },
    {
      name: 'desktop-1600',
      use: { ...devices['Desktop Chrome'], viewport: { width: 1600, height: 900 } },
    },
  ],
  webServer: {
    // Playwright spawns via /bin/sh — `source` ไม่ทำงาน ใช้ venv python ตรง ๆ
    // Fixture: copy data root ไป temp ทุกครั้งที่ start — แอปเขียน state/
    // index กลับลง data dir ระหว่างรัน ถ้าชี้ตรง fixture จริง baseline จะ drift
    command:
      'rm -rf /tmp/opencode/ui-fixture-data && cp -r tests/ui/fixtures/data /tmp/opencode/ui-fixture-data && ' +
      'SOLOCORP_DATA_DIR=/tmp/opencode/ui-fixture-data MAXPLUS_FREE_CREDITS_API_KEY= .venv/bin/python -m solocorp_app --port 8000',
    cwd: '/data/projects/Lab-solocorp-os2.4',
    url: 'http://127.0.0.1:8000',
    reuseExistingServer: !process.env.CI,
    timeout: 60000,
  },
});
