#!/usr/bin/env node
/**
 * Week 9 · 五幕原型自动走查 + 截图
 *
 * 用法（在 projects/week-09 目录下）：
 *   node code/capture_demo.mjs
 *
 * 依赖：本地 reslides-main 里的 playwright-core（只读复用），以及系统已安装的 Microsoft Edge。
 * 输出：
 *   slides/public/images/demo-01-gate.png … demo-05-river.png
 *   research/outputs/screenshots/demo-*.png（存档副本）
 */
import { existsSync, mkdirSync, copyFileSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..');
const RESLIDES = process.env.RESLIDES_DIR || resolve(ROOT, '../../../../reslides-main');
const PW = join(RESLIDES, 'node_modules/.pnpm/playwright-core@1.57.0/node_modules/playwright-core/index.mjs');
if (!existsSync(PW)) { console.error('playwright-core not found at', PW); process.exit(1); }
const { chromium } = await import(pathToFileURL(PW).href);

const DEMO = pathToFileURL(resolve(ROOT, 'slides/public/demo/five-scenes.html')).href;
const OUT = resolve(ROOT, 'slides/public/images');
const ARCHIVE = resolve(ROOT, 'research/outputs/screenshots');
mkdirSync(OUT, { recursive: true });
mkdirSync(ARCHIVE, { recursive: true });

const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', e => errors.push('pageerror: ' + e.message));
page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });

async function shot(name) {
  const p = join(OUT, name + '.png');
  await page.screenshot({ path: p });
  copyFileSync(p, join(ARCHIVE, name + '.png'));
  console.log('shot', name);
}

await page.goto(DEMO);
await page.waitForTimeout(400);

// 01 鲁城门：装车 + 启程
for (const k of ['carriage', 'horses', 'servant', 'slips']) await page.click(`[data-item="${k}"]`);
await page.click('[data-action="depart"]');
await page.waitForTimeout(250);
await shot('demo-01-gate');

// 02 宋郑之野：三处停靠，选到“野渡·残简”
await page.click('[data-go="1"]');
for (const k of ['song', 'zheng', 'ford']) { await page.click(`[data-stop="${k}"]`); await page.waitForTimeout(140); }
await shot('demo-02-wilds');

// 03 周守藏室：问“助葬遇日食”
await page.click('[data-go="2"]');
await page.click('[data-slip="eclipse"]');
await page.waitForTimeout(250);
await shot('demo-03-archive');

// 04 庭院弈棋：17×17 棋盘，下四手 + 收官（中心与四角星位，彼此远离，避免与 AI 应手冲突）
await page.click('[data-go="3"]');
for (const idx of [144, 54, 234, 64]) { await page.click(`#art .go-pt[data-idx="${idx}"]`); await page.waitForTimeout(160); }
await page.click('[data-action="finish-go"]');
await page.waitForTimeout(250);
await shot('demo-04-go');

// 05 洛邑河边：带走“良贾深藏若虚”
await page.click('[data-go="4"]');
await page.click('[data-quote="hidden"]');
await page.waitForTimeout(350);
await shot('demo-05-river');

const tally = (await page.locator('#tally').innerText()).replace(/\s+/g, ' ').trim();
const chips = await page.locator('#chips .chip').count();
console.log('LEDGER:', tally, '| chips =', chips);
console.log('ERRORS:', errors.length ? errors : '0');
await browser.close();
if (errors.length) process.exit(1);
if (chips !== 15) { console.error('Expected 15 ledger items at minimum completion, got', chips); process.exit(1); }
