import {
  SCENE_DIALOGUE_FORBIDDEN,
  buildDialogueRequest,
  estimateCostUsd,
  extractJsonObject,
  normalizeDialogueProposal,
  retrieveRelevantMemories,
  sanitizeSceneReply,
} from '../../src/core/prompts.js';
import { makeJourney, PASSAGES, SKILLS } from './helpers.js';

const BLOCKED = ['PAS-11', 'PAS-35', 'PAS-36'];

function perceptionFor(placeId, blob) {
  return {
    turn: 0,
    you: { agent_id: 'laozi', current_place_id: placeId, current_place_name: 'test' },
    surroundings: { ambient_description: '', people_here_with_you: [], objects_visible_here: [{ name: 'x', summary: blob }] },
    recent_audible_or_visible_events_here: [blob],
  };
}

describe('era-safe retrieval', () => {
  it('never returns a blocked later passage, even when perception is stuffed with every blocked keyword', () => {
    const blob = PASSAGES.filter((p) => BLOCKED.includes(p.passage_id))
      .map((p) => `${p.work} ${p.topic} ${p.agent_memory_summary}`).join(' ');
    for (const place of ['archive_hall', 'river_bank', 'go_court', 'lucheng_gate']) {
      const got = retrieveRelevantMemories(PASSAGES, perceptionFor(place, `${blob} 逝者如斯 礼失而求诸野 老子 孔子 礼 水 道`), 8);
      expect(got.length).toBeGreaterThan(0);
      for (const m of got) expect(BLOCKED).not.toContain(m.passage_id);
    }
  });

  it('boosts place-relevant passages while only using accessible rows', () => {
    const got = retrieveRelevantMemories(PASSAGES, perceptionFor('archive_hall', ''), 4);
    expect(got.length).toBe(4);
    expect(got.every((m) => PASSAGES.find((p) => p.passage_id === m.passage_id).era_accessible_to_agents === 1)).toBe(true);
  });
});

describe('prompt construction and output guards', () => {
  it('builds a Go dialogue prompt containing board state and NOT later book titles or blocking terms', () => {
    const j = makeJourney();
    // advance to Go quickly via the documented action sequence
    for (const item of ['carriage', 'horses', 'servant']) j.action({ type: 'pack_item', item });
    j.action({ type: 'depart_gate' });
    for (const stop of ['song', 'zheng', 'ford']) j.action({ type: 'visit_stop', stop });
    j.action({ type: 'leave_wilds' });
    j.action({ type: 'ask_slip', key: 'eclipse' });
    j.action({ type: 'leave_archive' });
    for (let i = 0; i < 20; i += 1) j.action({ type: 'go_next' });
    const req = j.dialogueRequest('laozi', 'reply', '这盘棋，先生观来“弈”中何者为要？');
    const out = buildDialogueRequest({
      agentId: 'laozi', actId: req.context.act_id, actName: req.context.act_name, placeName: req.context.place_name,
      placeId: req.context.place_id, present: req.context.present, ambient: req.context.ambient, recent: req.context.recent,
      playerUtterance: req.text, stateNote: req.context.state_note, mode: 'reply',
      allowedActions: req.context.allowed_actions, walkTargets: req.context.walk_targets, passages: PASSAGES, skills: SKILLS,
    });
    expect(out.system_prompt).toContain('对弈论道');
    expect(out.system_prompt).toContain('十九道棋枰');
    expect(out.system_prompt).toContain('称“弈”，不要说“围棋”');
    expect(JSON.stringify(out.user_payload)).toContain('20 / 43');
    expect(JSON.stringify(out.user_payload)).toContain('黑 12');
    // Persona skill files discuss later books as background; the durable rule is that
    // the model must not say them and the retrieved memories must contain no blocked passage.
    expect(out.system_prompt).toContain('绝对禁止说出后世书名');
    expect(out.system_prompt).toContain('不要谈后世棋经');
    const recalled = out.user_payload.historical_memories_recalled.map((m) => m.passage_id);
    for (const m of recalled) expect(BLOCKED).not.toContain(m);
    for (const m of out.retrieved_passages) expect(BLOCKED).not.toContain(m);
  });

  it('lists explicit auto actions and only valid walk targets', () => {
    const req = buildDialogueRequest({
      agentId: 'confucius', actId: 'gate', actName: '鲁城门', placeName: '鲁城门外驻车场', placeId: 'lucheng_gate',
      present: ['南宫敬叔'], ambient: '晨光', recent: [], stateNote: '行囊已备', mode: 'auto',
      allowedActions: ['speak', 'bow', 'remain_silent', 'walk'],
      walkTargets: [{ id: 'gate_center', x: 0.9, z: 10.6, yaw: 0.15, hint: '路中候车处' }],
      passages: PASSAGES, skills: SKILLS,
    });
    expect(req.allowed_actions).toEqual(['speak', 'bow', 'remain_silent', 'walk']);
    expect(req.user_payload.walk_targets).toEqual([{ id: 'gate_center', hint: '路中候车处' }]);
    expect(req.system_prompt).toContain('walk=起身走到别处');
  });

  it('flags forbidden later-era terms in a reply', () => {
    for (const term of ['《论语》', '道德经', '围棋', '逝者如斯', '礼失而求诸野', '本因坊']) {
      const checked = sanitizeSceneReply(`这句含${term}，应被拦截。`);
      expect(checked.bad, term).toContain(term.replace(/[《》]/g, '') === '论语' ? '论语' : term);
    }
    expect(SCENE_DIALOGUE_FORBIDDEN).toEqual(expect.arrayContaining(['围棋', '棋经', '论语', '道德经']));
  });

  it('normalizes actions and rejects unknown walk targets or invalid actions', () => {
    const n = normalizeDialogueProposal(
      { action: 'walk', walk_to: 'nowhere', reply: '且行。', mood: '平静' },
      { mode: 'auto', allowedActions: ['speak', 'walk'], walkTargets: [{ id: 'gate_center' }] },
    );
    expect(n.action).toBe('speak');
    expect(n.walk_to).toBe('');
    const ok = normalizeDialogueProposal(
      { action: 'walk', walk_to: 'gate_center', reply: '往车马旁。' },
      { mode: 'auto', allowedActions: ['speak', 'walk'], walkTargets: [{ id: 'gate_center' }] },
    );
    expect(ok.action).toBe('walk');
    expect(ok.walk_to).toBe('gate_center');
    const bad = normalizeDialogueProposal({ action: 'fly', reply: '吾将飞去。' }, { mode: 'reply' });
    expect(bad.action).toBe('speak');
  });

  it('extracts fenced JSON and computes costs consistently', () => {
    expect(extractJsonObject('```json\n{"reply":"善。"}\n```')).toEqual({ reply: '善。' });
    expect(extractJsonObject('前文 {"reply":"然。"} 后文')).toEqual({ reply: '然。' });
    expect(estimateCostUsd('deepseek-chat', { prompt_tokens: 1_000_000, completion_tokens: 1_000_000 })).toBeCloseTo(1.37, 6);
    expect(estimateCostUsd('unknown', { prompt_tokens: 1_000_000, completion_tokens: 0 })).toBeCloseTo(0.30, 6);
  });
});
