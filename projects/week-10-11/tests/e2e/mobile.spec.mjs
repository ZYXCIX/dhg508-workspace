import { test, expect, devices } from '../../src/node_modules/@playwright/test/index.mjs';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', '.output', 'screenshots', 'week10');
mkdirSync(OUT, { recursive: true });
const prefix = process.env.PROD_URL ? 'prod' : 'local';

test.use({
  viewport: devices['Pixel 7'].viewport,
  userAgent: devices['Pixel 7'].userAgent,
  deviceScaleFactor: devices['Pixel 7'].deviceScaleFactor,
  isMobile: true,
  hasTouch: true,
});

test('移动视口 · 首屏可进入、顶栏不溢出、3D 资源与第一幕操作正常', async ({ page }) => {
  const errors = [];
  const badResponses = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error' && !m.text().includes('503') && !m.text().includes('Service Unavailable')) errors.push(`console: ${m.text()}`);
  });
  page.on('response', (resp) => {
    if (resp.status() >= 400 && !(resp.status() === 503 && resp.url().includes('/api/'))) {
      badResponses.push({ url: resp.url(), status: resp.status() });
    }
  });

  await page.goto('/', { waitUntil: 'domcontentloaded' });
  const enter = page.locator('#btn-enter');
  await expect(enter).toBeVisible({ timeout: 30_000 });
  await page.waitForFunction(() => document.querySelectorAll('#stepper .step').length === 5, null, { timeout: 30_000, polling: 100 });
  const before = await page.evaluate(() => {
    const box = document.getElementById('btn-enter').getBoundingClientRect();
    return {
      fits: box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight,
      noOverflow: document.documentElement.scrollWidth <= innerWidth + 1,
      width: innerWidth,
    };
  });
  expect(before.fits).toBe(true);
  expect(before.noOverflow).toBe(true);
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(OUT, `${prefix}_mobile_01_welcome.png`) });

  await page.click('#btn-enter');
  await page.waitForFunction(() => (document.getElementById('act-title')?.textContent || '').includes('鲁城门'), null, { timeout: 30_000, polling: 100 });
  await page.waitForFunction(() => document.getElementById('loading')?.classList.contains('hidden'), null, { timeout: 30_000, polling: 100 });
  await page.waitForTimeout(900);

  const after = await page.evaluate(() => {
    const reset = document.getElementById('btn-reset').getBoundingClientRect();
    const tally = document.getElementById('tally').getBoundingClientRect();
    const stepper = document.getElementById('stepper');
    return {
      noOverflow: document.documentElement.scrollWidth <= innerWidth + 1,
      topbarFits: reset.right <= innerWidth + 1 && reset.left >= 0 && tally.left >= 0,
      stepperScrollable: stepper.scrollWidth >= stepper.clientWidth,
      labels: document.querySelectorAll('.float-label').length,
    };
  });
  expect(after.noOverflow).toBe(true);
  expect(after.topbarFits).toBe(true);
  expect(after.labels).toBeGreaterThan(0);
  await page.screenshot({ path: path.join(OUT, `${prefix}_mobile_02_gate.png`) });

  await page.click('#tab-act [data-action="pack_item"][data-item="carriage"]');
  await expect(page.locator('#toast')).toContainText('已清点并收入行囊');
  const st = await page.evaluate(async () => (await (await fetch('/api/journey/state')).json()).state);
  expect(st.gate.packed).toContain('carriage');
  expect(st.tally.evidenced).toBe(1);

  expect(badResponses, JSON.stringify(badResponses)).toEqual([]);
  expect(errors, JSON.stringify(errors)).toEqual([]);
});
