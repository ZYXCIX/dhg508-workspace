// Five-act journey state machine, ported from code/journey.py for the static
// Cloudflare build.  This module is pure logic: no DOM, no network, no storage.

import { BLACK, EMPTY, WHITE, boardSummary, tryMove } from './go.js';
import { PLACES, WorldSim } from './world.js';

export const TIER_ZH = { evidenced: '据', inferred: '推', invented: '设' };
export const ACT_IDS = { 1: 'gate', 2: 'wilds', 3: 'archive', 4: 'go', 5: 'river' };
export const AGENT_NAMES = { confucius: '孔丘', laozi: '老聃', servant: '竖子' };
export const ACT_NAMES = { 1: '鲁城门', 2: '宋郑之野', 3: '周守藏室', 4: '庭院弈棋', 5: '洛邑河边' };
export const ACT_AGENTS = { 1: ['confucius'], 2: ['confucius'], 3: ['laozi', 'confucius'], 4: ['laozi', 'confucius'], 5: ['laozi', 'confucius'] };

export const GATE_ITEMS = {
  carriage: { name: '一乘车', required: true, node: 'obj_lu_carriage', element: 'gate-carriage', sub: '鲁君所赐 · 独辀双轮' },
  horses: { name: '两马', required: true, node: 'obj_lu_carriage', element: 'gate-carriage', sub: '驾独辀车 · 二褐马' },
  servant: { name: '一竖子', required: true, node: 'char_servant', element: 'gate-carriage', sub: '侍御守车 · 随行' },
  slips: { name: '礼简', required: false, node: 'obj_pack_slips', element: 'gate-kit', sub: '路上温习 · 推' },
  xiu: { name: '束脩', required: false, node: 'obj_pack_xiu', element: 'gate-kit', sub: '贽礼 · 设' },
  rain: { name: '蓑衣', required: false, node: 'obj_pack_rain', element: 'gate-kit', sub: '野行备雨 · 设' },
};

export const WILDS_STOPS = {
  song: {
    element: 'wilds-song', node: 'place_wilds_song', name: '宋之野 · 社树', tier: 'inferred',
    quote: '夏禮，吾能言之，杞不足徵也；殷禮，吾能言之，宋不足徵也。文獻不足故也。',
    gloss: '孔子说：殷礼我能讲，但宋国已拿不出足够证据来核对——不是没有记忆，是文献不足。',
    source_label: '《论语·八佾》3.9',
    note: '把“社树下的追忆”复原成可停靠的一站，是根据文本所作的推论。',
  },
  zheng: {
    element: 'wilds-zheng', node: 'place_wilds_zheng', name: '郑之野 · 乡校', tier: 'inferred',
    quote: '天子失官，學在四夷，猶信。',
    gloss: '前525年，孔子向郯子学古官名后说：天子那里失了职官之学，学问散在四方——原来是真的。',
    source_label: '《左传·昭公十七年》',
    note: '“乡校里还留着旧仪”是推论；郑地乡校场景本身无直接记载。',
  },
  ford: {
    element: 'wilds-ford', node: 'place_wilds_ford', name: '野渡 · 残简', tier: 'invented',
    quote: '仲尼有言：「禮失而求諸野。」',
    gloss: '东汉班固在《汉书·艺文志》里引的这句话，是对“野中有礼”的后世总结。',
    source_label: '《汉书·艺文志》（东汉，约公元1世纪）',
    note: '若把它写成前518年的现场口号就是时代错置；这里只作为“后世回响”卡，不进入角色之口。',
    later_echo: true,
  },
};

export const SLIP_KEYS = ['eclipse', 'masters', 'shiyi', 'boqin'];
export const SAYING_KEYS = ['pride', 'hidden', 'words'];

export const GO_QUOTES = {
  confucius: [
    { t: '君子無所爭，必也射乎！揖讓而升，下而飲，其爭也君子。', s: '《论语·八佾》3.7' },
    { t: '不有博弈者乎？為之，猶賢乎已。', s: '《论语·阳货》17.22' },
    { t: '志於道，據於德，依於仁，游於藝。', s: '《论语·述而》7.6' },
  ],
  laozi: [
    { t: '上善若水。水善利萬物而不爭。', s: '《道德经》第8章（思想底色）' },
    { t: '夫唯不爭，故無尤。', s: '《道德经》第8章（思想底色）' },
    { t: '柔弱勝剛強。', s: '《道德经》第78章（思想底色）' },
  ],
};

export const ACT_NODE_MAPS = {
  gate: {
    place_lucheng_gate: { element: 'gate-place', label: '鲁城门与驻车场', hint: '推 · 点击查证' },
    obj_lu_carriage: { element: 'gate-carriage', label: '鲁君所赐一乘车两马', hint: '据 · 点击查证' },
    obj_pack_slips: { element: 'gate-kit', label: '行囊 · 礼简', hint: '设 · 点击查看' },
    obj_pack_xiu: { element: 'gate-kit', label: '行囊 · 束脩', hint: '设 · 点击查看' },
    obj_pack_rain: { element: 'gate-kit', label: '行囊 · 蓑衣', hint: '设 · 点击查看' },
    char_confucius: { element: 'person:confucius', label: '孔丘（夫子）', hint: '据 · 点击查证' },
    char_servant: { element: 'person:servant', label: '御车竖子', hint: '据 · 点击查证' },
  },
  wilds: {
    place_wilds_song: { element: 'wilds-song', label: '宋之野 · 社树', hint: '推 · 点击记下见闻' },
    place_wilds_zheng: { element: 'wilds-zheng', label: '郑之野 · 乡校', hint: '推 · 点击记下见闻' },
    place_wilds_ford: { element: 'wilds-ford', label: '野渡 · 残简', hint: '设 · 点击记下见闻' },
    obj_wilds_ford_slips: { element: 'wilds-ford', label: '野渡残简', hint: '设 · 点击记下见闻' },
    char_confucius: { element: 'person:confucius', label: '孔丘（同行）', hint: '据 · 点击查证' },
  },
  luoyi: {
    place_courtyard: { element: 'place:courtyard', label: '成周礼院中庭', hint: '设 · 点击查证' },
    obj_courtyard_pine: { element: 'object:courtyard_pine', label: '中庭古柏与石础', hint: '设 · 点击查证' },
    place_gate_carriage: { element: 'place:gate_carriage', label: '院门车马处', hint: '推 · 点击查证' },
    obj_lu_carriage: { element: 'object:lu_carriage', label: '鲁君所赐一乘车两马', hint: '据 · 点击查证' },
    place_archive_hall: { element: 'archive-place', label: '周守藏室', hint: '据 · 点击查证' },
    obj_bamboo_slips: { element: 'archive-shelf', label: '守藏室竹简木架', hint: '推 · 点击查证' },
    obj_writing_desk: { element: 'archive-shelf', label: '守藏室漆几案', hint: '推 · 点击查证' },
    obj_slip_eclipse: { element: 'archive-eclipse', label: '日食止柩', hint: '据 · 点击请问老聃' },
    obj_slip_masters: { element: 'archive-masters', label: '迁主必跸', hint: '据 · 点击请问老聃' },
    obj_slip_shiyi: { element: 'archive-shiyi', label: '史佚用棺', hint: '据 · 点击请问老聃' },
    obj_slip_boqin: { element: 'archive-boqin', label: '伯禽金革', hint: '据 · 点击请问老聃' },
    place_ancestral_yard: { element: 'place:ancestral_yard', label: '太祖后稷庙右阶', hint: '据 · 点击查证' },
    obj_golden_man: { element: 'object:golden_man', label: '三缄其口金人', hint: '据 · 点击查证' },
    obj_yiqi_vessel: { element: 'object:yiqi_vessel', label: '宥坐欹器', hint: '推 · 可注水' },
    place_mingtang_wall: { element: 'place:mingtang_wall', label: '明堂四门墉画廊', hint: '据 · 点击查证' },
    obj_mingtang_murals: { element: 'object:mingtang_murals', label: '明堂四门墉画', hint: '据 · 点击查证' },
    char_confucius: { element: 'person:confucius', label: '孔丘', hint: '据 · 点击查证' },
    char_laozi: { element: 'person:laozi', label: '老聃（守藏室之史）', hint: '据 · 点击查证' },
    char_servant: { element: 'person:servant', label: '御车竖子', hint: '据 · 点击查证' },
    obj_go_board: { element: 'go-style', label: '十九道棋枰（对弈）', hint: '推/设 · 点击观弈' },
  },
  river: {
    place_river_bank: { element: 'river-bank', label: '洛邑河边', hint: '推 · 点击查证' },
    obj_river_sayings: { element: 'river-words', label: '临别赠言（三简）', hint: '据/设 · 点击选一句带走' },
    char_confucius: { element: 'person:confucius', label: '孔丘', hint: '据 · 点击查证' },
    char_laozi: { element: 'person:laozi', label: '老聃', hint: '据 · 点击查证' },
    char_servant: { element: 'person:servant', label: '御车竖子', hint: '据 · 点击查证' },
  },
};

export const STAGE_INIT = {
  gate: {
    confucius: { pos: [1.5, 0.0, 8.0], yaw: 0.14, pose: 'idle' },
    servant: { pos: [-1.5, 0.0, 11.0], yaw: -0.66, pose: 'idle' },
  },
  wilds: { confucius: { pos: [2.6, 0.0, 11.6], yaw: 0.21, pose: 'idle' } },
  archive: {
    laozi: { pos: [0.0, 0.79375, -8.9], yaw: 0.0, pose: 'idle' },
    confucius: { pos: [1.55, 0.79375, -8.35], yaw: -1.91, pose: 'idle' },
  },
  go: {
    laozi: { pos: [3.05, 0.0, 0.06], yaw: 1.5708, pose: 'idle' },
    confucius: { pos: [6.2, 0.0, 2.75], yaw: -2.2, pose: 'idle' },
  },
  river: {
    laozi: { pos: [-1.5, 0.0, 7.5], yaw: -0.05, pose: 'idle' },
    confucius: { pos: [1.7, 0.0, 7.7], yaw: 0.07, pose: 'idle' },
    servant: { pos: [4.0, 0.0, 10.6], yaw: -0.31, pose: 'idle' },
  },
};

export const GO_SEATS = {
  laozi: { pos: [4.6, 0.06, 0.06], yaw: 0.0 },
  confucius: { pos: [4.6, 0.06, 1.34], yaw: 3.14159265 },
};

export const PLACE_GESTURE_DUR = 1.45;
export const CAPTURE_EXTRA_DUR = 1.10;
export const REACT_GESTURE_DELAY = 0.80;
export const REACT_SPEAK_DUR = 0.95;
export const REACT_NOD_DUR = 0.55;

export const VISITOR_ANCHORS = {
  gate: [0.4, 17.0], wilds: [0.0, 16.5], archive: [0.35, -4.0], go: [8.05, 0.7], river: [0.0, 12.0],
};

export const AUTO_WALK_TARGETS = {
  gate: {
    confucius: [
      { id: 'gate_center', x: 0.9, z: 10.6, yaw: 0.15, hint: '路中候车处（面向门外）' },
      { id: 'gate_by_carriage', x: -1.3, z: 9.0, yaw: -1.15, hint: '车马旁（细看车舆）' },
      { id: 'gate_step', x: 2.4, z: 7.0, yaw: -0.3, hint: '城门阶前（望城楼）' },
    ],
  },
  wilds: {
    confucius: [
      { id: 'wilds_road_south', x: 0.9, z: 13.4, yaw: 0.1, hint: '路口南端（等候同行）' },
      { id: 'wilds_road_mid', x: 0.8, z: 7.6, yaw: 0.3, hint: '三岔路口（望乡校与社树）' },
      { id: 'wilds_road_north', x: 0.6, z: 2.4, yaw: 0.0, hint: '北去洛邑的土路' },
      { id: 'wilds_song_view', x: -5.4, z: 11.4, yaw: -2.2, hint: '社树前（望坛树）' },
      { id: 'wilds_zheng_view', x: 5.3, z: 4.9, yaw: 2.47, hint: '乡校阶前' },
      { id: 'wilds_ford_view', x: 0.6, z: -7.2, yaw: 3.1416, hint: '野渡桥头' },
    ],
  },
  archive: {
    laozi: [
      { id: 'archive_desk', x: 0.0, z: -8.9, yaw: 0.0, hint: '漆案后主位（面向来客）' },
      { id: 'archive_rack', x: 0.0, z: -9.85, yaw: 3.1416, hint: '竹简木架前（背身理简）' },
      { id: 'archive_east', x: 1.6, z: -8.9, yaw: -1.1, hint: '堂东侧（与孔丘论礼）' },
    ],
    confucius: [
      { id: 'archive_beside_desk', x: 1.9, z: -8.2, yaw: -1.92, hint: '案侧侍立（面向老聃）' },
      { id: 'archive_center', x: 0.2, z: -6.9, yaw: 0.0, hint: '堂中（面对漆案）' },
      { id: 'archive_east', x: 2.3, z: -7.0, yaw: -1.4, hint: '堂东侧（近门）' },
    ],
  },
  go: { laozi: [], confucius: [] },
  river: {
    laozi: [
      { id: 'river_water', x: -0.8, z: 5.9, yaw: 3.1416, hint: '水边（望洛水）' },
      { id: 'river_willow', x: -2.6, z: 7.4, yaw: 0.5, hint: '柳下' },
      { id: 'river_table', x: -1.0, z: 6.6, yaw: 0.1, hint: '赠言石案旁' },
    ],
    confucius: [
      { id: 'river_water', x: 1.0, z: 5.9, yaw: 3.1416, hint: '水边（观水）' },
      { id: 'river_table', x: 0.9, z: 6.9, yaw: 0.0, hint: '赠言石案旁' },
      { id: 'river_east', x: 2.8, z: 7.8, yaw: -0.35, hint: '东侧岸边' },
    ],
  },
};

export const ACT_PLACE_INFO = {
  lucheng_gate: { name: '鲁城门外驻车场', ambient: '鲁国城门外，夯土城墙与重檐门楼，晨光里停着鲁君所赐一乘车、两马，御车竖子执辔候着。' },
  wilds_song: { name: '宋之野 · 社树', ambient: '宋国旧野，大社树下有石坛与残碑，风过草野。' },
  wilds_zheng: { name: '郑之野 · 乡校', ambient: '郑国乡野，夯土台基上的白墙小堂与阶前旧简，乡人弦诵之声隐约。' },
  wilds_ford: { name: '野渡 · 残简', ambient: '溪畔野渡，木桥横水，泥中半埋着几枚残简。' },
  river_bank: { name: '洛邑河边', ambient: '洛水之滨，暮色四合，芦苇垂柳，渡船泊岸，对岸是洛邑城墙剪影。' },
};

const deepClone = (v) => JSON.parse(JSON.stringify(v));
const round = (n) => Math.round(n * 1e12) / 1e12;

function yawTo(fx, fz, tx, tz) {
  return Math.atan2(tx - fx, tz - fz);
}

function normalizeImportedGame(raw) {
  const n = Number(raw.board_size);
  const firstColor = raw.first_color || 'white';
  const setup = (raw.setup || []).map((s) => ({ x: Number(s.x), y: Number(s.y), color: s.color }));
  const moves = (raw.moves || []).map((mv, i) => ({
    n: i + 1,
    color: mv.color || (i % 2 === 0 ? firstColor : (firstColor === 'white' ? 'black' : 'white')),
    x: Number(mv.x),
    y: Number(mv.y),
  }));
  return { record_id: raw.record_id || 'imported-record', board_size: n, first_color: firstColor, setup, moves };
}

export class Journey {
  constructor({ elements = [], importedGame: rawGame, acts = [] } = {}) {
    this.ELEMENTS = Object.fromEntries((elements || []).map((e) => [e.element_id, e]));
    this.IMPORTED_GAME = normalizeImportedGame(rawGame || { board_size: 19, setup: [], moves: [] });
    this.actsData = acts || [];
    this.world = new WorldSim();
    this.dialogue = [];
    this.reset();
  }

  _freshGo() {
    const g = this.IMPORTED_GAME;
    const n = g.board_size;
    const board = new Array(n * n).fill(EMPTY);
    for (const s of g.setup) board[s.y * n + s.x] = s.color === 'black' ? BLACK : WHITE;
    return {
      record: { record_id: g.record_id, board_size: n, first_color: g.first_color, total_moves: g.moves.length, setup_count: g.setup.length },
      board,
      cursor: 0,
      total: g.moves.length,
      moves: [],
      last_move: null,
      captures_black: 0,
      captures_white: 0,
      commentary: [],
      finished: false,
      inspected: false,
    };
  }

  reset() {
    this.world.reset();
    this.act = 1;
    this.max_act = 1;
    this.complete = false;
    this.ledger = [];
    this.gate = { inspected: [], packed: [], departed: false };
    this.wilds = { visited: [], current: null, last_echo: null };
    this.archive = { entered: false, asked: [], reply: null, silent_count: 0 };
    this.go = this._freshGo();
    this.river = { inspected: false, chosen: null, chosen_data: null, ended: false };
    this.dialogue = [];
    this.stage = deepClone(STAGE_INIT);
    return this.snapshot();
  }

  _ledgerAdd(eid) {
    if (this.ledger.some((x) => x.id === eid)) return false;
    const el = this.ELEMENTS[eid];
    if (!el) return false;
    this.ledger.push({
      id: eid,
      tier: el.status,
      tier_zh: TIER_ZH[el.status],
      label: el.ledger_label || el.name,
      name: el.name,
      source: el.week09_source_note || el.basis_quote || '',
      act: el.act || 'luoyi',
      act_n: el.act_n || '',
    });
    return true;
  }

  tally() {
    const t = { evidenced: 0, inferred: 0, invented: 0, total: this.ledger.length };
    for (const x of this.ledger) t[x.tier] += 1;
    return t;
  }

  _card(eid) {
    const el = this.ELEMENTS[eid];
    if (!el) return null;
    const card = {
      element_id: eid,
      name: el.name,
      english_name: el.english_name || '',
      status: el.status,
      tier_zh: TIER_ZH[el.status],
      category: el.category,
      reasoning: el.reasoning || '',
      basis_quote: el.basis_quote || '',
      detail: el.detail || '',
      source_ids: el.source_ids || [],
      is_ledger: !!el.is_ledger,
      in_ledger: this.ledger.some((x) => x.id === eid),
      act: el.act,
      act_name: el.act_name || '',
      week09_source_note: el.week09_source_note || '',
      in_world_db: !el.is_ledger,
    };
    for (const k of ['quote', 'gloss', 'source_label', 'sayings', 'you_long_quote', 'you_long_source']) {
      if (k in el) card[k] = el[k];
    }
    if (!card.act) {
      card.act = 'luoyi';
      card.act_name = '洛邑礼院（Week 8 原要素）';
    }
    return card;
  }

  nodeMaps() {
    return { gate: ACT_NODE_MAPS.gate, wilds: ACT_NODE_MAPS.wilds, archive: ACT_NODE_MAPS.luoyi, go: ACT_NODE_MAPS.luoyi, river: ACT_NODE_MAPS.river };
  }

  snapshot() {
    const route = [];
    for (let i = 1; i <= 5; i += 1) {
      const aid = ACT_IDS[i];
      const el = Object.values(this.ELEMENTS).find((e) => e.act === aid);
      route.push({
        n: String(i).padStart(2, '0'),
        id: aid,
        name: el ? (el.act_name || aid) : aid,
        done: i < this.act || this.complete,
        current: i === this.act && !this.complete,
        unlocked: i <= this.max_act,
      });
    }
    return {
      act: this.act,
      act_id: ACT_IDS[this.act],
      max_act: this.max_act,
      complete: this.complete,
      route,
      ledger: this.ledger.map((x) => ({ ...x })),
      tally: this.tally(),
      gate: { ...this.gate, inspected: [...this.gate.inspected], packed: [...this.gate.packed] },
      wilds: { ...this.wilds, visited: [...this.wilds.visited] },
      archive: { ...this.archive, asked: [...this.archive.asked] },
      go: deepClone(this.go),
      go_summary: boardSummary(this.go.board),
      river: deepClone(this.river),
      world: this.world.snapshot(),
      stage: deepClone(this.stage),
      dialogue: { messages: this.dialogue.slice(-40), agents: ACT_AGENTS[this.act], agent_names: AGENT_NAMES },
      node_maps: this.nodeMaps(),
      game_constants: { gate_items: GATE_ITEMS, wilds_stops: WILDS_STOPS, slip_keys: SLIP_KEYS, saying_keys: SAYING_KEYS, go_n: this.IMPORTED_GAME.board_size },
    };
  }

  _ev(ok, message, card = null, extra = {}) {
    return { ok, message, card, ...extra };
  }

  _stageActor(stageKey, actor) { return this.stage[stageKey][actor]; }

  _stageWalk(stageKey, actor, toXz, yaw, poseAfter = 'idle', speed = 1.7, toY = null) {
    const st = this._stageActor(stageKey, actor);
    const cur = st.pos;
    const tx = Number(toXz[0]);
    const tz = Number(toXz[1]);
    const ty = Number(toY === null || toY === undefined ? cur[1] : toY);
    st.pos = [tx, ty, tz];
    st.yaw = Number(yaw);
    st.pose = poseAfter === 'sitting' ? 'sitting' : 'idle';
    return { actor, op: 'walk', path: [[...cur], [tx, ty, tz]], yaw: Number(yaw), pose_after: poseAfter, speed };
  }

  _stageFace(stageKey, actor, yaw) {
    const st = this._stageActor(stageKey, actor);
    st.yaw = Number(yaw);
    return { actor, op: 'face', yaw: Number(yaw) };
  }

  _stageGesture(actor, gesture, extra = {}) {
    const cmd = { actor, op: 'gesture', gesture };
    for (const [k, v] of Object.entries(extra)) if (v !== null && v !== undefined) cmd[k] = v;
    return cmd;
  }

  _visitorPoint(stageKey) { return VISITOR_ANCHORS[stageKey] || [0.0, 12.0]; }

  _faceCmd(stageKey, actor, tx, tz, minDelta = 0.03) {
    const st = this._stageActor(stageKey, actor);
    const yaw = yawTo(st.pos[0], st.pos[2], tx, tz);
    const diff = ((yaw - st.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    if (Math.abs(diff) < minDelta) return null;
    return this._stageFace(stageKey, actor, yaw);
  }

  _dialogueStage(agentId, mode, action, walkTarget = null) {
    const stageKey = ACT_IDS[this.act];
    const cmds = [];
    if (this.act === 3 && agentId === 'laozi' && action !== 'walk') {
      const lz = this._stageActor('archive', 'laozi');
      if (Math.abs(lz.pos[0]) > 0.05 || Math.abs(lz.pos[2] + 8.9) > 0.05) {
        cmds.push(this._stageWalk('archive', 'laozi', [0.0, -8.9], 0.0, 'idle', 1.4));
      }
    }
    if (mode === 'auto' && action === 'walk') {
      const targets = (AUTO_WALK_TARGETS[stageKey] || {})[agentId] || [];
      const tgt = targets.find((t) => t.id === walkTarget);
      if (tgt) {
        cmds.push(this._stageWalk(stageKey, agentId, [tgt.x, tgt.z], tgt.yaw, 'idle', 1.6));
        return { cmds, walkId: tgt.id };
      }
      action = 'speak';
    }
    if (stageKey === 'go') {
      cmds.push(this._stageGesture(agentId, { bow: 'bow', remain_silent: 'still' }[action] || 'speak'));
      return { cmds, walkId: null };
    }
    const others = ACT_AGENTS[this.act].filter((a) => a !== agentId && a in (this.stage[stageKey] || {}));
    if (mode === 'auto' && others.length) {
      const other = others[0];
      const oSt = this._stageActor(stageKey, other);
      const c1 = this._faceCmd(stageKey, agentId, oSt.pos[0], oSt.pos[2]);
      if (c1) cmds.push(c1);
      const sSt = this._stageActor(stageKey, agentId);
      const c2 = this._faceCmd(stageKey, other, sSt.pos[0], sSt.pos[2]);
      if (c2) cmds.push(c2);
    } else {
      const [vx, vz] = this._visitorPoint(stageKey);
      const c1 = this._faceCmd(stageKey, agentId, vx, vz);
      if (c1) cmds.push(c1);
      const sSt = this._stageActor(stageKey, agentId);
      for (const other of others) {
        const c2 = this._faceCmd(stageKey, other, sSt.pos[0], sSt.pos[2]);
        if (c2) cmds.push(c2);
      }
    }
    const gesture = { bow: 'bow', remain_silent: 'still' }[action] || 'speak';
    cmds.push(this._stageGesture(agentId, gesture));
    return { cmds, walkId: null };
  }

  onSceneShown(act) {
    if (!(act >= 1 && act <= 5) || act !== this.act) return this._ev(true, '');
    const cmds = [];
    if (act === 3 && !this.archive.entered) {
      this.archive.entered = true;
      this._ledgerAdd('archive-place');
    }
    if (act === 4 && !this.go.started) {
      this.go.started = true;
      this._ledgerAdd('go-game');
      this._ledgerAdd('go-style');
      this._ledgerAdd('go-board');
    }
    if (act === 4) {
      for (const actor of ['laozi', 'confucius']) {
        const st = this._stageActor('go', actor);
        const seat = GO_SEATS[actor];
        if (st.pose === 'sitting' && Math.abs(st.pos[0] - seat.pos[0]) < 0.05 && Math.abs(st.pos[2] - seat.pos[2]) < 0.05) continue;
        cmds.push(this._stageWalk('go', actor, [seat.pos[0], seat.pos[2]], seat.yaw, 'sitting', 1.8, seat.pos[1]));
      }
    }
    return this._ev(true, '', null, { stage: cmds });
  }

  clickNode(actKey, node) {
    const currentKey = ACT_IDS[this.act];
    if (actKey === 'archive' && this.act === 3) return this._clickLuoyi(node);
    if (actKey === 'go' && this.act === 4) return this._clickLuoyi(node);
    if (actKey !== currentKey) return this._ev(false, '这一幕尚未开始。');
    if (actKey === 'gate') return this._clickGate(node);
    if (actKey === 'wilds') return this._clickWilds(node);
    if (actKey === 'river') return this._clickRiver(node);
    return this._ev(false, '未知场景。');
  }

  _clickGate(node) {
    const nm = ACT_NODE_MAPS.gate[node];
    if (!nm) return this._ev(false, '这里没有可查证的器物。');
    const eid = nm.element;
    if (node === 'obj_pack_slips') return this._pack('slips', true);
    if (node === 'obj_pack_xiu') return this._pack('xiu', true);
    if (node === 'obj_pack_rain') return this._pack('rain', true);
    if (eid === 'gate-place') this._ledgerAdd('gate-place');
    return this._ev(true, `查证：${nm.label}`, this._card(eid));
  }

  _pack(item) {
    if (this.act !== 1) return this._ev(false, '装车只能在鲁城门一幕进行。');
    const info = GATE_ITEMS[item];
    if (!info) return this._ev(false, '没有这件行装。');
    if (this.gate.packed.includes(item)) return this._ev(true, `「${info.name}」已在行囊中。`, this._card(info.element));
    this.gate.packed.push(item);
    this._ledgerAdd('gate-kit');
    let msg;
    if (['carriage', 'horses', 'servant'].includes(item)) {
      this._ledgerAdd('gate-carriage');
      msg = `已清点并收入行囊：${info.name}（据）。`;
    } else {
      msg = `已收入行囊：${info.name}（${info.sub}）。`;
    }
    const stage = [];
    if (item === 'carriage') {
      stage.push(this._stageWalk('gate', 'servant', [-3.0, 9.8], yawTo(-3.0, 9.8, -5.0, 8.6)));
      stage.push(this._stageGesture('servant', 'inspect'));
    } else if (item === 'horses') {
      stage.push(this._stageWalk('gate', 'servant', [-2.5, 6.9], yawTo(-2.5, 6.9, -4.8, 6.1)));
      stage.push(this._stageGesture('servant', 'inspect'));
    } else if (item === 'servant') {
      stage.push(this._stageWalk('gate', 'servant', [-1.3, 10.6], 0.15));
      stage.push(this._stageGesture('servant', 'bow'));
      stage.push(this._stageWalk('gate', 'confucius', [0.9, 9.3], 0.12));
      stage.push(this._stageGesture('confucius', 'nod'));
    }
    return this._ev(true, msg, this._card(info.element), { stage });
  }

  _departGate() {
    if (this.act !== 1) return this._ev(false, '已经启程了。');
    const req = Object.keys(GATE_ITEMS).filter((k) => GATE_ITEMS[k].required);
    const missing = req.filter((k) => !this.gate.packed.includes(k)).map((k) => GATE_ITEMS[k].name);
    if (missing.length) return this._ev(false, `有据之物尚未齐备：${missing.join('、')}。先查证并收入行囊，方可揖别启程。`);
    this.gate.departed = true;
    this._ledgerAdd('gate-place');
    this.world.turn += 1;
    this.act = 2;
    this.max_act = Math.max(this.max_act, 2);
    return this._ev(true, '南宫敬叔整冠敛袖，向孔丘与竖子一揖——车声辚辚，离开鲁城门，向宋、郑之野行去。', null, { transition: 2 });
  }

  _clickWilds(node) {
    let stop = null;
    if (node === 'place_wilds_song') stop = 'song';
    else if (node === 'place_wilds_zheng') stop = 'zheng';
    else if (node === 'place_wilds_ford' || node === 'obj_wilds_ford_slips') stop = 'ford';
    else if (node === 'char_confucius') return this._ev(true, '同行者：孔丘', this._card('person:confucius'));
    if (!stop) return this._ev(false, '这里没有可记录的见闻。');
    return this._visitStop(stop);
  }

  _visitStop(stop) {
    if (this.act !== 2) return this._ev(false, '观风只能在宋郑之野一幕进行。');
    const info = WILDS_STOPS[stop];
    if (!info) return this._ev(false, '这里没有可记录的见闻。');
    const first = !this.wilds.visited.includes(stop);
    if (first) this.wilds.visited.push(stop);
    this.wilds.current = stop;
    this._ledgerAdd(info.element);
    const views = { song: [[-5.4, 11.4], -2.2], zheng: [[5.3, 4.9], 2.47], ford: [[0.6, -7.2], 3.1416] };
    const [vx, vz] = views[stop][0];
    const vyaw = views[stop][1];
    const curC = this._stageActor('wilds', 'confucius');
    let stage;
    if (Math.abs(curC.pos[0] - vx) > 0.05 || Math.abs(curC.pos[2] - vz) > 0.05) {
      stage = [this._stageWalk('wilds', 'confucius', [vx, vz], vyaw, 'inspecting', 1.8)];
    } else {
      stage = [this._stageGesture('confucius', 'inspect')];
    }
    if (info.later_echo) {
      this.wilds.last_echo = stop;
      const msg = '【后世回响卡】“礼失而求诸野”出自东汉《汉书·艺文志》，是后世对“野中有礼”的总结，不是前518年的现场口号——不入前518年角色之口，也不进入 Agent 记忆。';
      let card = this._card(info.element);
      if (card) {
        card = { ...card, later_echo: { label: '后世回响 · 不进入前518年角色之口', era: '东汉（约公元1世纪）' } };
      }
      return this._ev(true, msg, card, { later_echo: true, stage });
    }
    const msg = `已记下见闻：${info.name}（${TIER_ZH[info.tier]}）。可完全核实者 0 条；所见入账，不作定论。`;
    return this._ev(true, msg, this._card(info.element), { stage });
  }

  _leaveWilds() {
    if (this.act !== 2) return this._ev(false, '不在宋郑之野。');
    const missing = ['song', 'zheng', 'ford'].filter((s) => !this.wilds.visited.includes(s)).map((s) => WILDS_STOPS[s].name);
    if (missing.length) return this._ev(false, `尚有三处未停：${missing.join('、')}。一天只够停三处，看完了再西行洛邑。`);
    this.act = 3;
    this.max_act = Math.max(this.max_act, 3);
    this._enterLuoyi('archive_hall');
    this.onSceneShown(3);
    return this._ev(true, '三处观风已毕。南宫敬叔与孔丘西入洛邑，登上夯土高台，步入周守藏室——老聃正在漆案后校理竹简。', null, { transition: 3 });
  }

  _enterLuoyi(place) {
    this.world.reset();
    this.world.turn = 1;
    for (const cid of ['nangong', 'confucius', 'laozi']) {
      this.world.characters[cid].place_id = place;
      this.world.characters[cid].pose = 'idle';
      this.world.characters[cid].focus = null;
    }
    this.world.characters.nangong.pose = 'standing';
    let nar;
    if (place === 'archive_hall') {
      this.stage.archive = deepClone(STAGE_INIT.archive);
      this.world.characters.confucius.inspected = ['bamboo_slips', 'writing_desk'];
      this.world.characters.laozi.inspected = ['bamboo_slips'];
      nar = '南宫敬叔与孔丘步入周守藏室。四枚礼案竹简摊在黑漆几案上，老聃于案后待客——问礼从具体的旧典与例外开始，而非听训。';
    } else {
      this.stage.go = deepClone(STAGE_INIT.go);
      nar = '守藏室礼问既毕，众人移步庭院。十九道棋枰设于石径旁，老聃与孔丘各入蒲席隔枰对坐；老聃执白、孔丘执黑，对弈一局十九道（四枚座子、白先、43 手），请南宫敬叔在东席观弈——弈有据，盘制与材质为推，对弈交互为设。';
    }
    this.world.events = [];
    this.world._recordEvent('world', place, 'scene_enter', true, nar, { act: this.act });
  }

  _clickLuoyi(node) {
    const nm = ACT_NODE_MAPS.luoyi[node];
    if (!nm) return this._ev(false, '这里没有可查证的器物。');
    const eid = nm.element;
    const slipMap = { obj_slip_eclipse: 'eclipse', obj_slip_masters: 'masters', obj_slip_shiyi: 'shiyi', obj_slip_boqin: 'boqin' };
    if (this.act === 3 && node in slipMap) return this._askSlip(slipMap[node]);
    if (node === 'obj_go_board') return this._inspectBoard();
    if (eid === 'archive-place') this._ledgerAdd('archive-place');
    else if (eid === 'archive-shelf') this._ledgerAdd('archive-shelf');
    else if (node === 'obj_bamboo_slips' || node === 'obj_writing_desk') this._ledgerAdd('archive-shelf');
    return this._ev(true, `查证：${nm.label}`, this._card(eid));
  }

  _askSlip(key) {
    if (this.act !== 3) return this._ev(false, '请问礼案只能在周守藏室一幕进行。');
    if (!SLIP_KEYS.includes(key)) return this._ev(false, '案上没有这枚竹简。');
    const eid = `archive-${key}`;
    const el = this.ELEMENTS[eid];
    if (!el) return this._ev(false, '案上没有这枚竹简。');
    const first = !this.archive.asked.includes(key);
    if (first) this.archive.asked.push(key);
    this._ledgerAdd('archive-shelf');
    this._ledgerAdd(eid);
    this.archive.reply = {
      key, silent: false, title: el.name, quote: el.quote || '', gloss: el.gloss || '', source_label: el.source_label || '', tier: el.status, first,
    };
    this.world.characters.laozi.pose = 'speaking';
    this.world.characters.laozi.last_utterance = el.gloss || '';
    const stage = [];
    const lz = this._stageActor('archive', 'laozi');
    if (Math.abs(lz.pos[0]) > 0.05 || Math.abs(lz.pos[2] + 8.9) > 0.05) {
      stage.push(this._stageWalk('archive', 'laozi', [0.0, -8.9], 0.0, 'idle', 1.5));
    }
    const fc = this._faceCmd('archive', 'laozi', ...this._visitorPoint('archive'));
    if (fc) stage.push(fc);
    stage.push(this._stageGesture('laozi', 'speak'));
    const cf = this._stageActor('archive', 'confucius');
    const faceLz = yawTo(1.9, -8.2, lz.pos[0], lz.pos[2]);
    if (first && (Math.abs(cf.pos[0] - 1.9) > 0.05 || Math.abs(cf.pos[2] + 8.2) > 0.05)) {
      stage.push(this._stageWalk('archive', 'confucius', [1.9, -8.2], faceLz, 'idle', 1.5));
      stage.push(this._stageGesture('confucius', 'bow'));
    } else {
      const c2 = this._faceCmd('archive', 'confucius', lz.pos[0], lz.pos[2]);
      if (c2) stage.push(c2);
      stage.push(this._stageGesture('confucius', 'nod'));
    }
    const replyText = `老聃取简答曰：「${el.quote || ''}」——${el.gloss || ''}（${el.source_label || ''}）`;
    return this._ev(true, replyText, this._card(eid), { reply: this.archive.reply, stage });
  }

  _askSilence() {
    if (this.act !== 3) return this._ev(false, '此刻不在守藏室。');
    this.archive.silent_count += 1;
    this.archive.reply = {
      key: null, silent: true, title: '请老聃默然', quote: '老聃默然不语，只以手指了指案上其余竹简。',
      gloss: '沉默也是回答：老聃有权不答，问礼不是有问必答的训诫。', source_label: '设计（设）：自主沉默权', tier: 'invented', first: false,
    };
    const stage = [
      this._stageWalk('archive', 'laozi', [0.0, -9.85], 3.1416, 'idle', 1.3),
      this._stageGesture('laozi', 'still'),
      this._stageGesture('confucius', 'nod'),
    ];
    return this._ev(true, '南宫敬叔拱手请教，老聃默然不语，转身走到简架前理简，只以手指了指案上其余竹简。', null, { reply: this.archive.reply, stage });
  }

  _leaveArchive() {
    if (this.act !== 3) return this._ev(false, '不在周守藏室。');
    if (!this.archive.asked.length) return this._ev(false, '既入守藏室，至少取一枚竹简请问老聃，再辞别入庭。');
    this.act = 4;
    this.max_act = Math.max(this.max_act, 4);
    this._enterLuoyi('courtyard');
    this.go.started = true;
    this._ledgerAdd('go-game');
    this._ledgerAdd('go-style');
    this._ledgerAdd('go-board');
    const askedNames = this.archive.asked.map((k) => {
      const nm = this.ELEMENTS[`archive-${k}`].name;
      return nm.split('·').pop().split('（')[0];
    });
    return this._ev(true, `四枚竹简中已问「${askedNames.join('」「')}」。辞别老聃，移步中庭——十九道棋枰已设，老聃执白、孔丘执黑，一局四十三手（四枚座子、白先），请你在东席观弈、逐手落子。`, null, { transition: 4 });
  }

  _inspectBoard() {
    if (this.act !== 4) return this._ev(false, '棋枰只在庭院弈棋一幕。');
    this.go.inspected = true;
    this._ledgerAdd('go-style');
    this._ledgerAdd('go-board');
    return this._ev(true, '观弈盘：十九道、361 点；老聃执白、孔丘执黑，四枚座子、白先、共 43 手；盘制、材质与棋风为推，对弈与落子交互为设。', this._card('go-style'));
  }

  _replayComment(n, move) {
    const total = this.go.total;
    if (!(n === 1 || n % 10 === 0 || n === total)) return null;
    const who = move.color === 'white' ? 'laozi' : 'confucius';
    const arr = GO_QUOTES[who];
    const q = arr[(Math.floor(n / 10) + (who === 'confucius' ? 1 : 0)) % arr.length];
    const label = who === 'laozi' ? '老聃应手曰' : '孔子落子曰';
    return `${label}：${q.t}——${q.s}`;
  }

  _replayTo(cursor) {
    const n = this.go.record.board_size;
    let board = new Array(n * n).fill(EMPTY);
    for (const s of this.IMPORTED_GAME.setup) board[s.y * n + s.x] = s.color === 'black' ? BLACK : WHITE;
    let capturesB = 0;
    let capturesW = 0;
    let ko = null;
    const applied = [];
    const comments = [];
    for (let i = 1; i <= cursor; i += 1) {
      const mv = this.IMPORTED_GAME.moves[i - 1];
      const col = mv.color === 'black' ? BLACK : WHITE;
      const idx = mv.y * n + mv.x;
      const res = tryMove(board, idx, col, ko, n);
      if (!res.ok) throw new Error(`Imported record move ${i} is illegal: ${res.reason}`);
      board = res.board;
      ko = res.ko_point;
      if (col === BLACK) capturesB += res.captured;
      else capturesW += res.captured;
      applied.push({ n: i, color: mv.color, x: mv.x, y: mv.y, idx, captured: res.captured, captured_idx: [...(res.captured_points || [])] });
      const c = this._replayComment(i, mv);
      if (c) comments.push(c);
    }
    this.go.board = board;
    this.go.cursor = cursor;
    this.go.moves = applied;
    this.go.captures_black = capturesB;
    this.go.captures_white = capturesW;
    this.go.commentary = comments.slice(-12);
    this.go.last_move = applied.length ? applied[applied.length - 1] : null;
  }

  _goNext() {
    if (this.act !== 4) return this._ev(false, '对弈只在庭院弈棋一幕。');
    const total = this.go.total;
    if (this.go.cursor >= total) {
      this.go.finished = true;
      return this._ev(false, `此局已终：共 ${total} 手。可往洛邑河边。`);
    }
    const prevComments = this.go.commentary.length;
    const nxt = this.go.cursor + 1;
    this._replayTo(nxt);
    const mv = this.go.moves[this.go.moves.length - 1];
    const s = boardSummary(this.go.board);
    const who = mv.color === 'white' ? '白' : '黑';
    let msg = `对弈：第 ${mv.n} / ${total} 手 · ${who}落（${mv.x + 1},${mv.y + 1}）`
      + (mv.captured ? `，提 ${mv.captured} 子` : '')
      + `。盘面：黑 ${s.black} 子、白 ${s.white} 子。`;
    const capturedIdx = [...(mv.captured_idx || [])];
    const placeDur = PLACE_GESTURE_DUR + CAPTURE_EXTRA_DUR * capturedIdx.length;
    const stage = [];
    let other;
    if (mv.color === 'white') {
      stage.push(this._stageGesture('laozi', 'place', { idx: mv.idx, color: 'white', dur: placeDur, captured: capturedIdx.length ? capturedIdx : null }));
      other = 'confucius';
    } else {
      stage.push(this._stageGesture('confucius', 'place', { idx: mv.idx, color: 'black', dur: placeDur, captured: capturedIdx.length ? capturedIdx : null }));
      other = 'laozi';
    }
    if (this.go.commentary.length > prevComments) {
      stage.push(this._stageGesture(other, 'speak', { dur: REACT_SPEAK_DUR, delay: REACT_GESTURE_DELAY }));
    } else {
      stage.push(this._stageGesture(other, 'nod', { dur: REACT_NOD_DUR, delay: REACT_GESTURE_DELAY }));
    }
    if (nxt >= total) {
      this.go.finished = true;
      msg += ` 对弈已毕（共 ${total} 手）：黑 ${s.black} 子、白 ${s.white} 子；黑提白 ${this.go.captures_black}、白提黑 ${this.go.captures_white}。二人仍隔枰对坐；可往洛邑河边。`;
    }
    return this._ev(true, msg, null, { go_summary: s, stage });
  }

  _goPrev() {
    if (this.act !== 4) return this._ev(false, '对弈只在庭院弈棋一幕。');
    if (this.go.cursor <= 0) return this._ev(false, '已在开局（四枚座子、白先），不能继续回退。');
    this.go.finished = false;
    this._replayTo(this.go.cursor - 1);
    return this._ev(true, `回退到第 ${this.go.cursor} 手（共 ${this.go.total} 手）。`, null, { go_summary: boardSummary(this.go.board) });
  }

  _goRestart() {
    if (this.act !== 4) return this._ev(false, '对弈只在庭院弈棋一幕。');
    this.go.finished = false;
    this._replayTo(0);
    return this._ev(true, `已回到开局：四枚座子、白先，共 ${this.go.total} 手。`, null, { go_summary: boardSummary(this.go.board) });
  }

  _goFinish() {
    if (this.act !== 4) return this._ev(false, '对弈只在庭院弈棋一幕。');
    if (this.go.cursor < this.go.total) return this._ev(false, `对弈尚未结束：已到第 ${this.go.cursor} / ${this.go.total} 手，请继续「下一手」或「自动落子」。`);
    if (this.go.finished) return this._ev(false, '此局已终。可往洛邑河边。');
    this.go.finished = true;
    return this._ev(true, '对弈已毕。可往洛邑河边。', null, { go_summary: boardSummary(this.go.board) });
  }

  _leaveCourt() {
    if (this.act !== 4) return this._ev(false, '不在庭院。');
    if (!this.go.finished) return this._ev(false, `此局尚未终了（${this.go.cursor} / ${this.go.total} 手）。请先逐手或自动落子至最后一手。`);
    this.act = 5;
    this.max_act = Math.max(this.max_act, 5);
    this._ledgerAdd('river-bank');
    this.stage.river = deepClone(STAGE_INIT.river);
    return this._ev(true, '一局弈罢，众人出礼院南门，沿洛水行至河边。暮色四合，老聃将行——', null, { transition: 5 });
  }

  _clickRiver(node) {
    const nm = ACT_NODE_MAPS.river[node];
    if (!nm) return this._ev(false, '河边没有可查证的器物。');
    const eid = nm.element;
    if (node === 'place_river_bank') {
      this.river.inspected = true;
      this._ledgerAdd('river-bank');
      return this._ev(true, '查证：洛邑河边（推）', this._card('river-bank'));
    }
    if (node === 'obj_river_sayings') {
      if (this.river.chosen) return this._ev(true, '三简之中，你已带走一句。', this._card('river-words'));
      return this._ev(true, '案上三枚赠言简：只能选一句带走。', this._card('river-rite'));
    }
    return this._ev(true, `查证：${nm.label}`, this._card(eid));
  }

  _chooseSaying(key) {
    if (this.act !== 5) return this._ev(false, '赠言只能在洛邑河边选。');
    if (this.river.chosen) return this._ev(false, '已经带走了一句赠言——三句只能选其一。');
    const el = this.ELEMENTS['river-words'];
    const saying = (el.sayings || []).find((s) => s.key === key);
    if (!saying) return this._ev(false, '没有这句赠言。');
    this.river.chosen = key;
    this.river.chosen_data = saying;
    this._ledgerAdd('river-words');
    this._ledgerAdd('river-rite');
    const msg = `老聃临水赠言，南宫敬叔只取一句：「${saying.q}」（${saying.short}，${saying.src}）。水面泛起涟漪，孔子望水而叹：「吾今日见老子，其犹龙邪！」`;
    const [vx, vz] = this._visitorPoint('river');
    const yawL = yawTo(-1.0, 6.0, vx, vz);
    const yawC = yawTo(1.1, 6.1, vx, vz);
    const stage = [
      this._stageWalk('river', 'laozi', [-1.0, 6.0], yawL, 'idle', 1.6),
      this._stageGesture('laozi', 'speak', { dur: 1.6 }),
      this._stageWalk('river', 'confucius', [1.1, 6.1], yawC, 'idle', 1.6),
      this._stageGesture('confucius', 'speak', { dur: 1.7 }),
    ];
    return this._ev(true, msg, this._card('river-words'), {
      ripple: true, saying,
      you_long: { quote: el.you_long_quote, source: el.you_long_source },
      stage,
    });
  }

  _finishJourney() {
    if (this.act !== 5) return this._ev(false, '尚未到河边。');
    if (!this.river.chosen) return this._ev(false, '先在三句赠言中选一句带走。');
    this.river.ended = true;
    this.complete = true;
    const t = this.tally();
    const msg = `五幕行旅终。行旅账本共 ${t.total} 条：据 ${t.evidenced} · 推 ${t.inferred} · 设 ${t.invented}。`;
    const lz = this._stageActor('river', 'laozi');
    const cf = this._stageActor('river', 'confucius');
    const stage = [
      this._stageFace('river', 'laozi', yawTo(lz.pos[0], lz.pos[2], cf.pos[0], cf.pos[2])),
      this._stageFace('river', 'confucius', yawTo(cf.pos[0], cf.pos[2], lz.pos[0], lz.pos[2])),
      this._stageGesture('laozi', 'bow'),
      this._stageGesture('confucius', 'bow'),
    ];
    return this._ev(true, msg, null, { summary: this.summary(), stage });
  }

  summary() {
    return {
      ledger: this.ledger.map((x) => ({ ...x })),
      tally: this.tally(),
      gate_packed: [...this.gate.packed],
      wilds_visited: [...this.wilds.visited],
      archive_asked: [...this.archive.asked],
      go_moves: this.go.cursor,
      go_total: this.go.total,
      go_record: { ...this.go.record },
      go_finished: !!this.go.finished,
      go_summary: boardSummary(this.go.board),
      go_captures: { black: this.go.captures_black, white: this.go.captures_white },
      saying: this.river.chosen_data,
      you_long: { quote: this.ELEMENTS['river-words'].you_long_quote, source: this.ELEMENTS['river-words'].you_long_source },
    };
  }

  action(payload = {}) {
    const typ = String(payload.type || '').trim();
    switch (typ) {
      case 'reset':
        this.reset();
        return this._ev(true, '已重置五幕行旅。', null, { transition: 1 });
      case 'scene_shown':
        return this.onSceneShown(Number(payload.act || this.act));
      case 'click':
        return this.clickNode(String(payload.act || ACT_IDS[this.act]), String(payload.node || ''));
      case 'pack_item':
        return this._pack(String(payload.item || ''));
      case 'depart_gate':
        return this._departGate();
      case 'visit_stop':
        return this._visitStop(String(payload.stop || ''));
      case 'leave_wilds':
        return this._leaveWilds();
      case 'ask_slip':
        return this._askSlip(String(payload.key || ''));
      case 'ask_silence':
        return this._askSilence();
      case 'leave_archive':
        return this._leaveArchive();
      case 'inspect_board':
        return this._inspectBoard();
      case 'go_next':
        return this._goNext();
      case 'go_prev':
        return this._goPrev();
      case 'go_restart':
        return this._goRestart();
      case 'go_move':
        return this._ev(false, '本幕为孔老对弈的固定进程，请用「下一手」或「自动落子」逐手推进。');
      case 'go_finish':
        return this._goFinish();
      case 'set_go_level':
        return this._ev(false, '本幕为孔老对弈，不设棋力档位与自由选点。');
      case 'leave_court':
        return this._leaveCourt();
      case 'choose_saying':
        return this._chooseSaying(String(payload.key || ''));
      case 'finish_journey':
        return this._finishJourney();
      default:
        return this._ev(false, `未知操作：${typ}`);
    }
  }

  _dialogueContext(agentId) {
    const act = this.act;
    const actKey = ACT_IDS[act];
    let placeId;
    let present = [];
    let stateNote;
    if (act === 1) {
      placeId = 'lucheng_gate';
      present = ['南宫敬叔', '御车竖子'];
      stateNote = `行囊已备：${this.gate.packed.map((k) => GATE_ITEMS[k].name).join('、') || '尚未装车'}。三件有据之物（一乘车、两马、一竖子）齐备即可揖别启程。`;
    } else if (act === 2) {
      const cur = this.wilds.current || 'song';
      placeId = { song: 'wilds_song', zheng: 'wilds_zheng', ford: 'wilds_ford' }[cur];
      present = ['南宫敬叔'];
      stateNote = `已停靠：${this.wilds.visited.map((s) => WILDS_STOPS[s].name).join('、') || '尚无'}。田野只给线索，可完全核实者 0 条。`;
    } else if (act === 3) {
      const pid = this.world.characters[agentId].place_id;
      placeId = pid;
      present = Object.entries(this.world.characters)
        .filter(([cid, c]) => cid !== agentId && c.place_id === pid && cid !== 'nangong')
        .map(([, c]) => c.name).concat(['南宫敬叔（来访者）']);
      stateNote = `已问礼案：${this.archive.asked.join('、') || '尚未请问'}。案上仍有竹简；可请问，也可请老聃默然。`;
    } else if (act === 4) {
      placeId = this.world.characters[agentId].place_id;
      const others = ['laozi', 'confucius'].filter((o) => o !== agentId)
        .map((o) => `${AGENT_NAMES[o]}（${o === 'laozi' ? '北席·与孔丘隔枰面对面' : '南席·与老聃隔枰面对面'}）`);
      present = ['南宫敬叔（东席·观弈问难）', ...others];
      const s = boardSummary(this.go.board);
      const tail = this.go.moves.slice(-6).map((m) => `第${m.n}手${m.color === 'black' ? '黑' : '白'}（${m.x + 1},${m.y + 1}）${m.captured ? `提${m.captured}子` : ''}`).join('、') || '尚未落子（仅四枚座子）';
      const lastComments = this.go.commentary.slice(-3).map((c) => c.split('——')[0]).join('；') || '尚无';
      stateNote = `十九道对弈：老聃执白、孔丘执黑，正在庭院棋枰上对弈一局（19 路、四枚座子、白先、共 ${this.go.total} 手）。`
        + `已下 ${this.go.cursor} / ${this.go.total} 手${this.go.finished ? '（对弈已毕）' : ''}；`
        + `当前盘面黑 ${s.black} 子、白 ${s.white} 子（含四座子）；黑提白 ${this.go.captures_black}、白提黑 ${this.go.captures_white}。`
        + `最近落子：${tail}。最近弈语：${lastComments}。`
        + '老聃坐北席、孔丘坐南席，二人隔枰正对、面对面；老聃执白、孔丘执黑，白方落子由老聃亲手落到盘上、黑方落子由孔丘亲手落到盘上，提子时由落子者亲手把被提之子提起；南宫敬叔在东席观弈并问难。'
        + '你发言时请面向对坐的对方（或来问的南宫敬叔），保持面对面。'
        + '此刻请以这盘棋对局者的身份，扣住当前盘面（手数、落点、提子与形势）来谈“弈之道”：孔丘从“君子无所争，必也射乎！揖让而升，下而饮，其争也君子”“志于道，据于德，依于仁，游于艺”'
        + '“饱食终日，无所用心，不有博弈者乎？为之，犹贤乎已”出发；老聃从“上善若水，水善利万物而不争”“夫唯不争，故无尤”'
        + '“柔弱胜刚强”“知其雄，守其雌”“多言数穷，不如守中”出发。二人可互相应答、引眼前棋局为喻、就“争与不争”温和商量或驳难。';
    } else {
      placeId = 'river_bank';
      present = ['南宫敬叔', '老聃（若对老聃说）', '孔丘（若对孔丘说）', '御车竖子']
        .filter((p) => !(agentId === 'laozi' && p.startsWith('老聃')) && !(agentId === 'confucius' && p.startsWith('孔丘')));
      stateNote = `洛水送别。${this.river.chosen ? `已带走赠言：${this.river.chosen_data.short}` : '三句赠言尚未选择；只能带走一句。'}`;
    }
    const recent = [];
    for (const m of this.dialogue.slice(-4)) recent.push(`${m.name}：${m.text}`);
    for (const ev of this.world.events.slice(-3)) if (ev.narrative) recent.push(ev.narrative.slice(0, 80));
    const info = ACT_PLACE_INFO[placeId] || PLACES[placeId] || { name: placeId, ambient: '' };
    return {
      act_id: actKey,
      act_name: ACT_NAMES[act],
      place_name: info.name,
      place_id: placeId,
      present,
      ambient: info.ambient || (PLACES[placeId] ? PLACES[placeId].ambient : ''),
      recent,
      state_note: stateNote,
    };
  }

  validateDialogue(agentId, mode, text) {
    if (!ACT_AGENTS[this.act].includes(agentId)) {
      throw new Error(`此刻不能与「${AGENT_NAMES[agentId] || agentId}」对话；在场可对话者：${ACT_AGENTS[this.act].map((a) => AGENT_NAMES[a]).join('、')}。`);
    }
    const clean = String(text || '').trim();
    if (mode === 'reply' && !clean) throw new Error('请输入要对先贤说的话。');
    return clean.slice(0, 200);
  }

  dialogueRequest(agentId, mode = 'reply', text = '') {
    const clean = this.validateDialogue(agentId, mode, text);
    const ctx = this._dialogueContext(agentId);
    const stageKey = ctx.act_id;
    const walkTargets = mode === 'auto' ? deepClone((AUTO_WALK_TARGETS[stageKey] || {})[agentId] || []) : [];
    const allowed = ['speak', 'bow', 'remain_silent', ...(mode === 'auto' && walkTargets.length ? ['walk'] : [])];
    return {
      agent_id: agentId,
      mode,
      text: clean,
      context: {
        ...ctx,
        allowed_actions: mode === 'auto' ? allowed : null,
        walk_targets: walkTargets,
      },
    };
  }

  applyDialogueResult(agentId, mode, text, res) {
    const clean = this.validateDialogue(agentId, mode, text);
    let action = String(res.action || 'speak');
    let walkId = action === 'walk' ? res.walk_to : null;
    let stageResult = this._dialogueStage(agentId, mode, action, walkId);
    let cmds = stageResult.cmds;
    walkId = stageResult.walkId;
    if (action === 'walk' && !walkId) {
      action = 'speak';
      stageResult = this._dialogueStage(agentId, mode, action, null);
      cmds = stageResult.cmds;
      walkId = stageResult.walkId;
    }
    const out = { ...res, action, stage: cmds };
    if (walkId) out.walk_target = walkId;
    if (mode === 'reply') this.dialogue.push({ role: 'player', name: '南宫敬叔', text: clean, act: this.act });
    this.dialogue.push({
      role: 'agent', agent_id: agentId, name: AGENT_NAMES[agentId] || agentId, text: out.reply, mood: res.mood || '',
      action: out.action, thought: res.thought || '', walk_target: out.walk_target || null, act: this.act, auto: mode === 'auto',
      telemetry: res.telemetry || {},
    });
    this.dialogue = this.dialogue.slice(-60);
    if (agentId in this.world.characters && (this.act === 3 || this.act === 4)) {
      this.world.characters[agentId].last_utterance = out.reply.slice(0, 140);
      this.world.characters[agentId].pose = out.action !== 'remain_silent' ? 'speaking' : 'contemplating';
    }
    return {
      ok: true, agent_id: agentId, reply: out.reply, action: out.action, walk_target: out.walk_target || null,
      mood: out.mood || '', thought: out.thought || '', telemetry: out.telemetry || {}, stage: cmds,
    };
  }
}

export { round, yawTo };
