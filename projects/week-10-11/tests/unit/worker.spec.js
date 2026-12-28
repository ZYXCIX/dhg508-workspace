import { getLlmStatus, processDialogue, readJsonBody } from '../../src/core/worker.js';
import { makeJourney } from './helpers.js';

const PLAYER_KEY = 'sk-player-test-never-returned';
const OWNER_KEY = 'sk-owner-env-must-never-be-used';
const ENV = { DEEPSEEK_API_KEY: OWNER_KEY, DEEPSEEK_MODEL: 'deepseek-chat', DEEPSEEK_BASE_URL: 'https://api.deepseek.com' };

function mockDeepSeek(content, usage = {}) {
  return vi.fn(async () => new Response(JSON.stringify({
    model: 'deepseek-chat',
    choices: [{ message: { content: typeof content === 'string' ? content : JSON.stringify(content) } }],
    usage: { prompt_tokens: 1000, completion_tokens: 100, total_tokens: 1100, ...usage },
  }), { status: 200, headers: { 'Content-Type': 'application/json' } }));
}

afterEach(() => { vi.unstubAllGlobals(); });

function sayBody(j, text = '夫子，适周何所为？') {
  const req = j.dialogueRequest('confucius', 'reply', text);
  return { agent_id: req.agent_id, text: req.text, context: req.context };
}

describe('Cloudflare Pages Function logic (BYOK)', () => {
  it('advertises BYOK mode and never treats a server key as configured', async () => {
    const res = getLlmStatus(ENV);
    const body = await res.json();
    expect(body.configured).toBe(false);
    expect(body.mode).toBe('byok');
    expect(body.player_key_required).toBe(true);
    expect(body.model).toBe('deepseek-chat');
    expect(JSON.stringify(body)).not.toContain(OWNER_KEY);
  });

  it('returns 401 missing_player_api_key when no player key header is supplied, even if an owner env key exists', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j), ENV, '');
    const body = await res.json();
    expect(res.status).toBe(401);
    expect(body.ok).toBe(false);
    expect(body.error).toBe('missing_player_api_key');
    expect(body.message).toContain('你自己的 DeepSeek API Key');
    expect(body.llm.configured).toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('rejects malformed player keys before any network call', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const whitespace = await processDialogue('reply', sayBody(j), ENV, '   ');
    expect(whitespace.status).toBe(401);
    expect((await whitespace.json()).error).toBe('missing_player_api_key');
    for (const bad of ['sk-key with spaces', `sk-${'x'.repeat(220)}`]) {
      const res = await processDialogue('reply', sayBody(j), ENV, bad);
      const body = await res.json();
      expect(res.status).toBe(401);
      expect(body.error).toBe('invalid_player_api_key');
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('uses only the player-supplied key for DeepSeek and never leaks it back', async () => {
    const fetchMock = mockDeepSeek({ reply: '适周者，观先王之遗制，以正礼乐也。', mood: '平静', action: 'speak' });
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j), ENV, PLAYER_KEY);
    const body = await res.json();
    expect(res.status).toBe(200);
    expect(body.ok).toBe(true);
    expect(body.result.reply).toContain('先王');
    expect(body.result.action).toBe('speak');
    expect(body.result.telemetry.usage.total_tokens).toBe(1100);
    expect(body.result.telemetry.cost_usd).toBeGreaterThan(0);
    expect(JSON.stringify(body)).not.toContain(PLAYER_KEY);
    expect(JSON.stringify(body)).not.toContain(OWNER_KEY);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('https://api.deepseek.com/chat/completions');
    expect(init.headers.Authorization).toBe(`Bearer ${PLAYER_KEY}`);
    expect(init.headers.Authorization).not.toContain(OWNER_KEY);
    const sent = JSON.parse(init.body);
    expect(sent.stream).toBe(false);
    expect(sent.response_format).toEqual({ type: 'json_object' });
    expect(sent.max_tokens).toBe(240);
  });

  it('truncates player input to 200 chars before sending it to the model', async () => {
    const fetchMock = mockDeepSeek({ reply: '善。', mood: '平静', action: 'speak' });
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j, '问'.repeat(350)), ENV, PLAYER_KEY);
    expect(res.status).toBe(200);
    const sent = JSON.parse(fetchMock.mock.calls[0][1].body);
    const user = JSON.parse(sent.messages[1].content);
    expect(user.player_says.length).toBe(200);
  });

  it('rejects a reply containing a later-era term with 422 and does not return the text', async () => {
    const fetchMock = mockDeepSeek({ reply: '此事《论语》有云，且观围棋。', mood: '平静', action: 'speak' });
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j), ENV, PLAYER_KEY);
    const body = await res.json();
    expect(res.status).toBe(422);
    expect(body.error).toBe('era_guard');
    expect(body.era_guard.bad_terms).toEqual(expect.arrayContaining(['论语', '围棋']));
    expect(JSON.stringify(body)).not.toContain('此事');
  });

  it('returns 502 when the model output is not valid JSON', async () => {
    vi.stubGlobal('fetch', mockDeepSeek('不是 JSON'));
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j), ENV, PLAYER_KEY);
    const body = await res.json();
    expect(res.status).toBe(502);
    expect(body.error).toBe('bad_model_output');
  });

  it('maps an invalid player key from DeepSeek (401/403) to 401 invalid_player_api_key', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response('unauthorized body', { status: 401 })));
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j), ENV, PLAYER_KEY);
    const body = await res.json();
    expect(res.status).toBe(401);
    expect(body.error).toBe('invalid_player_api_key');
    expect(body.message).toContain('无效');
    expect(JSON.stringify(body)).not.toContain(PLAYER_KEY);
    expect(JSON.stringify(body)).not.toContain('unauthorized body');
  });

  it('returns 502 when upstream fails, without echoing upstream body or key', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => new Response(`upstream exploded ${PLAYER_KEY}`, { status: 500 })));
    const j = makeJourney();
    const res = await processDialogue('reply', sayBody(j), ENV, PLAYER_KEY);
    const body = await res.json();
    expect(res.status).toBe(502);
    expect(body.error).toBe('upstream_error');
    expect(JSON.stringify(body)).not.toContain(PLAYER_KEY);
    expect(JSON.stringify(body)).not.toContain('upstream exploded');
  });

  it('validates malformed requests before any network call', async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const req = sayBody(j);
    expect((await processDialogue('reply', { ...req, agent_id: 'hacker' }, ENV, PLAYER_KEY)).status).toBe(400);
    expect((await processDialogue('reply', { ...req, text: '   ' }, ENV, PLAYER_KEY)).status).toBe(400);
    expect((await processDialogue('reply', { ...req, context: { ...req.context, act_id: 'now' } }, ENV, PLAYER_KEY)).status).toBe(400);
    expect((await processDialogue('reply', { ...req, context: null }, ENV, PLAYER_KEY)).status).toBe(400);
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('auto mode only allows whitelisted actions and walk targets', async () => {
    const fetchMock = mockDeepSeek({ action: 'walk', walk_to: 'gate_center', reply: '且往车马旁。', mood: '思量', thought: '细看车舆' });
    vi.stubGlobal('fetch', fetchMock);
    const j = makeJourney();
    const req = j.dialogueRequest('confucius', 'auto', '');
    const res = await processDialogue('auto', { agent_id: 'confucius', text: '', context: req.context }, ENV, PLAYER_KEY);
    const body = await res.json();
    expect(res.status).toBe(200);
    expect(body.result.action).toBe('walk');
    expect(body.result.walk_to).toBe('gate_center');
  });

  it('readJsonBody enforces size and JSON validity', async () => {
    const bad = await readJsonBody(new Request('https://x.test/api', { method: 'POST', body: '{bad' }));
    expect((await bad.error.json()).error).toBe('bad_request');
    const huge = await readJsonBody(new Request('https://x.test/api', { method: 'POST', body: JSON.stringify({ x: 'a'.repeat(40 * 1024) }) }));
    expect((await huge.error.json()).error).toBe('payload_too_large');
    const ok = await readJsonBody(new Request('https://x.test/api', { method: 'POST', body: '{"a":1}' }));
    expect(ok.body).toEqual({ a: 1 });
  });
});
