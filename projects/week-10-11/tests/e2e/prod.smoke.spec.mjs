import { test, expect } from '../../src/node_modules/@playwright/test/index.mjs';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', '.output', 'screenshots', 'week10');
mkdirSync(OUT, { recursive: true });

test('线上冒烟 · 首屏、3D、第一幕装车与 BYOK 玩家 Key 输入提示', async ({ page }) => {
  test.skip(!process.env.PROD_URL, 'Set PROD_URL to run the production smoke test');
  const errors = [];
  const badResponses = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(`console: ${m.text()}`);
  });
  page.on('response', (resp) => {
    if (resp.status() >= 400) badResponses.push({ url: resp.url(), status: resp.status() });
  });

  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await expect(page.locator('#btn-enter')).toBeVisible({ timeout: 30_000 });
  const about = page.locator('#page-about');
  await expect(about).toBeVisible();
  await expect(about).toContainText('关于本作');
  await expect(about).toContainText('AI 工具');
  expect(await page.locator('pre').count()).toBe(0);
  expect((await page.locator('body').innerText())).not.toMatch(/TODO|FIXME/i);
  await page.waitForFunction(() => document.querySelectorAll('#stepper .step').length === 5, null, { timeout: 30_000, polling: 100 });
  await page.waitForTimeout(1800);
  await page.screenshot({ path: path.join(OUT, 'prod_01_welcome.png') });
  await page.click('#btn-enter');
  await page.waitForFunction(() => (document.getElementById('act-title')?.textContent || '').includes('鲁城门'), null, { timeout: 30_000, polling: 100 });
  await page.waitForFunction(() => document.getElementById('loading')?.classList.contains('hidden'), null, { timeout: 30_000, polling: 100 });
  await page.waitForTimeout(700);
  for (const k of ['carriage', 'horses', 'servant']) {
    await page.click(`#tab-act [data-action="pack_item"][data-item="${k}"]`);
    await page.waitForTimeout(250);
  }
  const st = await page.evaluate(async () => (await (await fetch('/api/journey/state')).json()).state);
  expect(st.act).toBe(1);
  expect(st.gate.packed).toEqual(expect.arrayContaining(['carriage', 'horses', 'servant']));
  expect(st.tally.evidenced).toBe(1);
  await page.screenshot({ path: path.join(OUT, 'prod_02_gate.png') });

  // BYOK: the site itself must not advertise an owner/server key.
  const status = await page.evaluate(async () => (await (await fetch('/api/dialogue/status')).json()));
  expect(status.configured).toBe(false);
  expect(status.mode).toBe('byok');
  expect(status.player_key_required).toBe(true);
  await expect(page.locator('#tabs button')).toHaveCount(3);
  await page.click('#tabs button[data-tab="talk"]');
  await expect(page.locator('#tab-talk')).toContainText('未输入玩家 DeepSeek API Key');
  await expect(page.locator('#player-key-input')).toBeVisible();
  await expect(page.locator('#btn-auto-mode')).toBeVisible();
  await page.screenshot({ path: path.join(OUT, 'prod_03_byok_no_key.png') });

  expect(badResponses, `unexpected HTTP errors: ${JSON.stringify(badResponses)}`).toEqual([]);
  expect(errors, `console/page errors: ${JSON.stringify(errors)}`).toEqual([]);
});
