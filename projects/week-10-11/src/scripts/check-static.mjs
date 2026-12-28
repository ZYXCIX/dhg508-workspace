#!/usr/bin/env node
// Fast static gate (<1s) run after every change:
//   - final six-entry top-level layout
//   - JSON data schema / evidence boundary invariants
//   - page disclosure, BYOK boundaries, UI actions, no task markers/raw JSON
//   - JavaScript syntax and no hard-coded API keys
import { readFile, readdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const SRC_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(SRC_ROOT, '..');
const failures = [];
const assert = (cond, msg) => { if (!cond) failures.push(msg); };
const readJson = async (rel) => JSON.parse(await readFile(path.join(ROOT, rel), 'utf8'));

async function walk(dir, out = []) {
  if (!existsSync(dir)) return out;
  for (const ent of await readdir(dir, { withFileTypes: true })) {
    if (['node_modules', 'dist', '.git', '__pycache__', 'artifacts'].includes(ent.name)) continue;
    const full = path.join(dir, ent.name);
    if (ent.isDirectory()) await walk(full, out);
    else out.push(full);
  }
  return out;
}

// Final top-level tree: only these six entries.
const top = (await readdir(ROOT, { withFileTypes: true })).map((d) => d.name).sort();
const expectedTop = ['README.md', 'data', 'docs', 'paper', 'src', 'tests'];
assert(JSON.stringify(top) === JSON.stringify(expectedTop), `top-level entries must be exactly ${expectedTop.join(', ')}; got ${top.join(', ')}`);

const evidence = await readJson('data/evidence.json');
const journey = await readJson('data/journey_data.json');
const game = await readJson('data/imported_game.json');
const passages = await readJson('data/passages.json');

assert(evidence.sources.length === 25, `expected 25 sources, got ${evidence.sources.length}`);
assert(evidence.passages.length === 36, `expected 36 passages, got ${evidence.passages.length}`);
assert(evidence.elements.length === 39, `expected 39 evidence elements, got ${evidence.elements.length}`);
assert(journey.elements.length === 39, `expected 39 journey elements, got ${journey.elements.length}`);
assert(game.board_size === 19, 'imported game must be 19x19');
assert(game.moves.length === 43, `imported game must have 43 moves, got ${game.moves.length}`);

const statuses = new Set(['evidenced', 'inferred', 'invented']);
for (const el of evidence.elements) {
  assert(statuses.has(el.status), `bad evidence status for ${el.element_id}: ${el.status}`);
  assert(typeof el.reasoning === 'string' && el.reasoning.trim().length > 0, `missing reasoning for ${el.element_id}`);
  const sources = el.source_id_list || el.source_ids || [];
  assert(el.status !== 'evidenced' || (Array.isArray(sources) && sources.length > 0), `evidenced element has no source: ${el.element_id}`);
}
const ledger = journey.elements.filter((e) => e.is_ledger);
assert(ledger.length === 18, `expected 18 ledger definitions (15 minimal + optional 4th-archive cases), got ${ledger.length}`);
const counts = { evidenced: 0, inferred: 0, invented: 0 };
for (const el of ledger) {
  assert(statuses.has(el.status), `bad ledger status for ${el.element_id}`);
  if (statuses.has(el.status)) counts[el.status] += 1;
}
assert(counts.evidenced === 8 && counts.inferred === 6 && counts.invented === 4, `full ledger definitions drifted: ${JSON.stringify(counts)}`);

const blocked = passages.filter((p) => Number(p.era_accessible_to_agents) === 0).map((p) => p.passage_id).sort();
assert(JSON.stringify(blocked) === JSON.stringify(['PAS-11', 'PAS-35', 'PAS-36']), `era-blocked passages changed: ${blocked.join(',')}`);
assert(passages.filter((p) => Number(p.era_accessible_to_agents) === 1).length === 33, 'expected 33 era-accessible passages');

for (const rel of ['README.md', 'docs/plan.md', 'docs/schematic.png', 'docs/user-feedback.md', 'data/evidence.csv', 'paper/main.tex', 'paper/design-paper.pdf', 'paper/evidence.csv', 'paper/evidence-table.tex']) {
  assert(existsSync(path.join(ROOT, rel)), `missing required deliverable: ${rel}`);
}

const files = [
  ...(await walk(path.join(SRC_ROOT, 'core'))),
  ...(await walk(path.join(SRC_ROOT, 'functions'))),
  ...(await walk(path.join(SRC_ROOT, 'web'))).filter((f) => f.endsWith('.js') && !f.includes(`${path.sep}vendor${path.sep}`)),
  ...(await walk(path.join(SRC_ROOT, 'scripts'))).filter((f) => f.endsWith('.mjs')),
].filter((f) => f.endsWith('.js') || f.endsWith('.mjs'));

const todoPattern = new RegExp(`${['TO', 'DO'].join('')}|${['FIX', 'ME'].join('')}`);
for (const file of files) {
  const check = spawnSync(process.execPath, ['--check', file], { encoding: 'utf8' });
  assert(check.status === 0, `syntax error in ${path.relative(ROOT, file)}: ${(check.stderr || '').split('\n')[0]}`);
  const text = await readFile(file, 'utf8');
  assert(!/sk-[A-Za-z0-9_-]{20,}/.test(text), `possible hard-coded API key in ${path.relative(ROOT, file)}`);
  assert(!/DEEPSEEK_API_KEY\s*[:=]\s*['"][^'"]+['"]/.test(text), `hard-coded DEEPSEEK_API_KEY in ${path.relative(ROOT, file)}`);
  assert(!todoPattern.test(text), `leftover task marker in ${path.relative(ROOT, file)}`);
}

// BYOK + latest Final Project UI parity checks.
const appText = await readFile(path.join(SRC_ROOT, 'web/app.js'), 'utf8');
for (const token of ['getPlayerApiKey', 'setPlayerApiKey', 'X-DeepSeek-Key', 'player-key-input', 'player-key-clear', 'key-box']) {
  assert(appText.includes(token), `src/web/app.js missing BYOK token: ${token}`);
}
const journeyText = await readFile(path.join(SRC_ROOT, 'core/journey.js'), 'utf8');
const journeyActions = new Set([...journeyText.matchAll(/case '([a-z_]+)':/g)].map((m) => m[1]));
const uiActions = [...new Set([...appText.matchAll(/data-action="([^"]+)"/g)].map((m) => m[1]))];
assert(uiActions.length >= 10, 'expected UI data-action buttons');
for (const action of uiActions) {
  assert(journeyActions.has(action), `UI data-action has no journey handler: ${action}`);
}
assert(!appText.includes('<pre'), 'app.js must not render raw <pre> dumps');
assert(!appText.includes('JSON.stringify(state'), 'app.js must not dump raw state JSON');
assert(!appText.includes('llm.configured'), 'app.js must not treat a server key as configured');
for (const stale of ['renderWorldTab', 'runWorldStep', 'toggleWorldAuto', 'worldAuto', 'data-tab-jump="world"', '/api/agent_step', '礼院纪事', 'artifacts/logs/api_calls.jsonl', '本机服务器']) {
  assert(!appText.includes(stale), `app.js still contains removed/stale token: ${stale}`);
}
const indexText = await readFile(path.join(SRC_ROOT, 'web/index.html'), 'utf8');
for (const stale of ['data-tab="world"', 'id="tab-world"', '礼院纪事', '未配置 Key 时仅规则部分可玩', '本机回环地址']) {
  assert(!indexText.includes(stale), `index.html still contains removed/stale token: ${stale}`);
}
assert(indexText.includes('Cloudflare Function') && indexText.includes('自己的 DeepSeek API Key'), 'index.html must explain BYOK via same-origin Function');
for (const token of ['id="page-about"', '关于本作', '据（传世文献出处）', '推断（合理推论）', '设（可玩性设计）', 'AI 工具', 'DeepSeek Chat Completions', '南宫敬叔']) {
  assert(indexText.includes(token), `index.html missing page-about disclosure token: ${token}`);
}
const gitignoreText = await readFile(path.join(SRC_ROOT, '.gitignore'), 'utf8');
for (const pattern of ['.env', '.env.*', '.dev.vars', '*.key', 'artifacts/**', 'node_modules/', 'dist/']) {
  assert(gitignoreText.includes(pattern), `.gitignore missing protected pattern: ${pattern}`);
}
const workerText = await readFile(path.join(SRC_ROOT, 'core/worker.js'), 'utf8');
assert(workerText.includes('missing_player_api_key') && workerText.includes('invalid_player_api_key'), 'worker must enforce player-key errors');
assert(!workerText.includes('DEEPSEEK_API_KEY'), 'worker must never read an owner/server DEEPSEEK_API_KEY');
for (const entry of ['say.js', 'auto.js']) {
  const src = await readFile(path.join(SRC_ROOT, 'functions/api/dialogue', entry), 'utf8');
  assert(src.includes('X-DeepSeek-Key'), `${entry} must read the X-DeepSeek-Key header`);
}
const staticApiText = await readFile(path.join(SRC_ROOT, 'web/static-api.js'), 'utf8');
assert(staticApiText.includes('X-DeepSeek-Key') && staticApiText.includes('missing_player_api_key'), 'static-api must enforce player key');
assert(!staticApiText.includes('agent_step'), 'static-api must not expose removed agent_step route');
for (const stale of ['functions/api/agent_step.js', 'src/scripts/export_static_data.py', 'src/web/luoyi_scene.glb', 'src/web/scene_nodes.json', 'src/web/five_scenes.db', 'docs/architecture-explainer.html']) {
  assert(!existsSync(path.join(SRC_ROOT, stale)) && !existsSync(path.join(ROOT, stale)), `stale file should be removed: ${stale}`);
}

if (failures.length) {
  console.error(`[check:static] FAILED (${failures.length})`);
  for (const f of failures) console.error(` - ${f}`);
  process.exit(1);
}
console.log(`[check:static] PASS · top-level 6 entries · 25 sources / 36 passages / 39 elements / ledger ${counts.evidenced}+${counts.inferred}+${counts.invented} / ${files.length} JS files`);
