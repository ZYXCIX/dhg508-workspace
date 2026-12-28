// Cloudflare Pages Function logic (BYOK — bring your own key).
//
// The browser sends the player's own DeepSeek key in the X-DeepSeek-Key header
// for each dialogue request.  The Worker uses it only in memory for that one
// upstream call; it never reads a server/owner key, never logs or echoes the key.
import passages from '../../data/passages.json';
import skills from '../../data/skills.json';
import {
  buildDialogueRequest,
  estimateCostUsd,
  extractJsonObject,
  normalizeDialogueProposal,
} from './prompts.js';

const ALLOWED_ACTS = new Set(['gate', 'wilds', 'archive', 'go', 'river']);
const ALLOWED_AGENTS = new Set(['confucius', 'laozi']);
const MAX_BODY_BYTES = 32 * 1024;
const MAX_KEY_LENGTH = 200;

/** Public capability descriptor: this deployment never carries an owner key. */
function llmStatus(env) {
  const model = String(env?.DEEPSEEK_MODEL || 'deepseek-chat').trim() || 'deepseek-chat';
  const baseUrl = String(env?.DEEPSEEK_BASE_URL || 'https://api.deepseek.com').trim().replace(/\/+$/, '') || 'https://api.deepseek.com';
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

function json(status, payload) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}

function asStr(v, max) {
  return typeof v === 'string' ? v.slice(0, max) : '';
}

function normalizePlayerKey(raw) {
  const key = String(raw || '').trim();
  if (!key) return { error: 'missing', key: '' };
  if (key.length > MAX_KEY_LENGTH) return { error: 'too_long', key: '' };
  if (/\s/.test(key)) return { error: 'invalid', key: '' };
  return { error: '', key };
}

function keyError(status, error) {
  if (error === 'missing') {
    return json(401, {
      ok: false,
      error: 'missing_player_api_key',
      message: '请先在“自由对话”页输入你自己的 DeepSeek API Key（不会使用服务器端 Key）。',
      llm: status,
    });
  }
  return json(401, {
    ok: false,
    error: 'invalid_player_api_key',
    message: '玩家 DeepSeek API Key 格式无效，请检查后重新输入。',
    llm: status,
  });
}

function cleanContext(raw) {
  if (!raw || typeof raw !== 'object') throw new Error('缺少对话上下文。');
  const actId = asStr(raw.act_id, 16);
  if (!ALLOWED_ACTS.has(actId)) throw new Error('未知幕次。');
  const present = Array.isArray(raw.present) ? raw.present.slice(0, 12).map((s) => asStr(s, 80)) : [];
  const recent = Array.isArray(raw.recent) ? raw.recent.slice(-8).map((s) => asStr(s, 260)) : [];
  const walkTargets = Array.isArray(raw.walk_targets)
    ? raw.walk_targets.slice(0, 12).map((t) => ({ id: asStr(t?.id, 40), x: Number(t?.x) || 0, z: Number(t?.z) || 0, yaw: Number(t?.yaw) || 0, hint: asStr(t?.hint, 80) }))
    : [];
  const allowedActions = Array.isArray(raw.allowed_actions)
    ? raw.allowed_actions.filter((a) => ['speak', 'bow', 'remain_silent', 'walk'].includes(a)).slice(0, 4)
    : null;
  return {
    act_id: actId,
    act_name: asStr(raw.act_name, 60),
    place_name: asStr(raw.place_name, 80),
    place_id: asStr(raw.place_id, 40),
    present,
    ambient: asStr(raw.ambient, 600),
    recent,
    state_note: asStr(raw.state_note, 5000),
    allowed_actions: allowedActions,
    walk_targets: walkTargets,
  };
}

async function callDeepSeek(env, apiKey, messages, { temperature, maxTokens }) {
  const status = llmStatus(env);
  const endpoint = `${status.base_url}/chat/completions`;
  const body = {
    model: status.model,
    messages,
    temperature,
    max_tokens: maxTokens,
    response_format: { type: 'json_object' },
    stream: false,
  };
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 45_000);
  const started = Date.now();
  let resp;
  try {
    resp = await fetch(endpoint, {
      method: 'POST',
      headers: { Authorization: `Bearer ${apiKey}`, 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (err) {
    const error = new Error(`无法连接 DeepSeek API：${err?.message || err}`);
    error.code = 'upstream_unreachable';
    throw error;
  } finally {
    clearTimeout(timer);
  }
  const latencyMs = Math.round((Date.now() - started) * 10) / 10;
  if (!resp.ok) {
    // Never echo upstream error bodies (they are not needed and reduce leak surface).
    const error = new Error(resp.status === 401 || resp.status === 403
      ? 'DeepSeek API Key 无效、已过期或权限不足，请检查后重试。'
      : `DeepSeek 服务暂时不可用（HTTP ${resp.status}）。`);
    error.code = resp.status === 401 || resp.status === 403 ? 'invalid_player_api_key' : 'upstream_error';
    throw error;
  }
  const text = await resp.text();
  let payload;
  try { payload = JSON.parse(text); } catch {
    const error = new Error('DeepSeek 返回了非 JSON 响应。');
    error.code = 'upstream_error';
    throw error;
  }
  const choice = (payload.choices || [{}])[0];
  const rawContent = choice?.message?.content || '';
  const usage = payload.usage || {};
  return { payload, rawContent, usage, latencyMs, model: payload.model || status.model };
}

/** Testable core of POST /api/dialogue/:action (player key passed per request). */
export async function processDialogue(mode, body, env, playerKey = '') {
  const status = llmStatus(env);
  const keyCheck = normalizePlayerKey(playerKey);
  if (keyCheck.error) return keyError(status, keyCheck.error);

  const agentId = asStr(body?.agent_id, 20) || 'confucius';
  if (!ALLOWED_AGENTS.has(agentId)) return json(400, { ok: false, error: 'bad_request', message: '未知对话人物。', llm: status });
  if (mode !== 'reply' && mode !== 'auto') return json(404, { ok: false, error: 'not_found', message: '未知对话模式。', llm: status });
  const text = asStr(body?.text, 500).trim();
  if (mode === 'reply' && !text) return json(400, { ok: false, error: 'bad_request', message: '请输入要对先贤说的话。', llm: status });
  let ctx;
  try { ctx = cleanContext(body?.context); } catch (err) {
    return json(400, { ok: false, error: 'bad_request', message: err.message, llm: status });
  }
  const utterance = text.slice(0, 200);
  const req = buildDialogueRequest({
    agentId,
    actId: ctx.act_id,
    actName: ctx.act_name,
    placeName: ctx.place_name,
    placeId: ctx.place_id,
    present: ctx.present,
    ambient: ctx.ambient,
    recent: ctx.recent,
    playerUtterance: utterance,
    stateNote: ctx.state_note,
    mode,
    allowedActions: ctx.allowed_actions,
    walkTargets: ctx.walk_targets,
    passages,
    skills,
  });

  let ai;
  try {
    ai = await callDeepSeek(env, keyCheck.key, req.messages, { temperature: 0.6, maxTokens: 240 });
  } catch (err) {
    const code = err.code === 'invalid_player_api_key' ? 401 : 502;
    return json(code, {
      ok: false,
      error: err.code || 'upstream_error',
      message: err.message,
      llm: status,
    });
  }

  let proposal;
  try { proposal = extractJsonObject(ai.rawContent); } catch (err) {
    return json(502, { ok: false, error: 'bad_model_output', message: '模型答话不是合法 JSON，未写入对话。', llm: status });
  }
  const normalized = normalizeDialogueProposal(proposal, {
    mode,
    allowedActions: req.allowed_actions,
    walkTargets: req.walk_targets,
  });
  const costUsd = estimateCostUsd(ai.model, ai.usage);
  const usage = {
    prompt_tokens: Number(ai.usage.prompt_tokens || 0),
    completion_tokens: Number(ai.usage.completion_tokens || 0),
    total_tokens: Number(ai.usage.total_tokens || 0),
    prompt_cache_hit_tokens: Number(ai.usage.prompt_cache_hit_tokens || 0),
  };
  if (normalized.bad_terms.length) {
    return json(422, {
      ok: false,
      error: 'era_guard',
      message: `时代越界拦截：模型答话含前 518 年不存在的后世词汇（${normalized.bad_terms.join('、')}），已退回，请换个问法或重试。`,
      era_guard: { rejected: true, bad_terms: normalized.bad_terms },
      llm: status,
    });
  }
  const telemetry = {
    agent_id: agentId,
    scene: ctx.act_id,
    mode,
    provider: 'deepseek',
    model: ai.model,
    latency_ms: ai.latencyMs,
    usage,
    cost_usd: costUsd,
    retrieved_passages: req.retrieved_passages,
  };
  return json(200, {
    ok: true,
    result: {
      agent_id: agentId,
      reply: normalized.reply,
      action: normalized.action,
      walk_to: normalized.walk_to,
      mood: normalized.mood,
      thought: normalized.thought,
      telemetry,
    },
    llm: status,
  });
}

export function getLlmStatus(env) {
  return json(200, llmStatus(env));
}

export async function readJsonBody(request) {
  const length = Number(request.headers.get('content-length') || 0);
  if (length > MAX_BODY_BYTES) return { error: json(413, { ok: false, error: 'payload_too_large', message: '请求体过大。' }) };
  const text = await request.text();
  if (text.length > MAX_BODY_BYTES) return { error: json(413, { ok: false, error: 'payload_too_large', message: '请求体过大。' }) };
  try { return { body: text ? JSON.parse(text) : {} }; } catch {
    return { error: json(400, { ok: false, error: 'bad_request', message: '请求体不是合法 JSON。' }) };
  }
}
