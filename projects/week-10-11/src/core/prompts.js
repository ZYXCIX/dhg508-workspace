// Prompt construction, era-safe retrieval and output guards shared by the
// Cloudflare Worker and Vitest. Ported from code/agents.py.

export const SCENE_DIALOGUE_FORBIDDEN = [
  '论语', '道德经', '史记', '礼记', '庄子', '荀子', '孔子家语', '曾子问', '汉书', '艺文志',
  '东汉', '汉朝', '大汉', '道教', '佛教', '儒家', '道家', '西汉', '战国', '秦朝', '秦始皇',
  '逝者如斯', '礼失而求诸野', '五千言', '函谷关',
  '围棋', '棋经', '棋谱', '十诀', '烂柯', '九品', '当湖', '施襄夏', '范西屏', '黄龙士', '吴清源', '本因坊',
];

export const PRICING_PER_1M_USD = {
  'deepseek-chat': { input: 0.27, cache_hit: 0.07, output: 1.10 },
  'deepseek-reasoner': { input: 0.55, cache_hit: 0.14, output: 2.19 },
  'deepseek-flash': { input: 0.15, cache_hit: 0.04, output: 0.60 },
  default: { input: 0.30, cache_hit: 0.10, output: 1.20 },
};

export const MAX_PLAYER_TEXT = 200;

export function sanitizeSceneReply(reply) {
  const text = String(reply || '');
  const bad = SCENE_DIALOGUE_FORBIDDEN.filter((t) => text.includes(t));
  return { reply: text, bad };
}

export function extractJsonObject(rawText) {
  let cleaned = String(rawText || '').trim();
  cleaned = cleaned.replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '');
  try {
    const obj = JSON.parse(cleaned);
    if (obj && typeof obj === 'object' && !Array.isArray(obj)) return obj;
  } catch {
    // fall through to first {...} block
  }
  const match = cleaned.match(/\{[\s\S]*\}/);
  if (match) {
    try {
      const obj = JSON.parse(match[0]);
      if (obj && typeof obj === 'object' && !Array.isArray(obj)) return obj;
    } catch {
      // fall through
    }
  }
  throw new Error(`Model did not return valid JSON object: ${String(rawText || '').slice(0, 200)}`);
}

export function estimateCostUsd(model, usage = {}) {
  const rates = PRICING_PER_1M_USD[model] || PRICING_PER_1M_USD.default;
  const promptTokens = Number(usage.prompt_tokens || 0);
  const completionTokens = Number(usage.completion_tokens || 0);
  const cacheHit = Number(usage.prompt_cache_hit_tokens || 0);
  const cacheMiss = Number(usage.prompt_cache_miss_tokens ?? Math.max(0, promptTokens - cacheHit));
  const usd = (cacheHit * rates.cache_hit + cacheMiss * rates.input + completionTokens * rates.output) / 1_000_000;
  return Math.round(usd * 10_000_000) / 10_000_000;
}

const PLACE_BOOST_KEYWORDS = {
  gate_carriage: ['适周', '一乘车', '南宫敬叔', '年少好礼', '礼容', '车马', '竖子', '孔子'],
  courtyard: ['适周', '问礼', '吾从周', '礼', '仁', '君子'],
  archive_hall: ['守藏室', '丧礼', '日食', '宗庙', '史佚', '骄气', '送言', '道法自然', '上善若水', '见素抱朴', '守静', '不争', '知者不言', '礼者忠信之薄', '仁', '礼', '君子', '为政以德', '克己复礼', '大同', '小康', '自知者明'],
  ancestral_yard: ['金人', '三缄其口', '欹器', '宥坐之器', '慎言', '讷于言', '谦', '上善若水', '江海', '处下', '注水', '虚则欹', '中则正', '满则覆'],
  mingtang_wall: ['明堂', '墉画', '周公', '大同', '小康', '天下为公', '吾从周', '礼义为纪'],
  lucheng_gate: ['鲁', '南宫敬叔', '适周', '一乘车', '两马', '竖子', '年少好礼', '束脩', '送人以言', '礼'],
  wilds_song: ['宋不足征', '殷礼', '文献不足', '宋', '礼', '君子', '学'],
  wilds_zheng: ['天子失官', '学在四夷', '郯子', '四夷', '学', '礼', '吾从周'],
  wilds_ford: ['学在四夷', '文献不足', '礼', '水', '上善若水', '知者不言', '野'],
  go_court: ['博弈', '弈', '举棋不定', '君子无所争', '揖让', '游于艺', '不争', '上善若水', '处下', '礼'],
  river_bank: ['送人以言', '骄气', '多欲', '良贾深藏若虚', '犹龙', '上善若水', '不争', '逝者如斯', '礼'],
};

/**
 * Retrieve only passages marked era_accessible_to_agents=1.  The three blocked
 * later passages (PAS-11, PAS-35, PAS-36) can never enter the candidate list,
 * even if someone fills the perception with every blocked keyword.
 */
export function retrieveRelevantMemories(passages, perception, limit = 4) {
  const placeId = perception?.you?.current_place_id || '';
  const contextBlob = JSON.stringify([
    perception?.recent_audible_or_visible_events_here || [],
    perception?.surroundings?.objects_visible_here || [],
  ]);
  const boost = new Set(PLACE_BOOST_KEYWORDS[placeId] || []);
  const rows = (passages || [])
    .filter((r) => Number(r.era_accessible_to_agents) === 1)
    .slice()
    .sort((a, b) => String(a.passage_id).localeCompare(String(b.passage_id)));

  const scored = rows.map((r) => {
    const kws = Array.isArray(r.keywords) ? r.keywords : JSON.parse(r.keywords_json || '[]');
    let score = 0;
    for (const kw of kws) {
      if (contextBlob.includes(kw)) score += 2 + Math.min(kw.length, 7);
      if (boost.has(kw)) score += 4;
    }
    return { row: r, score };
  });
  scored.sort((a, b) => (b.score - a.score) || String(a.row.passage_id).localeCompare(String(b.row.passage_id)));
  const positive = scored.slice(0, limit).filter((x) => x.score > 0).map((x) => x.row);
  const chosen = positive.length ? positive : scored.slice(0, 2).map((x) => x.row);
  return chosen.map((r) => ({
    passage_id: r.passage_id,
    topic: r.topic,
    memory: r.agent_memory_summary,
  }));
}

export function buildPerception({ agentId, act_id, act_name, place_name, place_id, present, ambient, recent, state_note }) {
  return {
    turn: 0,
    you: { agent_id: agentId, current_place_id: place_id, current_place_name: place_name },
    surroundings: {
      ambient_description: ambient,
      people_here_with_you: present,
      objects_visible_here: [{ name: act_name, summary: state_note }],
    },
    recent_audible_or_visible_events_here: recent,
  };
}

export function buildDialogueRequest({
  agentId,
  actId,
  actName,
  placeName,
  placeId,
  present,
  ambient,
  recent,
  playerUtterance = '',
  stateNote = '',
  mode = 'reply',
  allowedActions = null,
  walkTargets = null,
  passages = [],
  skills = {},
}) {
  const skillInstructions = skills[agentId] || '';
  const perception = buildPerception({
    agentId,
    act_id: actId,
    act_name: actName,
    place_name: placeName,
    place_id: placeId,
    present,
    ambient,
    recent,
    state_note: stateNote,
  });
  const memories = retrieveRelevantMemories(passages, perception, 4);
  const targets = (walkTargets || []).map((t) => ({ ...t }));

  let roleRules;
  let allowed = [];
  if (mode === 'reply') {
    roleRules = '现在是玩家（南宫敬叔）当面对你说话。请以你的历史人格、口吻与思想直接作答：'
      + '先承接对方的话，再给一句有分量的回应。只输出 JSON：'
      + '{"reply": "你的答话（不超过 80 字）", "mood": "平静|思量|柔和|严峻|怅然|欣然", '
      + '"action": "speak|bow|remain_silent"}。若对方失礼或所问不合时宜，可选择 remain_silent，但仍给出简短 reply 说明。';
  } else {
    allowed = (allowedActions || ['speak', 'bow', 'remain_silent']).filter((a) => ['speak', 'bow', 'remain_silent', 'walk'].includes(a));
    if (!allowed.length) allowed = ['speak', 'remain_silent'];
    const wtxt = targets.length ? targets.map((t) => `${t.id}=${t.hint || t.id}`).join('；') : '';
    let actionDesc = 'speak=说一句；bow=作揖；remain_silent=沉默';
    if (allowed.includes('walk')) actionDesc += `；walk=起身走到别处（务必在 walk_to 填一个地点编号：${wtxt}）`;
    const walkField = allowed.includes('walk') ? ', "walk_to": "地点编号（仅 action=walk 时填）"' : '';
    roleRules = '此刻没有玩家提问，请你按自己的性情与当前场景自主行动一次，只从这些动作中选一个：' + allowed.join('、') + '。'
      + `${actionDesc}。若你正在对弈/观弈（已入席），则以交谈、作揖或默然为主，不可离席。`
      + '只输出 JSON：'
      + '{"action": "' + allowed.join('|') + '", "reply": "台词或心声（不超过 80 字）", '
      + '"mood": "平静|思量|柔和|严峻|怅然|欣然", "thought": "一句行动理由"' + walkField + '}。';
  }

  let goPhilosophyRule = '';
  if (actId === 'go') {
    goPhilosophyRule = '5. 【对弈论道】你此刻正与对方隔着一张十九道棋枰对弈（老聃执白、孔丘执黑；南宫敬叔在东席观弈）。'
      + '这盘棋开局四枚座子（黑白各二），白先，共四十三手；棋局正由你们二人一子一子下出。'
      + '无论玩家问你什么，或你自主发言，都要以对局者的身份扣住当前盘面（对弈进度、黑白子数、提子数、最近落点与最近评语）来谈“弈之道”，'
      + '并且只从你本人的思想出发：\n'
      + '   - 孔丘：以“君子无所争，必也射乎！揖让而升，下而饮，其争也君子”“志于道，据于德，依于仁，游于艺”'
      + '“饱食终日，无所用心，不有博弈者乎？为之，犹贤乎已”为底色——弈中有争，但争须有节、有礼、可游可习；重揖让、重反己、重学而不厌。\n'
      + '   - 老聃：以“上善若水，水善利万物而不争”“夫唯不争，故无尤”“柔弱胜刚强”“知其雄，守其雌”“为道日损”'
      + '“多言数穷，不如守中”为底色——弈中不必争先，处下、守柔、留余、不轻提子、不轻启争；重不言之教。\n'
      + '   - 你们可以互相应答、引眼前盘面为喻、就“争/不争”彼此商量甚至温和驳难；但不要把对方写成后世道家/儒家教主，'
      + '也不要谈后世棋经、棋品、九品、国手（称“弈”，不要说“围棋”）。\n';
  }

  const systemPrompt = `${skillInstructions}\n\n`
    + '【五幕行旅 · 场景对话规则】\n'
    + `1. 你此刻身处「${actName}」—「${placeName}」。只可谈论当前场景中你能看见、听见的人与物，不可假装知道别处的事。\n`
    + '2. 对话可以超出史书记载自由延伸，但必须符合你的历史人格与著作思想：'
    + '孔丘——祖述周礼、克己复礼、忠恕、好学敏求、入太庙每事问、和而不同、讷言敏行、知其不可而为之；'
    + '老聃——道法自然、上善若水、处下不争、见素抱朴、致虚守静、知者不言、慈俭不敢为天下先。\n'
    + '3. 绝对禁止说出后世书名、后世人物/朝代名或秦汉以后才有的词（如《论语》《道德经》《史记》《礼记》《汉书》等）。'
    + '也不要引用后世才凝练的“逝者如斯”“礼失而求诸野”。\n'
    + '4. 用先秦人物的口吻说简短的话（80 字以内），不要写现代网络语、不要谈“模拟/游戏/玩家/AI/系统/证据等级”。\n'
    + `${goPhilosophyRule}\n`
    + `【输出格式】\n${roleRules}\n只输出一个合法 JSON 对象，不要 Markdown 代码块或解释。`;

  const userPayload = {
    historical_memories_recalled: memories,
    act_name: actName,
    place: placeName,
    present,
    ambient,
    recent_events: recent.slice(-6),
    scene_state: stateNote,
    player_says: mode === 'reply' ? playerUtterance : '',
  };
  if (mode === 'auto') {
    userPayload.allowed_auto_actions = allowed;
    if (targets.length) userPayload.walk_targets = targets.map((t) => ({ id: t.id, hint: t.hint || '' }));
  }
  return {
    system_prompt: systemPrompt,
    user_payload: userPayload,
    messages: [
      { role: 'system', content: systemPrompt },
      { role: 'user', content: JSON.stringify(userPayload) },
    ],
    retrieved_passages: memories.map((m) => m.passage_id),
    allowed_actions: mode === 'auto' ? allowed : null,
    walk_targets: targets,
  };
}

/**
 * Parse and validate the model's JSON proposal. Throws an EraBoundaryError-ish
 * object when a forbidden later-era term appears, so the Worker can return 422
 * and the browser never receives the rejected wording.
 */
export function normalizeDialogueProposal(proposal, { mode, allowedActions, walkTargets }) {
  const replyText = String(proposal.reply || proposal.utterance || '').trim().replace(/\s+/g, ' ').slice(0, 120);
  let action = String(proposal.action || 'speak').trim().toLowerCase();
  const validAuto = new Set(allowedActions || ['speak', 'bow', 'remain_silent']);
  if (mode !== 'auto') {
    if (!['speak', 'bow', 'remain_silent'].includes(action)) action = 'speak';
  } else if (!validAuto.has(action)) {
    action = 'speak';
  }
  let walkTo = String(proposal.walk_to || proposal.target || '').trim();
  const validWalk = new Set((walkTargets || []).map((t) => t.id));
  if (action === 'walk' && !validWalk.has(walkTo)) {
    action = 'speak';
    walkTo = '';
  }
  if (action !== 'walk') walkTo = '';
  const mood = String(proposal.mood || '平静').trim().slice(0, 8);
  const thought = String(proposal.thought || '').trim().slice(0, 120);
  const checked = sanitizeSceneReply(replyText);
  return {
    reply: replyText || '（默然良久）',
    action,
    walk_to: walkTo,
    mood,
    thought,
    bad_terms: checked.bad,
    raw_reply: replyText,
  };
}
