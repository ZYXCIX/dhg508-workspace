import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { installStaticApi } from '../../src/web/static-api.js';
import { ROOT } from './helpers.js';

function fakeWindow() {
  const calls = [];
  const fetchImpl = vi.fn(async (input, init = {}) => {
    const path = new URL(String(input), 'http://localhost').pathname;
    const headers = init.headers || {};
    const keyHeader = headers['X-DeepSeek-Key'] || headers.get?.('X-DeepSeek-Key') || headers['x-deepseek-key'] || '';
    calls.push({ path, method: init.method || 'GET', body: init.body ? JSON.parse(init.body) : null, headers, keyHeader });
    const json = (status, payload) => new Response(JSON.stringify(payload), { status, headers: { 'Content-Type': 'application/json' } });
    if (path === '/data/evidence.json') return new Response(readFileSync(resolve(ROOT, 'data/evidence.json'), 'utf8'));
    if (path === '/data/journey_data.json') return new Response(readFileSync(resolve(ROOT, 'data/journey_data.json'), 'utf8'));
    if (path === '/data/imported_game.json') return new Response(readFileSync(resolve(ROOT, 'data/imported_game.json'), 'utf8'));
    if (path === '/api/dialogue/status') {
      return json(200, { configured: false, mode: 'byok', player_key_required: true, model: 'deepseek-chat', base_url: 'https://api.deepseek.com' });
    }
    if (path === '/api/dialogue/say' || path === '/api/dialogue/auto') {
      if (!keyHeader) {
        return json(401, { ok: false, error: 'missing_player_api_key', message: '缺少玩家 Key', llm: { configured: false, mode: 'byok' } });
      }
      if (keyHeader === 'sk-invalid') {
        return json(401, { ok: false, error: 'invalid_player_api_key', message: 'DeepSeek API Key 无效、已过期或权限不足，请检查后重试。', llm: { configured: false, mode: 'byok' } });
      }
      return json(200, {
        ok: true,
        result: {
          reply: '学而时习之，不亦说乎。', action: 'speak', walk_to: '', mood: '平静', thought: '',
          telemetry: { model: 'deepseek-chat', usage: { total_tokens: 100 }, cost_usd: 0.0001, retrieved_passages: ['PAS-01'], scene: 'gate', mode: 'reply' },
        },
      });
    }
    return new Response('not found', { status: 404 });
  });
  const win = { fetch: fetchImpl, location: { origin: 'http://localhost' } };
  return { win, calls, fetchImpl };
}

describe('browser static API adapter (BYOK, original /api contract preserved)', () => {
  it('serves state/evidence, runs journey actions locally, and advertises BYOK instead of an owner key', async () => {
    const { win, calls } = fakeWindow();
    installStaticApi(win);
    const st = await (await win.fetch('/api/journey/state')).json();
    expect(st.ok).toBe(true);
    expect(st.state.act).toBe(1);
    expect(st.llm.configured).toBe(false);
    expect(st.llm.mode).toBe('byok');
    expect(st.llm.player_key_required).toBe(true);

    const ev = await (await win.fetch('/api/evidence')).json();
    expect(ev.sources).toHaveLength(25);
    expect(ev.passages).toHaveLength(36);

    const packed = await (await win.fetch('/api/journey/action', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type: 'pack_item', item: 'carriage' }),
    })).json();
    expect(packed.result.ok).toBe(true);
    expect(packed.state.gate.packed).toContain('carriage');
    expect(packed.state.tally.evidenced).toBe(1);

    const reset = await (await win.fetch('/api/journey/reset', { method: 'POST', body: '{}' })).json();
    expect(reset.state.gate.packed).toEqual([]);
    expect(reset.state.tally.total).toBe(0);
    expect(calls.filter((c) => c.path.startsWith('/api/dialogue/say'))).toHaveLength(0);
  });

  it('forwards the player key only in the X-DeepSeek-Key header and never in the request body', async () => {
    const { win, calls } = fakeWindow();
    installStaticApi(win);
    const playerKey = 'sk-player-unit-test-key';
    const r = await win.fetch('/api/dialogue/say', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-DeepSeek-Key': playerKey },
      body: JSON.stringify({ agent_id: 'confucius', text: '夫子，为何适周？' }),
    });
    const payload = await r.json();
    expect(r.status).toBe(200);
    expect(payload.result.reply).toBe('学而时习之，不亦说乎。');
    expect(payload.result.stage.length).toBeGreaterThan(0);
    expect(payload.state.dialogue.messages.map((m) => m.role)).toEqual(['player', 'agent']);
    expect(payload.logs_summary.total_calls).toBe(1);
    const workerCall = calls.find((c) => c.path === '/api/dialogue/say');
    expect(workerCall.headers['X-DeepSeek-Key']).toBe(playerKey);
    expect(workerCall.body.agent_id).toBe('confucius');
    expect(workerCall.body.text).toBe('夫子，为何适周？');
    expect(workerCall.body.context.act_id).toBe('gate');
    expect(JSON.stringify(workerCall.body)).not.toContain(playerKey);
    expect(JSON.stringify(payload)).not.toContain(playerKey);
  });

  it('returns 401 locally without calling the Function when the player key is missing, and does not invent a reply', async () => {
    const { win, calls } = fakeWindow();
    installStaticApi(win);
    const r = await win.fetch('/api/dialogue/say', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ agent_id: 'confucius', text: '夫子？' }),
    });
    const payload = await r.json();
    expect(r.status).toBe(401);
    expect(payload.error).toBe('missing_player_api_key');
    expect(calls.some((c) => c.path === '/api/dialogue/say')).toBe(false);
    const st = await (await win.fetch('/api/journey/state')).json();
    expect(st.state.dialogue.messages).toHaveLength(0);
  });

  it('surfaces an invalid player key error from the Function and leaves the dialogue untouched', async () => {
    const { win } = fakeWindow();
    installStaticApi(win);
    const r = await win.fetch('/api/dialogue/say', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-DeepSeek-Key': 'sk-invalid' },
      body: JSON.stringify({ agent_id: 'confucius', text: '夫子？' }),
    });
    const payload = await r.json();
    expect(r.status).toBe(401);
    expect(payload.error).toBe('invalid_player_api_key');
    const st = await (await win.fetch('/api/journey/state')).json();
    expect(st.state.dialogue.messages).toHaveLength(0);
    expect(JSON.stringify(payload)).not.toContain('sk-invalid');
  });

  it('rejects an empty reply locally without touching the Function', async () => {
    const { win, calls } = fakeWindow();
    installStaticApi(win);
    const r = await win.fetch('/api/dialogue/say', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-DeepSeek-Key': 'sk-player-abc' },
      body: JSON.stringify({ agent_id: 'confucius', text: '   ' }),
    });
    const payload = await r.json();
    expect(r.status).toBe(400);
    expect(payload.message).toContain('请输入');
    expect(calls.some((c) => c.path === '/api/dialogue/say')).toBe(false);
  });
});
