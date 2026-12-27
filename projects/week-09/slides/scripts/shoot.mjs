#!/usr/bin/env node
/**
 * Build check: serve dist, step through every slide at 1920×1080, screenshot, and report
 * console errors / likely overflow.  Usage: npm run shots  (run `npm run build` first)
 * Uses the playwright-core + Chromium installed in the local Reslides clone (read-only).
 */
import { createServer } from 'node:http';
import { createReadStream, existsSync, mkdirSync, statSync } from 'node:fs';
import { extname, join, normalize, resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const SLIDES = resolve(HERE, '..');
const ROOT = resolve(SLIDES, '..');
const DIST = resolve(SLIDES, 'dist');
const OUT = resolve(ROOT, 'research/outputs/slides');
const RESLIDES = process.env.RESLIDES_DIR || resolve(SLIDES, '../../../../reslides-main');
const PW = join(RESLIDES, 'node_modules/.pnpm/playwright-core@1.57.0/node_modules/playwright-core/index.mjs');
if (!existsSync(PW)) { console.error('playwright-core not found:', PW); process.exit(1); }
const { chromium } = await import(pathToFileURL(PW).href);

const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.json': 'application/json' };
const server = createServer((req, res) => {
  const urlPath = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  let file = normalize(join(DIST, urlPath));
  if (!file.startsWith(DIST)) { res.writeHead(403).end(); return; }
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!existsSync(file)) file = join(DIST, 'index.html');
  res.writeHead(200, { 'Content-Type': types[extname(file).toLowerCase()] || 'application/octet-stream' });
  createReadStream(file).pipe(res);
});
await new Promise(r => server.listen(4471, '127.0.0.1', r));

mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'msedge', headless: true });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
const errors = [];
page.on('pageerror', e => errors.push('pageerror: ' + e.message));
page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });

await page.goto('http://127.0.0.1:4471/#/1', { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);
const total = 14;
for (let i = 1; i <= total; i++) {
  await page.waitForTimeout(i === 3 ? 2600 : 550);
  const info = await page.evaluate(() => {
    const dh = [...document.querySelectorAll('.dh')].find(el => {
      const r = el.getBoundingClientRect();
      const cs = getComputedStyle(el);
      return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 500 && r.right > 100 && r.left < innerWidth - 100;
    });
    if (!dh) return { title: '(no visible slide)', over: [], scroll: false };
    const main = dh.querySelector('.main');
    const h1 = dh.querySelector('h1');
    const over = [];
    if (main) {
      main.querySelectorAll('*').forEach(el => {
        if (el.closest('.art, .demoframe, svg')) return;
        const b = el.getBoundingClientRect();
        if (b.width > 0 && b.height > 0 && (b.bottom > 1080 - 24 || b.right > 1920 - 30 || b.left < 24)) {
          over.push((typeof el.className === 'string' ? el.className : el.tagName) + ':' + Math.round(b.left) + ',' + Math.round(b.top) + ',' + Math.round(b.right) + ',' + Math.round(b.bottom));
        }
      });
    }
    return { title: h1 ? h1.innerText : '(none)', over: over.slice(0, 6), scroll: main ? (main.scrollHeight > main.clientHeight + 3) : false };
  });
  const name = `slide-${String(i).padStart(2, '0')}.png`;
  await page.screenshot({ path: join(OUT, name) });
  console.log(`${String(i).padStart(2)} | ${info.title.replace(/\n/g, ' ').slice(0, 48)} | scroll=${info.scroll}${info.over.length ? ' | edges: ' + info.over.join(' ; ') : ''}`);
  if (i < total) { await page.keyboard.press('ArrowRight'); }
}
// presenter mode smoke test
await page.goto('http://127.0.0.1:4471/#/presenter/', { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);
console.log('presenter title:', await page.title());
console.log('ERRORS:', errors.length ? errors : '0');
await browser.close();
server.close();
if (errors.length) process.exit(1);
