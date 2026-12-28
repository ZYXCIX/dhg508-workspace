// Browser-side API adapter for the static Cloudflare build (BYOK dialogue).
//
// The original site talked to a stateful Python server.  Here the deterministic
// five-act engine runs inside the visitor's browser (each visitor has an
// independent session), while optional DeepSeek dialogue is forwarded by a
// same-origin Cloudflare Pages Function using the player's OWN key supplied in
// the X-DeepSeek-Key request header.  This deployment carries no owner key.

import { Journey } from '../core/journey.js';

export const FALLBACK_LLM = {
  configured: false,
  mode: 'byok',
  player_key_required: true,
  provider: 'deepseek',
  active_provider: null,
  model: 'deepseek-chat',
  base_url: 'https://api.deepseek.com',
  deepseek: { has_key: false, model: 'deepseek-chat', base_url: 'https://api.deepseek.com' },
};

function jsonResponse(status, payload) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}

function normalizeLlm(raw) {
  const model = (raw && raw.model) || 'deepseek-chat';
  const baseUrl = (raw && raw.base_url) || 'https://api.deepseek.com';
  return {
    configured: false,
    mode: 'byok',
    player_key_required: true,
    provider: 'deepseek',
    active_provider: null,
    model,
    base_url: baseUrl,
    deepseek: { has_key: false, model, base_url: baseUrl },
  };
}

function headerValue(headers, name) {
  if (!headers) return '';
  if (typeof headers.get === 'function') return String(headers.get(name) || '');
  const wanted = name.toLowerCase();
  for (const [k, v] of Object.entries(headers)) {
    if (k.toLowerCase() === wanted) return String(v || '');
  }
  return '';
}

export async function createStaticBackend({ fetchImpl, baseUrl = '' } = {}) {
  const nativeFetch = fetchImpl || globalThis.fetch.bind(globalThis);
  const asset = (path) => `${baseUrl}${path}`;
  const [evidence, journeyData, importedGame, llmStatus] = await Promise.all([
    nativeFetch(asset('/data/evidence.json')).then((r) => r.json()),
    nativeFetch(asset('/data/journey_data.json')).then((r) => r.json()),
    nativeFetch(asset('/data/imported_game.json')).then((r) => r.json()),
    nativeFetch(asset('/api/dialogue/status')).then(async (r) => (r.ok ? r.json() : null)).catch(() => null),
  ]);
  const journey = new Journey({ elements: journeyData.elements, importedGame, acts: journeyData.acts || [] });
  return {
    journey,
    evidence,
    journeyData,
    llm: normalizeLlm(llmStatus),
    logs: [],
    nativeFetch,
    baseUrl,
  };
}

export function installStaticApi(win = globalThis) {
  const nativeFetch = win.fetch.bind(win);
  const baseUrl = '';
  let backendPromise = null;
  const getBackend = () => {
    if (!backendPromise) backendPromise = createStaticBackend({ fetchImpl: nativeFetch, baseUrl });
    return backendPromise;
  };

  const logsSummary = (backend) => {
    let totalTokens = 0;
    let totalCost = 0;
    for (const rec of backend.logs) {
      totalTokens += Number(rec.usage?.total_tokens || 0);
      totalCost += Number(rec.cost_usd || 0);
    }
    return {
      total_calls: backend.logs.length,
      total_tokens: totalTokens,
      total_cost_usd: Number(totalCost.toFixed(7)),
      log_file: 'browser-session://api-calls',
      recent_calls: backend.logs.slice(-5).reverse(),
    };
  };

  const llmPayload = (backend) => ({
    llm: backend.llm,
    logs_summary: logsSummary(backend),
    last_dialogue_telemetry: {},
    last_agent_telemetry: {},
  });

  const statePayload = (backend) => ({ ok: true, state: backend.journey.snapshot(), ...llmPayload(backend) });

  const pushTelemetry = (backend, telemetry) => {
    if (!telemetry) return;
    backend.logs.push({
      usage: telemetry.usage || {},
      cost_usd: telemetry.cost_usd || 0,
      retrieved_passages: telemetry.retrieved_passages || [],
      model: telemetry.model || backend.llm.model,
      scene: telemetry.scene,
      mode: telemetry.mode,
    });
  };

  async function handleDialogue(backend, mode, body, playerKey) {
    const key = String(playerKey || '').trim();
    if (!key) {
      return jsonResponse(401, {
        ok: false,
        error: 'missing_player_api_key',
        message: '请先在“自由对话”页输入你自己的 DeepSeek API Key（不会使用服务器端 Key）。',
        llm: backend.llm,
      });
    }
    const agentId = body.agent_id || 'confucius';
    const text = body.text || '';
    let request;
    try {
      request = backend.journey.dialogueRequest(agentId, mode, text);
    } catch (err) {
      return jsonResponse(400, { ok: false, error: 'bad_request', message: err.message, llm: backend.llm });
    }
    let response;
    try {
      response = await nativeFetch(`${baseUrl}/api/dialogue/${mode === 'reply' ? 'say' : 'auto'}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-DeepSeek-Key': key },
        body: JSON.stringify(request),
      });
    } catch {
      return jsonResponse(503, {
        ok: false,
        error: 'dialogue_unavailable',
        message: '对话服务暂不可用：请确认已通过 Cloudflare Pages 部署并打开网络后重试。',
        llm: backend.llm,
      });
    }
    let payload = null;
    try { payload = await response.json(); } catch { payload = null; }
    if (!response.ok || !payload || !payload.result) {
      if (payload && payload.llm) backend.llm = normalizeLlm(payload.llm);
      if (response.status === 404) {
        return jsonResponse(503, {
          ok: false,
          error: 'dialogue_unavailable',
          message: '对话服务暂不可用：请通过 Cloudflare Pages 部署后使用（本地纯静态预览不包含对话 Function）。',
          llm: backend.llm,
        });
      }
      return jsonResponse(response.status || 502, payload || {
        ok: false, error: 'server_error', message: '对话服务返回异常。', llm: backend.llm,
      });
    }
    const result = backend.journey.applyDialogueResult(agentId, mode, text, payload.result);
    pushTelemetry(backend, result.telemetry);
    return jsonResponse(200, { result, state: backend.journey.snapshot(), ...llmPayload(backend) });
  }

  async function routeBackend(backend, url, init = {}) {
    const method = String(init.method || 'GET').toUpperCase();
    const parsed = new URL(url, win.location ? win.location.origin : 'http://localhost');
    const path = parsed.pathname;
    let body = {};
    if (init.body) {
      try { body = JSON.parse(init.body); } catch {
        return jsonResponse(400, { ok: false, error: 'bad_request', message: '请求体不是合法 JSON。' });
      }
    }

    if (path === '/api/journey/state') return jsonResponse(200, statePayload(backend));
    if (path === '/api/evidence') return jsonResponse(200, backend.evidence);
    if (path === '/api/meta') {
      return jsonResponse(200, {
        meta: backend.evidence.meta,
        world: backend.journey.world.snapshot(),
        ledger_summary: { ...logsSummary(backend), recent_calls: undefined },
        ...llmPayload(backend),
      });
    }
    if (path === '/api/logs') {
      const limit = Math.min(200, Math.max(1, Number(parsed.searchParams.get('limit') || 40)));
      return jsonResponse(200, { ...logsSummary(backend), recent_calls: backend.logs.slice(-limit).reverse() });
    }
    if (path === '/api/journey/reset') {
      backend.journey.action({ type: 'reset' });
      return jsonResponse(200, { result: { ok: true, message: '已重置五幕行旅。', card: null, transition: 1 }, state: backend.journey.snapshot(), ...llmPayload(backend) });
    }
    if (path === '/api/journey/action') {
      if (!body || typeof body !== 'object') return jsonResponse(400, { ok: false, error: 'bad_request', message: '请求体必须为 JSON 对象。' });
      const normalized = body.action && !body.type ? { ...body, type: body.action } : body;
      const result = backend.journey.action(normalized);
      return jsonResponse(200, { result, state: backend.journey.snapshot(), ...llmPayload(backend) });
    }
    if (path === '/api/dialogue/say' || path === '/api/dialogue/auto') {
      if (method !== 'POST') return jsonResponse(405, { ok: false, error: 'method_not_allowed', message: '请使用 POST。' });
      const playerKey = headerValue(init.headers, 'X-DeepSeek-Key');
      return handleDialogue(backend, path.endsWith('/say') ? 'reply' : 'auto', body, playerKey);
    }
    return null;
  }

  if (win.fetch && !win.fetch.__staticPatched) {
    const patched = async (input, init) => {
      const url = typeof input === 'string' ? input : input && input.url;
      if (typeof url === 'string' && new URL(url, win.location ? win.location.origin : 'http://localhost').pathname.startsWith('/api/')) {
        const backend = await getBackend();
        const res = await routeBackend(backend, url, init || {});
        if (res) return res;
      }
      return nativeFetch(input, init);
    };
    patched.__staticPatched = true;
    win.fetch = patched;
  }
  win.__staticBackend = () => getBackend();
  return getBackend;
}

export { jsonResponse };
