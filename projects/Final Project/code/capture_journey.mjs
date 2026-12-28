#!/usr/bin/env node
/**
 * 五幕行旅 3D 自动走查 + 逐幕截图（Playwright / Microsoft Edge）
 *
 * 用法（项目根目录）：
 *   python -X utf8 code/server.py --port 8010     # 另开终端
 *   node code/capture_journey.mjs
 *
 * 输出：
 *   research/outputs/screenshots/act1_gate.png … act5_ending.png 等
 */
import { mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..');
const OUT = join(ROOT, 'research', 'outputs', 'screenshots');
mkdirSync(OUT, { recursive: true });

const RESLIDES = process.env.RESLIDES_DIR || 'C:/Users/37391/Desktop/课程/学期1/reslides-main';
const PW = join(RESLIDES, 'node_modules/.pnpm/playwright-core@1.57.0/node_modules/playwright-core/index.mjs');
const { chromium } = await import(pathToFileURL(PW).href);

const BASE = process.env.JOURNEY_URL || 'http://127.0.0.1:8010/';
const browser = await chromium.launch({
  channel: 'msedge',
  headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const errors = [];
const expectedNoKey = [];
page.on('pageerror', (e) => errors.push('pageerror: ' + e.message));
page.on('console', (m) => {
  if (m.type() !== 'error') return;
  // The deliberate "no player API key" probe below may log a 401/503 resource error; record it separately.
  if (m.text().includes('503') || m.text().includes('Service Unavailable') || m.text().includes('401') || m.text().includes('Unauthorized')) { expectedNoKey.push(m.text()); return; }
  errors.push('console: ' + m.text());
});

async function shot(name) {
  const p = join(OUT, name + '.png');
  await page.screenshot({ path: p });
  console.log('shot', name);
}
async function waitAct(titleSubstr, extraWait = 900, timeout = 15000) {
  await page.waitForFunction((t) => (document.getElementById('act-title')?.textContent || '').includes(t), titleSubstr, { timeout });
  await page.waitForFunction(() => document.getElementById('loading')?.classList.contains('hidden'), null, { timeout });
  await page.waitForTimeout(extraWait);
}
async function state() {
  const r = await page.evaluate(async () => (await fetch('/api/journey/state')).json());
  return r.state;
}
async function click(sel) { await page.click(sel); await page.waitForTimeout(450); }

try {
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#btn-enter', { timeout: 20000 });
  await page.waitForTimeout(1200);
  await shot('act0_welcome');
  await page.click('#btn-enter');
  await waitAct('鲁城门');
  await shot('act1_gate');

  // ---- Act 1: evidence card via label, pack 3 required + optional xiu, depart
  await page.evaluate(() => document.querySelector('.float-label[data-node="obj_lu_carriage"]')?.click());
  await page.waitForTimeout(500);
  await shot('act1_card_carriage');
  for (const k of ['carriage', 'horses', 'servant']) await click(`#tab-act [data-action="pack_item"][data-item="${k}"]`);
  await click('#tab-act [data-action="pack_item"][data-item="xiu"]');
  await page.evaluate(() => document.querySelector('.float-label[data-node="place_lucheng_gate"]')?.click());
  await page.waitForTimeout(400);
  await shot('act1_gate_depart_ready');
  await click('#tab-act [data-action="depart_gate"]');
  await waitAct('宋郑之野');
  await shot('act2_wilds');

  // ---- Act 2: three stops
  await click('#tab-act [data-action="visit_stop"][data-stop="song"]');
  await click('#tab-act [data-action="visit_stop"][data-stop="zheng"]');
  await click('#tab-act [data-action="visit_stop"][data-stop="ford"]');
  await page.waitForTimeout(500);
  await shot('act2_wilds_ford_echo');
  await click('#tab-act [data-action="leave_wilds"]');
  await waitAct('周守藏室');
  await shot('act3_archive');

  // ---- Act 3: ask four slips + silence
  await click('#tab-act [data-action="ask_slip"][data-key="eclipse"]');
  await page.waitForTimeout(500);
  await shot('act3_archive_reply_eclipse');
  for (const k of ['masters', 'shiyi', 'boqin']) await click(`#tab-act [data-action="ask_slip"][data-key="${k}"]`);
  await page.waitForTimeout(500);
  await shot('act3_archive_all_cases');
  // ---- Act 4: characters walk to their mats and sit down facing each other across the board
  await click('#tab-act [data-action="leave_archive"]');
  await waitAct('庭院弈棋', 0, 800);
  await page.waitForTimeout(650);
  await shot('act4_go_walking');
  await page.waitForTimeout(3200);
  await shot('act4_go_seated');
  // imported-record replay: hand-place a dozen stones (waiting for each hand placement + reaction to settle),
  // catch the 12th stone with the hand on it, step back one, then let "自动落子" finish the game
  await page.evaluate(() => document.querySelector('#card [data-close-card]')?.click());
  const goIdle = () => page.waitForFunction(() => {
    const J = window.__journey; const st = J.getState(); const go = st && st.go; const F = J.goFx;
    if (!go) return false;
    const busy = [...J.charRigs.values()].some((r) => !!r.gesture || r.queue.length > 0);
    const boardN = go.board.filter((v) => v).length;
    return !busy && F.stones.size === boardN
      && F.prisoners.white.length === (go.captures_white || 0) && F.prisoners.black.length === (go.captures_black || 0);
  }, null, { timeout: 90000 });
  for (let k = 0; k < 11; k++) { await click('#tab-act [data-action="go_next"]'); await page.waitForTimeout(120); }
  await goIdle();
  await click('#tab-act [data-action="go_next"]');   // 12th stone: black, hand descends onto the point
  await page.waitForFunction(() => { const r = window.__journey.charRigs.get('confucius'); return r && r.gesture && r.gesture.type === 'place' && r.gesture.t >= 0.60; }, null, { timeout: 20000, polling: 16 });
  await shot('act4_go_moves');
  await goIdle();
  await page.waitForTimeout(300);
  await click('#tab-act [data-action="go_prev"]');
  await page.waitForTimeout(600);
  await click('#tab-act [data-replay-auto]');
  await page.waitForFunction(() => window.__journey.getState().go.finished === true, null, { timeout: 300000 });
  await goIdle();
  await page.waitForTimeout(500);
  await shot('act4_go_finished');
  await click('#tab-act [data-action="leave_court"]');
  await waitAct('洛邑河边');
  await page.waitForTimeout(900);
  await shot('act5_river');

  // ---- Act 5: choose one saying, characters walk to the water, ripple + ending ledger
  await click('#tab-act [data-action="choose_saying"][data-key="hidden"]');
  await page.waitForTimeout(1000);
  await shot('act5_river_chosen');
  await page.evaluate(() => document.querySelector('#card [data-close-card]')?.click());
  await page.waitForTimeout(2200);
  await shot('act5_river_ripple');
  await page.waitForTimeout(1800);
  await shot('act5_river_bank');
  await click('#tab-act [data-action="finish_journey"]');
  await page.waitForTimeout(600);
  await shot('act5_ending_ledger');
  const finalState = await state();
  console.log('FINAL TALLY', JSON.stringify(finalState.tally), 'complete=', finalState.complete, 'go moves=', finalState.go.moves.length);
  console.log('FINAL STAGE(go seated? river):', JSON.stringify({ go: finalState.stage.go, river: finalState.stage.river.laozi }));

  // ---- Ledger tab & dialogue tab (configured vs. honest no-key path)
  await page.click('#modal [data-modal-action="close"]');
  await click('#tabs button[data-tab="ledger"]');
  await page.waitForTimeout(400);
  await shot('ui_ledger_tab');
  await click('#tabs button[data-tab="talk"]');
  await page.waitForTimeout(400);
  const hasPlayerKey = await page.evaluate(() => !!window.__journey.getPlayerApiKey());
  if (!hasPlayerKey) {
    await shot('ui_talk_tab_no_key');
    await page.click('#btn-auto-mode');
    await page.waitForTimeout(500);
    await shot('ui_talk_no_key_auto');
    await page.fill('#talk-input', '先生临别，为何只说一句？');
    await page.click('#talk-send');
    await page.waitForTimeout(1500);
    await shot('ui_talk_no_key_message');
    const toastText = await page.evaluate(() => document.getElementById('toast')?.textContent || '');
    console.log('TALK TOAST:', toastText.slice(0, 120));
  } else {
    await shot('ui_talk_tab_configured');
    console.log('Player key present: skipped no-key probe to avoid real API cost during automated walkthrough.');
  }

  // ---- Sources modal
  await page.click('#btn-sources');
  await page.waitForTimeout(500);
  await shot('ui_sources_modal');
  await page.click('#modal-close');

  console.log('CONSOLE/PAGE ERRORS:', errors.length, errors.slice(0, 8));
  console.log('EXPECTED NO-KEY RESPONSES:', expectedNoKey.length);
  if (errors.length) process.exitCode = 2;
} catch (err) {
  console.error('CAPTURE FAILED:', err.message);
  await shot('error_state').catch(() => {});
  console.log('ERRORS:', errors.length, errors.slice(0, 8));
  process.exitCode = 1;
} finally {
  await browser.close();
}
