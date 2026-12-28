import { test, expect } from '../../src/node_modules/@playwright/test/index.mjs';
import { mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', '.output', 'screenshots', 'week10');
mkdirSync(OUT, { recursive: true });

test('五幕行旅 · Cloudflare 静态站完整闭环（BYOK、0 控制台错误、0 资源 404）', async ({ page }) => {
  const errors = [];
  const badResponses = [];
  page.on('pageerror', (e) => errors.push(`pageerror: ${e.message}`));
  page.on('console', (m) => {
    if (m.type() === 'error') errors.push(`console: ${m.text()}`);
  });
  page.on('response', (resp) => {
    if (resp.status() >= 400) badResponses.push({ url: resp.url(), status: resp.status() });
  });

  const shot = async (name) => { await page.screenshot({ path: path.join(OUT, `${name}.png`) }); };
  const waitAct = async (substr) => {
    await page.waitForFunction((t) => (document.getElementById('act-title')?.textContent || '').includes(t), substr, { timeout: 30_000, polling: 100 });
    await page.waitForFunction(() => document.getElementById('loading')?.classList.contains('hidden'), null, { timeout: 30_000, polling: 100 });
    await page.waitForTimeout(600);
  };
  const state = () => page.evaluate(async () => (await (await fetch('/api/journey/state')).json()).state);
  const click = async (sel) => { await page.click(sel); await page.waitForTimeout(350); };

  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await expect(page.locator('#btn-enter')).toBeVisible();
  const about = page.locator('#page-about');
  await expect(about).toBeVisible();
  await expect(about).toContainText('关于本作');
  await expect(about).toContainText('据（传世文献出处）');
  await expect(about).toContainText('推断（合理推论）');
  await expect(about).toContainText('设（可玩性设计）');
  await expect(about).toContainText('AI 工具');
  await expect(about).toContainText('DeepSeek Chat Completions');
  expect(await page.locator('pre').count()).toBe(0);
  expect((await page.locator('body').innerText())).not.toMatch(/TODO|FIXME|lorem ipsum/i);
  await page.waitForFunction(() => document.querySelectorAll('#stepper .step').length === 5, null, { timeout: 30_000, polling: 100 });
  await page.waitForTimeout(1800);
  await shot('01_welcome');
  await page.click('#btn-enter');
  await waitAct('鲁城门');
  await expect(page.locator('#tabs button')).toHaveCount(3);
  await expect(page.locator('#tabs')).not.toContainText('礼院纪事');
  await shot('02_gate');

  // Act 1 — pack the three required items + optional 束脩; evidence card opens.
  await page.evaluate(() => document.querySelector('.float-label[data-node="obj_lu_carriage"]')?.click());
  await page.waitForTimeout(350);
  await expect(page.locator('#card')).toContainText('鲁君赐');
  await shot('03_evidence_card');
  for (const k of ['carriage', 'horses', 'servant', 'xiu']) {
    await click(`#tab-act [data-action="pack_item"][data-item="${k}"]`);
  }
  await click('#tab-act [data-action="depart_gate"]');
  await waitAct('宋郑之野');
  await shot('04_wilds');

  // Act 2 — all three stops; the ford is a later echo card.
  for (const stop of ['song', 'zheng', 'ford']) await click(`#tab-act [data-action="visit_stop"][data-stop="${stop}"]`);
  await expect(page.locator('#toast')).toContainText('后世回响');
  await shot('05_wilds_echo');
  await click('#tab-act [data-action="leave_wilds"]');
  await waitAct('周守藏室');
  await shot('06_archive');

  // Act 3 — ask all four slips (18-entry ledger path) and verify source locator.
  for (const k of ['eclipse', 'masters', 'shiyi', 'boqin']) await click(`#tab-act [data-action="ask_slip"][data-key="${k}"]`);
  await expect(page.locator('#tab-act')).toContainText('礼记·曾子问');
  await shot('07_archive_reply');
  await click('#tab-act [data-action="leave_archive"]');
  await waitAct('庭院弈棋');
  await page.waitForTimeout(1200);
  await shot('08_go_start');

  // Act 4 — replay to move 12 via manual next, then auto-play to move 43 and settle 3D stones.
  const goIdle = () => page.waitForFunction(() => {
    const J = window.__journey;
    const st = J.getState();
    const go = st && st.go;
    const F = J.goFx;
    if (!go) return false;
    const busy = [...J.charRigs.values()].some((r) => !!r.gesture || r.queue.length > 0);
    const boardN = go.board.filter((v) => v).length;
    return !busy && F.stones.size === boardN
      && F.prisoners.white.length === (go.captures_white || 0)
      && F.prisoners.black.length === (go.captures_black || 0);
  }, null, { timeout: 180_000, polling: 100 });

  await page.evaluate(() => document.querySelector('#card [data-close-card]')?.click());
  await click('#tab-act [data-action="go_next"]');
  await goIdle();
  await shot('09_go_move1');
  for (let i = 0; i < 11; i += 1) {
    await page.click('#tab-act [data-action="go_next"]');
    await page.waitForTimeout(90);
  }
  await goIdle();
  const mid = await state();
  expect(mid.go.cursor).toBe(12);
  expect(mid.go.board.filter((v) => v).length).toBe(16);
  await page.click('#tab-act [data-action="go_prev"]');
  await page.waitForTimeout(400);
  expect((await state()).go.cursor).toBe(11);
  await click('#tab-act [data-replay-auto]');
  await page.waitForFunction(() => window.__journey.getState().go.finished === true, null, { timeout: 300_000, polling: 100 });
  await goIdle();
  await page.waitForTimeout(400);
  const afterGo = await state();
  expect(afterGo.go.cursor).toBe(43);
  expect(afterGo.go_summary).toEqual({ black: 23, white: 23, moves: 46 });
  expect(afterGo.go.captures_black).toBe(1);
  expect(afterGo.go.captures_white).toBe(0);
  await expect(page.locator('#tab-act')).toContainText('对弈已毕');
  await expect(page.locator('#tab-act')).toContainText('黑 23 子');
  await shot('10_go_finished');
  await click('#tab-act [data-action="leave_court"]');
  await waitAct('洛邑河边');
  await shot('11_river');

  // Act 5 — choose one saying, finish, ledger 18 (8/6/4).
  await click('#tab-act [data-action="choose_saying"][data-key="hidden"]');
  await page.waitForTimeout(800);
  await page.evaluate(() => document.querySelector('#card [data-close-card]')?.click());
  await page.waitForTimeout(600);
  await click('#tab-act [data-action="finish_journey"]');
  await page.waitForTimeout(500);
  const finalState = await state();
  expect(finalState.complete).toBe(true);
  expect(finalState.tally).toEqual({ evidenced: 8, inferred: 6, invented: 4, total: 18 });
  await shot('12_ending_ledger');
  await page.click('#modal [data-modal-action="close"]');

  // Ledger tab and evidence library.
  await click('#tabs button[data-tab="ledger"]');
  await expect(page.locator('#tab-ledger .ledger-tally')).toContainText('18');
  await shot('13_ledger_tab');
  await page.click('#btn-sources');
  await expect(page.locator('#modal-body')).toContainText('25');
  await expect(page.locator('#modal-body')).toContainText('36');
  await expect(page.locator('#modal-body')).toContainText('39');
  await shot('14_sources_modal');
  await page.click('#modal-close');

  // Talk tab: BYOK — no owner key is configured; without a player key the UI
  // must only prompt and must not call the network or insert a fake reply.
  await click('#tabs button[data-tab="talk"]');
  await expect(page.locator('#tab-talk')).toContainText('未输入玩家 DeepSeek API Key');
  await expect(page.locator('#player-key-input')).toBeVisible();
  await page.click('#btn-auto-mode');
  await page.waitForTimeout(300);
  await expect(page.locator('#toast')).toContainText('不会伪造模型回答');
  const before = (await state()).dialogue.messages.length;
  await page.fill('#talk-input', '先生临别，为何只说一句？');
  await page.click('#talk-send');
  await page.waitForTimeout(500);
  await expect(page.locator('#toast')).toContainText('你自己的 DeepSeek API Key');
  expect((await state()).dialogue.messages.length).toBe(before);
  await shot('15_no_key_dialogue');

  // Player-key UI: saving stores only in sessionStorage, never renders the full key,
  // and clearing removes it and returns to the honest no-key state.
  const demoKey = 'sk-playwright-demo-key-123456';
  await page.fill('#player-key-input', demoKey);
  await page.click('#player-key-save');
  await page.waitForTimeout(300);
  await expect(page.locator('#tab-talk')).toContainText('玩家 Key 已就绪');
  await expect(page.locator('#tab-talk')).toContainText('sk-••••3456');
  const stored = await page.evaluate(() => sessionStorage.getItem('journey_player_deepseek_key'));
  expect(stored).toBe(demoKey);
  const talkHtml = await page.locator('#tab-talk').innerHTML();
  expect(talkHtml).not.toContain(demoKey);
  const localStorageLeak = await page.evaluate(() => JSON.stringify(localStorage));
  expect(localStorageLeak).not.toContain(demoKey);
  await shot('16_player_key_saved');
  await page.click('#player-key-clear');
  await page.waitForTimeout(300);
  await expect(page.locator('#tab-talk')).toContainText('未输入玩家 DeepSeek API Key');
  expect(await page.evaluate(() => sessionStorage.getItem('journey_player_deepseek_key'))).toBeNull();
  await shot('17_player_key_cleared');

  expect(badResponses, `unexpected HTTP errors: ${JSON.stringify(badResponses)}`).toEqual([]);
  expect(errors, `console/page errors: ${JSON.stringify(errors)}`).toEqual([]);
});
