import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { installStaticApi } from './static-api.js';

// Cloudflare Pages 静态版：规则在浏览器本地运行；玩家自带 Key 仅随对话请求发往同源 Function。
installStaticApi();

/* =========================================================================
 *  孔子适周问礼 · 五幕行旅 — frontend
 *  Three.js first-person scenes (Blockbench GLB) + authoritative Python rules
 * ========================================================================= */

const ACT_KEYS = ['gate', 'wilds', 'archive', 'go', 'river'];
const ACT_NUM = { gate: 1, wilds: 2, archive: 3, go: 4, river: 5 };
const TIER_ZH = { evidenced: '据', inferred: '推', invented: '设' };
const PREFIX_ARCHIVE = 'archive-';

const ACT_TEXT = {
  gate: {
    n: 1, title: '鲁城门', subtitle: '装车与辞行', claim: '先有车马与同行者，才有“适周问礼”。',
    design: '清点行装：一乘车、两马、一竖子三件必选；礼简、束脩、蓑衣可选。点击每件看来源，集齐有据之物后揖别启程。',
    history: '《史记·孔子世家》：鲁君赐“一乘车，两马，一竖子俱，适周问礼”。车马与随从有据；城门与驻车场属推；行囊清单属设。',
    talkTip: '在场可自由对话：孔丘。',
  },
  wilds: {
    n: 2, title: '宋郑之野', subtitle: '观风与问道', claim: '田野只给线索，不给“足征”的结论。',
    design: '沿土路停靠三处：宋之野社树、郑之野乡校、野渡残简。每处“记下见闻”入账——可完全核实者始终 0 条。',
    history: '《论语》3.9“宋不足征，文献不足故也”；《左传》昭17“天子失官，学在四夷”；“礼失而求诸野”出东汉《汉书·艺文志》，只作后世回响。',
    talkTip: '在场可自由对话：孔丘（同行）。',
  },
  archive: {
    n: 3, title: '周守藏室', subtitle: '以简问礼', claim: '问礼不是“听训”，是四则具体礼案。',
    design: '从漆案上取一枚竹简请问老聃——助葬遇日食、迁主必跸、史佚下殇用棺、伯禽金革变礼；也可请老聃默然。孔丘会走到案侧侍立，老聃会在漆案与简架之间起身走动。',
    history: '《史记·老子韩非列传》：“老子者……周守藏室之史也。”《礼记·曾子问》保存孔子四引“吾闻诸老聃”的变礼问答。',
    talkTip: '在场可自由对话：老聃、孔丘；可在“自由对话”页开启“自动对话”，让孔老自己走动、发问、作揖或默然（真实 API）。',
  },
  go: {
    n: 4, title: '庭院弈棋', subtitle: '对弈', claim: '',
    design: '老聃与孔丘走入庭院，到棋枰南北两张蒲席跽坐，隔枰面对面。老聃执白、孔丘执黑，对弈一局十九道（四枚座子、白先、共 43 手着法；终局黑 23、白 23，黑提白 1）。你在东席逐手或自动续弈（“下一手 / 上一手 / 自动落子 / 从头重来”）：白子由老聃、黑子由孔丘屈肘探身，亲手落到盘上，提子时由落子者亲手把被提之子提起；可随时与二老谈“弈之道”，或开启自动论道让二人隔枰边弈边谈。',
    history: '弈之存在有据（《左传》襄25 前548；《论语》17.22）；汉魏通行 17 道（望都石盘、《艺经》），隋唐以后 19 道通行。本幕以十九道棋枰呈现孔老对弈：盘制、材质与棋风属推；对弈与落子交互为设。',
    talkTip: '在场可自由对话：老聃（北席·执白）、孔丘（南席·执黑），二人隔枰对坐面谈。对弈到哪一手，对话就扣住哪一手的盘面与形势；孔丘本“其争也君子”“游于艺”，老聃本“不争”“上善若水”“处下”。可开启“自动对话”让二老轮流向对方发问应答。',
  },
  river: {
    n: 5, title: '洛邑河边', subtitle: '临水赠言', claim: '最后一课不是答案，是只带走一句话。',
    design: '三句赠言只能选一句带走：去骄气与多欲／良贾深藏若虚／送人以言。选择后老聃与孔丘走到水边，水面起涟漪，孔子叹“其犹龙邪”，展开五幕账本。',
    history: '赠言与“犹龙”之叹出《史记·老子韩非列传》《孔子世家》；洛邑河边送别为推；“三选一与涟漪”为设。',
    talkTip: '在场可自由对话：老聃、孔丘；可开启“自动对话”让他们在河边缓步、交谈、作揖或默然。',
  },
};

const ACT_CONFIGS = {
  gate: {
    glb: '/assets/3d/gate_scene.glb', nodeAct: 'gate',
    sky: 0xd8e2ea, fogColor: 0xd8e2ea, fogNear: 26, fogFar: 78,
    hemiSky: 0xfff1dc, hemiGround: 0x6f5b45, hemiIntensity: 1.15,
    sunColor: 0xffd39a, sunIntensity: 2.35, sunPos: [-14, 16, 12],
    points: [],
    bounds: { minX: -14, maxX: 14, minZ: 1.6, maxZ: 21 },
    start: { x: 0.4, z: 17.6, yaw: 0, pitch: -0.03 },
    views: [
      { name: '全景 · 城门与车马', x: 0.4, z: 17.6, yaw: 0, pitch: -0.03 },
      { name: '车马与竖子', x: -1.4, z: 14.8, yaw: 0.32, pitch: -0.08 },
      { name: '行囊三件', x: 3.3, z: 13.6, yaw: -0.02, pitch: -0.22 },
      { name: '孔丘夫子', x: 1.4, z: 11.4, yaw: 0.02, pitch: -0.04 },
    ],
    anchors: {
      place_lucheng_gate: [0, 9.8, -5.0], obj_lu_carriage: [-5.0, 2.7, 7.2],
      obj_pack_slips: [2.4, 0.95, 11.4], obj_pack_xiu: [3.4, 0.85, 11.4], obj_pack_rain: [4.4, 1.55, 11.4],
      char_confucius: [1.5, 2.6, 8.0], char_servant: [-1.5, 2.15, 11.0],
    },
  },
  wilds: {
    glb: '/assets/3d/wilds_scene.glb', nodeAct: 'wilds',
    sky: 0xc4ced6, fogColor: 0xc0cad2, fogNear: 24, fogFar: 74,
    hemiSky: 0xeef3f7, hemiGround: 0x5f6650, hemiIntensity: 1.2,
    sunColor: 0xe9eef4, sunIntensity: 0.95, sunPos: [8, 18, 10],
    points: [],
    bounds: { minX: -13, maxX: 13, minZ: -9.2, maxZ: 18.6 },
    start: { x: -0.5, z: 17.8, yaw: 0, pitch: -0.02 },
    views: [
      { name: '野路全景', x: -0.5, z: 17.8, yaw: 0, pitch: -0.02 },
      { name: '宋之野 · 社树', x: -4.4, z: 13.2, yaw: 0.62, pitch: -0.04 },
      { name: '郑之野 · 乡校', x: 4.0, z: 8.6, yaw: -0.46, pitch: -0.05 },
      { name: '野渡 · 残简', x: 0.4, z: -6.4, yaw: 0, pitch: -0.16 },
    ],
    anchors: {
      place_wilds_song: [-9.5, 8.6, 8.4], place_wilds_zheng: [8.4, 6.2, 1.0],
      place_wilds_ford: [0.6, 1.3, -11.6], obj_wilds_ford_slips: [0.6, 0.75, -9.6],
      char_confucius: [2.6, 2.6, 11.6],
    },
  },
  archive: {
    glb: '/assets/3d/luoyi_five_scenes.glb', nodeAct: 'archive',
    sky: 0x8795a5, fogColor: 0x8795a5, fogNear: 20, fogFar: 70,
    hemiSky: 0xdfe6ee, hemiGround: 0x4f4436, hemiIntensity: 0.42,
    sunColor: 0xffe2b8, sunIntensity: 0.5, sunPos: [12, 18, 8],
    points: [{ color: 0xffd29a, intensity: 9.5, distance: 15, decay: 1.8, pos: [0.2, 3.0, -7.0] }],
    bounds: { minX: -3.0, maxX: 3.0, minZ: -7.0, maxZ: -3.3 },
    groundY: (x, z) => (z < -5.0 ? 0.75 : z < -4.4 ? (0.75 * (-4.4 - z)) / 0.6 : 0),
    start: { x: 0.35, z: -3.6, yaw: 0, pitch: -0.03 },
    views: [
      { name: '廊前望案', x: 0.35, z: -3.6, yaw: 0, pitch: -0.03 },
      { name: '几案竹简', x: 0.25, z: -5.9, yaw: 0, pitch: -0.30 },
      { name: '老聃与孔丘', x: -0.2, z: -5.5, yaw: -0.06, pitch: -0.05 },
    ],
    overrides: {
      char_confucius: { pos: [1.55, 0.79375, -8.35], rotY: -1.91 },
      char_laozi: { pos: [0, 0.79375, -8.9], rotY: 0 },
    },
    anchors: {
      place_archive_hall: [1.9, 4.6, -8.2], obj_bamboo_slips: [-0.4, 3.65, -10.1], obj_writing_desk: [-1.45, 1.6, -8.0],
      obj_slip_eclipse: [-0.58, 2.02, -7.7], obj_slip_masters: [-0.19, 2.34, -7.7],
      obj_slip_shiyi: [0.19, 2.66, -7.7], obj_slip_boqin: [0.58, 2.98, -7.7],
      char_laozi: [-1.15, 2.55, -8.9], char_confucius: [1.55, 2.6, -8.35],
      obj_go_board: [4.6, 0.95, 1.6], place_courtyard: [0, 1.9, 1.5],
      place_ancestral_yard: [10.2, 4.8, 0.5], obj_golden_man: [9.4, 3.2, -1.5], obj_yiqi_vessel: [9.2, 2.3, 2.0],
      place_mingtang_wall: [-10.2, 3.6, 0.5], obj_mingtang_murals: [-11.7, 2.5, 0.5],
      place_gate_carriage: [0, 4.2, 10.5], obj_lu_carriage: [-4.2, 2.7, 10.4],
      obj_courtyard_pine: [-3.4, 4.7, 3.6], char_servant: [-2.9, 2.15, 12.6],
    },
  },
  go: {
    glb: '/assets/3d/luoyi_five_scenes.glb', nodeAct: 'go',
    sky: 0xc99567, fogColor: 0xd2a074, fogNear: 20, fogFar: 62,
    hemiSky: 0xffe0c0, hemiGround: 0x56483a, hemiIntensity: 0.62,
    sunColor: 0xffb46e, sunIntensity: 1.15, sunPos: [-12, 9, 8],
    points: [
      { color: 0xffc27a, intensity: 7.5, distance: 10, decay: 1.8, pos: [5.2, 2.2, 1.2] },
      { color: 0xffc27a, intensity: 5, distance: 12, decay: 1.8, pos: [0, 2.4, 1.5] },
    ],
    bounds: { minX: 6.15, maxX: 7.05, minZ: 0.15, maxZ: 1.25 },
    groundY: (x) => (x > 7.1 ? 0.5 : 0),
    start: { x: 6.95, z: 0.7, yaw: 1.5708, pitch: -0.40 },
    views: [
      { name: '对坐手谈', x: 6.95, z: 0.7, yaw: 1.5708, pitch: -0.40 },
      { name: '俯看十九道', x: 6.1, z: 0.7, yaw: 1.5708, pitch: -0.72 },
      { name: '老聃（北席）', x: 6.5, z: 1.0, yaw: 1.15, pitch: -0.18 },
      { name: '孔丘（南席）', x: 6.5, z: 0.42, yaw: 1.98, pitch: -0.18 },
    ],
    overrides: {},
    anchors: {
      obj_go_board: [5.06, 0.86, 0.7], char_laozi: [4.6, 1.55, 0.12], char_confucius: [4.6, 1.59, 1.28],
      obj_lu_carriage: [-4.2, 2.7, 10.4], place_gate_carriage: [0, 4.2, 10.5], char_servant: [-2.9, 2.15, 12.6],
      place_courtyard: [0, 1.9, 1.5], obj_courtyard_pine: [-3.4, 4.7, 3.6],
      place_archive_hall: [0, 6.5, -8.2], place_ancestral_yard: [10.2, 4.8, 0.5], obj_golden_man: [9.4, 3.2, -1.5],
      obj_yiqi_vessel: [9.2, 2.3, 2.0], place_mingtang_wall: [-10.2, 3.6, 0.5], obj_mingtang_murals: [-11.7, 2.5, 0.5],
    },
  },
  river: {
    glb: '/assets/3d/river_scene.glb', nodeAct: 'river',
    sky: 0x27344f, fogColor: 0x2b3952, fogNear: 20, fogFar: 72,
    hemiSky: 0xa9bce8, hemiGround: 0x1d2230, hemiIntensity: 0.82,
    sunColor: 0xcdd9ff, sunIntensity: 1.05, sunPos: [10, 16, -14],
    points: [{ color: 0xffb066, intensity: 12, distance: 14, decay: 1.8, pos: [0.6, 2.0, 5.4] }],
    bounds: { minX: -12, maxX: 12, minZ: 1.8, maxZ: 15 },
    start: { x: 0.0, z: 12.8, yaw: 0, pitch: -0.04 },
    views: [
      { name: '河边送别', x: 0.0, z: 12.8, yaw: 0, pitch: -0.04 },
      { name: '赠言三简', x: 0.0, z: 7.3, yaw: 0, pitch: -0.24 },
      { name: '洛水与渡船', x: -2.6, z: 10.4, yaw: 0.36, pitch: -0.10 },
      { name: '对岸城郭', x: 1.0, z: 5.2, yaw: -0.02, pitch: 0.04 },
    ],
    anchors: {
      place_river_bank: [-10.6, 1.6, -5.4], obj_river_sayings: [0, 1.85, 4.8],
      char_confucius: [1.7, 2.6, 7.7], char_laozi: [-1.5, 2.55, 7.5], char_servant: [4.0, 2.15, 10.6],
    },
  },
};

const QUICK_PROMPTS = {
  gate: { confucius: ['夫子，鲁君所赐一乘车两马，可够适周之用？', '敢问夫子，何以必欲问礼于周？', '此行路远，夫子不惧劳顿么？'] },
  wilds: { confucius: ['夫子，宋之殷礼，为何不足征？', '“天子失官，学在四夷”此语何解？', '这野渡残简，可算得礼的凭据么？'] },
  archive: {
    laozi: ['先生，助葬遇日食，为何止柩道右？', '迁庙之主出入，为何必跸？', '下殇用棺，自史佚始——何谓变礼？'],
    confucius: ['夫子，问礼于老聃，所问者何？', '既闻诸老聃，何以又记之？'],
  },
  go: {
    laozi: ['这盘棋，先生观来“弈”中何者为要？', '先生常言上善若水。眼前这盘棋，何处见“不争”之味？', '先生以为，对弈观人不言之处，能见什么？'],
    confucius: ['夫子观这盘棋，敢问“君子无所争……其争也君子”于弈中何解？', '夫子既言“游于艺”，又言“不有博弈者乎，为之犹贤乎已”。对弈可当游于艺否？', '此局弈有争，礼有让——二者如何并存？'],
  },
  river: {
    laozi: ['先生临别，为何只说一句？', '“去骄气与多欲”——敢问何谓多欲？'],
    confucius: ['夫子，老子之言，何以谓“其犹龙邪”？', '夫子将归鲁，可有什么话嘱咐弟子？'],
  },
};

/* ---------------------------------- state -------------------------------- */
let state = null;
let evidence = null;
let evidenceIndex = {};
let llm = { configured: false, model: '' };
let logsSummary = { total_calls: 0, total_tokens: 0, total_cost_usd: 0 };
let currentActKey = null;
let currentTab = 'act';
let selectedAgent = null;
let cardData = null;
let toastTimer = null;

/* ---- player-supplied DeepSeek key (kept only in this tab's sessionStorage) ---- */
const PLAYER_KEY_STORAGE = 'journey_player_deepseek_key';
function getPlayerApiKey() {
  try { return (sessionStorage.getItem(PLAYER_KEY_STORAGE) || '').trim(); } catch (e) { return ''; }
}
function setPlayerApiKey(value) {
  const v = String(value || '').trim();
  try {
    if (v) sessionStorage.setItem(PLAYER_KEY_STORAGE, v);
    else sessionStorage.removeItem(PLAYER_KEY_STORAGE);
  } catch (e) { /* ignore storage errors */ }
  return v;
}
function maskPlayerApiKey(k) {
  const s = String(k || '').trim();
  if (!s) return '';
  if (s.length <= 8) return '••••';
  return `${s.slice(0, 3)}••••${s.slice(-4)}`;
}

/* ---------------------------------- dom ---------------------------------- */
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const badge = (status) => `<span class="badge ${status === 'evidenced' ? 'ev' : status === 'inferred' ? 'in' : 'iv'}">${TIER_ZH[status]}</span>`;

const canvas = $('#viewport');
const labelsEl = $('#labels');
const sideEl = $('#side');

/* --------------------------------- three --------------------------------- */
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(62, 1, 0.08, 280);
camera.rotation.order = 'YXZ';
const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 1.0);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 2.0);
scene.add(sun);
scene.add(sun.target);
let pointLights = [];
const gltfLoader = new GLTFLoader();
const raycaster = new THREE.Raycaster();

let root = null;
let labelItems = [];
let ripples = [];
let loadToken = 0;
let sceneReady = false;
let player = { x: 0, z: 0, yaw: 0, pitch: 0 };
let tween = null;
const keysDown = new Set();
let dragging = false;
let dragDist = 0;
let lastPointer = { x: 0, y: 0 };
const clock = new THREE.Clock();

/* ---- character rigs & stage (walking / sitting at the Go board / gestures) ---- */
const charRigs = new Map(); // id (confucius|laozi|servant) -> rig
const RIG_LIMBS = ['legs', 'torso', 'head', 'arm_L', 'arm_R'];
const GESTURE_DUR = { bow: 1.55, speak: 1.4, nod: 0.7, place: 1.45, inspect: 1.4, still: 1.7 };
// Courtyard Go: the players are scaled uniformly so a seated body matches the real-size small board
// (unscaled, the stylised ~2.2 m figure sat 1.9 m tall behind a 0.43 m board). The sit drop keeps the
// robe hem on the mat when legs.scale.y = 0.42 (waist pivot 0.6875 × (1−0.42) = 0.39875 m per unit scale).
const GO_RIG_SCALE = 0.74;
const GO_SIT_DROP = 0.39875 * GO_RIG_SCALE - 0.002;   // hem sits 2 mm above the mat (no z-fighting / zero clearance)
const sitDropFor = (key = currentActKey) => (key === 'go' ? GO_SIT_DROP : 0.38);

/* ---- Act 4 (courtyard Go): compact board, 2-bone arm IK, hand placement, capture pick-up ---- */
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth01 = (t) => { const x = clamp(t, 0, 1); return x * x * (3 - 2 * x); };

const REST_SIT = { torsoX: 0.07, armRX: 0, armRY: 0, armRZ: 0, armLX: 0, armLY: 0, armLZ: 0,
  foreRX: 0, foreRY: 0, foreRZ: 0, foreLX: 0, foreLY: 0, foreLZ: 0 };

// 19×19 board geometry in the courtyard scene (must match build_five_scenes.make_go_board_group):
// low floor board (as used when sitting on mats): grid 0.432 m square (centre − 0.216 m, spacing 0.024 m),
// stone plinth top 0.22 (captured-stone piles live on its side strips), lacquer collar 0.22–0.23,
// wood top 0.255, grid 0.268, star inlays 0.274, resting stone bottom 0.2755 (r=0.0115, half height 0.010).
const GO3D = {
  cx: 4.6, cz: 0.7, x0: 4.6 - 0.216, z0: 0.7 - 0.216, step: 0.024, n: 19,
  surfaceY: 0.2755, stoneR: 0.0115, stoneHalfY: 0.010,
  restY: 0.2755 + 0.010, topY: 0.2755 + 0.020,   // 0.2855 / 0.2955
};
// Piles of captured stones on the plinth's side strips (top 0.22 m): keyed by the CAPTURER's colour.
const PRISONER = {
  white: { x: 4.09, z: 0.44, dz: 0.026 },    // white (Lao Dan) keeps captured black stones on the west strip
  black: { x: 5.11, z: 0.96, dz: -0.026 },   // black (Kong Qiu) keeps captured white stones on the east strip
};
function prisonerSlot(capturer, n) {
  const p = PRISONER[capturer];
  return { x: p.x + ((n % 2) - 0.5) * 0.026, y: 0.22 + GO3D.stoneHalfY, z: p.z + Math.floor(n / 2) * p.dz };
}

// Two-bone right arm in torso-local space: shoulder at (−0.325, 0.6875, 0) above the waist origin;
// elbow at 0.3625 m below the shoulder; hand centre 0.41575 m below the elbow and 0.08125 m to the
// arm's inner side (the sleeve/hand boxes are offset from the pivot axis).
const ARM = { L1: 0.3625, L2: 0.41575, sx: -0.325, sy: 0.6875, hx: -0.0375, hy: -0.41575 };
const WAIST_LOCAL = new THREE.Vector3(0, 0.6875, 0);
const DOWN_V = new THREE.Vector3(0, -1, 0), UP_V = new THREE.Vector3(0, 1, 0), X_V = new THREE.Vector3(1, 0, 0);
// The palm/heel mesh dips ~7 cm below the hand centre in model units (×0.74 rig scale ≈ 5.2 cm). HAND_UNDER keeps
// the palm above neighbouring stones (top 0.2955) while the carried stone (centre = hand − HAND_UNDER) rests on its point.
const HAND_UNDER = 0.068;
const HAND_CONTACT_Y = GO3D.restY + HAND_UNDER;   // 0.3535 world y of the hand centre when the stone touches its point
const HAND_HOVER_Y = HAND_CONTACT_Y + 0.17;
const PILE_HAND_Y = 0.22 + GO3D.stoneHalfY + HAND_UNDER; // hand centre when setting a captured stone on the plinth pile
const PLACE_TIME = {   // seconds; sums to the 1.45 s placement and +1.10 s per captured stone
  reach: 0.48, descend: 0.22, hold: 0.10, lift: 0.22, ret: 0.43,
  capMove: 0.24, capDesc: 0.12, capHold: 0.08, capCarry: 0.30, capLower: 0.12, capDrop: 0.10, capLift: 0.14,
};
const ARM_R_CFG = { sx: ARM.sx, hx: ARM.hx };
const ARM_L_CFG = { sx: 0.325, hx: 0.0375 };
const Q_IDENTITY = new THREE.Quaternion();
const _q1c = new THREE.Quaternion(), _q2c = new THREE.Quaternion();
// REST_POSE / LAP_RIGHT / LAP_LEFT / POLE_L / REST_ARM_Q ... are defined after solveArmIKLocal below:
// the seated lap rest pose is the 2-bone IK solution for both hands resting on the lap.

const goFx = {
  group: null, geo: null, ringGeo: null, matBlack: null, matWhite: null, ringMat: null,
  stones: new Map(), prisoners: { white: [], black: [] }, pulses: [],
  lastRing: null, lastRingIdx: -2, pendingIdx: null, animated: false, events: [],
};
function goFxEvent(k, idx, extra) {
  if (goFx.events.length > 900) goFx.events.splice(0, 300);
  goFx.events.push(Object.assign({ t: Math.round(performance.now()), k, idx, pending: goFx.pendingIdx, stones: goFx.stones.size, prisoners: goFx.prisoners.white.length + goFx.prisoners.black.length }, extra || {}));
}
function goFxInit() {
  if (goFx.group) return;
  goFx.geo = new THREE.SphereGeometry(GO3D.stoneR, 10, 6);
  goFx.ringGeo = new THREE.RingGeometry(0.0145, 0.0195, 24);
  goFx.matBlack = new THREE.MeshStandardMaterial({ color: 0x1b1a1c, roughness: 0.42, metalness: 0.08, flatShading: true });
  goFx.matWhite = new THREE.MeshStandardMaterial({ color: 0xf3eee2, roughness: 0.55, metalness: 0.03, flatShading: true });
  goFx.ringMat = new THREE.MeshBasicMaterial({ color: 0xffcf6a, transparent: true, opacity: 0.92, side: THREE.DoubleSide, depthWrite: false });
  goFx.group = new THREE.Group();
  goFx.group.name = 'go_stones_fx';
  scene.add(goFx.group);
  goFx.animated = true;
}
function goFxReset() {
  if (goFx.group) while (goFx.group.children.length) goFx.group.remove(goFx.group.children[0]);
  for (const p of goFx.pulses) p.mesh.material.dispose();
  goFx.stones.clear(); goFx.pulses.length = 0;
  goFx.prisoners.white.length = 0; goFx.prisoners.black.length = 0;
  goFx.lastRing = null; goFx.lastRingIdx = -2; goFx.pendingIdx = null;
}
function goPoint(idx) {
  const n = GO3D.n;
  return { x: GO3D.x0 + (idx % n) * GO3D.step, z: GO3D.z0 + Math.floor(idx / n) * GO3D.step };
}
function makeStoneMesh(color) {
  const mesh = new THREE.Mesh(goFx.geo, color === 'black' ? goFx.matBlack : goFx.matWhite);
  mesh.scale.set(1, GO3D.stoneHalfY / GO3D.stoneR, 1);
  return mesh;
}
function placeOnBoard(mesh, idx) {
  const p = goPoint(idx);
  mesh.position.set(p.x, GO3D.restY, p.z);
  return mesh;
}
function setGoLastRing(idx) {
  if (!goFx.group) return;
  if (idx < 0) {
    if (goFx.lastRing) { goFx.group.remove(goFx.lastRing); goFx.lastRing = null; }
    goFx.lastRingIdx = -1;
    return;
  }
  if (!goFx.lastRing) {
    goFx.lastRing = new THREE.Mesh(goFx.ringGeo, goFx.ringMat);
    goFx.lastRing.rotation.x = -Math.PI / 2;
    goFx.group.add(goFx.lastRing);
  }
  const p = goPoint(idx);
  goFx.lastRing.position.set(p.x, 0.2715, p.z);
  goFx.lastRingIdx = idx;
}
function goPulse(idx) {
  if (!goFx.group) return;
  const p = goPoint(idx);
  const mat = new THREE.MeshBasicMaterial({ color: 0xffe08a, transparent: true, opacity: 0.9, side: THREE.DoubleSide, depthWrite: false });
  const m = new THREE.Mesh(goFx.ringGeo, mat);
  m.rotation.x = -Math.PI / 2;
  m.position.set(p.x, 0.2725, p.z);
  goFx.group.add(m);
  goFx.pulses.push({ mesh: m, t: 0, dur: 0.6 });
}
// ---- stones whose placement / capture pick-up is still being animated (must not be synced instantly) ----
function pendingPlaceSet(extraIdx = null) {
  // place: the move's own point — not shown until the hand releases it;  hold: captured stones still waiting to be
  // picked up — kept on the 3D board even though the authoritative board has already removed them
  const place = new Set(), hold = new Set();
  if (typeof extraIdx === 'number') place.add(extraIdx);
  const addCmd = (c) => {
    if (!c || c.op !== 'gesture' || c.gesture !== 'place') return;
    if (typeof c.idx === 'number') place.add(c.idx);
    if (Array.isArray(c.captured)) for (const k of c.captured) hold.add(k);
  };
  for (const rig of charRigs.values()) {
    const g = rig.gesture;
    if (g && g.type === 'place' && g.plan) {
      if (!g.placeDone) place.add(g.plan.idx);
      (g.captured || []).forEach((k, i) => { if (!g.grabbed[i]) hold.add(k); });
    }
    for (const c of rig.queue) addCmd(c);
  }
  return { place, hold };
}
function pendingCaptures(extraPend = null) {
  const out = { white: 0, black: 0 };
  if (extraPend) { out.white += extraPend.white || 0; out.black += extraPend.black || 0; }
  for (const rig of charRigs.values()) {
    const g = rig.gesture;
    if (g && g.type === 'place' && g.plan && Array.isArray(g.captured)) {
      const col = g.color || (rig.id === 'laozi' ? 'white' : 'black');
      g.captured.forEach((k, i) => { if (!g.deposited[i]) out[col] += 1; });
    }
    for (const c of rig.queue) {
      if (c && c.op === 'gesture' && c.gesture === 'place' && Array.isArray(c.captured)) {
        const col = c.color || (rig.id === 'laozi' ? 'white' : 'black');
        out[col] += c.captured.length;
      }
    }
  }
  return out;
}
function syncPrisoners(extraPend = null) {
  if (!state || !state.go || !goFx.group) return;
  const pend = pendingCaptures(extraPend);
  const want = {
    white: Math.max(0, (state.go.captures_white || 0) - pend.white),
    black: Math.max(0, (state.go.captures_black || 0) - pend.black),
  };
  for (const cap of ['white', 'black']) {
    const arr = goFx.prisoners[cap];
    while (arr.length > want[cap]) { const m = arr.pop(); goFx.group.remove(m); }
    while (arr.length < want[cap]) {
      const n = arr.length;
      const mesh = makeStoneMesh(cap === 'white' ? 'black' : 'white');
      const s = prisonerSlot(cap, n);
      mesh.position.set(s.x, s.y, s.z);
      goFx.group.add(mesh);
      arr.push(mesh);
    }
    arr.forEach((m, n) => { const s = prisonerSlot(cap, n); m.position.set(s.x, s.y, s.z); });
  }
}
function syncGoBoard(pendingIdx = null, extraSkip = null, extraPend = null) {
  if (!state || !root || currentActKey !== 'go' || !goFx.animated) return;
  const board = (state.go && state.go.board) || [];
  goFx.pendingIdx = pendingIdx;
  const skip = pendingPlaceSet(pendingIdx);
  if (extraSkip) for (const k of extraSkip) skip.hold.add(k);
  const { place, hold } = skip;
  const rmS = [], addS = [];
  for (const [idx, mesh] of [...goFx.stones]) {
    if (place.has(idx) || (!board[idx] && !hold.has(idx))) { goFx.group.remove(mesh); goFx.stones.delete(idx); rmS.push(idx); }
  }
  for (let i = 0; i < board.length; i++) {
    const v = board[i];
    if (!v || place.has(i) || hold.has(i) || goFx.stones.has(i)) continue;
    const mesh = placeOnBoard(makeStoneMesh(v === 1 ? 'black' : 'white'), i);
    goFx.group.add(mesh);
    goFx.stones.set(i, mesh);
    addS.push(i);
  }
  if (rmS.length || addS.length) goFxEvent('sync', pendingIdx, { rmS, addS });
  syncPrisoners(extraPend);
  const lm = state.go && state.go.last_move;
  const ringIdx = (lm && typeof lm.idx === 'number' && !place.has(lm.idx)) ? lm.idx : -1;
  if (ringIdx !== goFx.lastRingIdx) setGoLastRing(ringIdx);
}
// go_prev / go_restart while placements are queued or running: drop them all, then resync from the board.
function cancelGoPlacements() {
  let touched = false;
  for (const rig of charRigs.values()) {
    if (rig.queue.length) {
      const before = rig.queue.length;
      rig.queue = rig.queue.filter((c) => !(c.op === 'gesture' && c.gesture === 'place'));
      if (rig.queue.length !== before) touched = true;
    }
    const g = rig.gesture;
    if (g && g.type === 'place') {
      if (g.held && g.held.mesh) goFx.group.remove(g.held.mesh);
      g.held = null; rig.gesture = null; touched = true;
    }
  }
  if (touched) { goFx.pendingIdx = null; goFx.lastRingIdx = -2; goFxEvent('cancel'); }
  return touched;
}

// ---- IK: torso pose search + 2-bone arm solve (all in the root-local frame: x=model +X, y=up, z=forward) ----
const _eTmp = new THREE.Euler();
const _qTmp = new THREE.Quaternion(), _qTmp2 = new THREE.Quaternion(), _qT = new THREE.Quaternion(), _qTi = new THREE.Quaternion();
const _q1b = new THREE.Quaternion(), _q2b = new THREE.Quaternion();
const _S2 = new THREE.Vector3(), _S = new THREE.Vector3(), _T = new THREE.Vector3(), _pole = new THREE.Vector3(), _axis = new THREE.Vector3();
const _v = new THREE.Vector3(), _vh = new THREE.Vector3(), _pp = new THREE.Vector3(), _u = new THREE.Vector3(), _w = new THREE.Vector3();
const _wl = new THREE.Vector3(), _w2 = new THREE.Vector3(), _E = new THREE.Vector3(), _H = new THREE.Vector3(), _ev = new THREE.Vector3(), _pt = new THREE.Vector3();
const _ikOut = { q1: new THREE.Quaternion(), q2: new THREE.Quaternion(), err: 0, gap: 0, hand: new THREE.Vector3() };
function torsoShoulder(pose, out) {
  const q = _qTmp.setFromEuler(_eTmp.set(pose.theta, pose.psi, pose.rho, 'XYZ'));
  return out.set(ARM.sx, ARM.sy, 0).applyQuaternion(q).add(WAIST_LOCAL);
}
// Grid + local search for torso angles (lean θ, roll ρ, yaw ψ) that put the shoulder exactly L1 from an elbow point.
function solveTorsoForElbow(ex, ey, ez) {
  const cost = (th, rh, ps) => {
    const q = _qTmp.setFromEuler(_eTmp.set(th, ps, rh, 'XYZ'));
    const S = _S2.set(ARM.sx, ARM.sy, 0).applyQuaternion(q).add(WAIST_LOCAL);
    const e = (Math.hypot(ex - S.x, ey - S.y, ez - S.z) - ARM.L1) / 0.012;
    const back = Math.max(0, 0.10 - th);
    return e * e + 0.55 * th * th + 1.1 * rh * rh + 0.75 * ps * ps + 0.8 * back * back;
  };
  let best = { th: 0.25, rh: 0, ps: 0, c: 1e18 };
  for (let th = -0.3; th <= 0.6501; th += 0.06) {
    for (let rh = -0.45; rh <= 0.4501; rh += 0.06) {
      for (let ps = -0.45; ps <= 0.4501; ps += 0.06) {
        const c = cost(th, rh, ps);
        if (c < best.c) best = { th, rh, ps, c };
      }
    }
  }
  let cur = { th: best.th, rh: best.rh, ps: best.ps };
  let step = 0.03;
  for (let it = 0; it < 60 && step > 0.004; it++) {
    let improved = false;
    for (const k of ['th', 'rh', 'ps']) {
      for (const sv of [step, -step]) {
        const cand = { th: cur.th, rh: cur.rh, ps: cur.ps };
        cand[k] += sv;
        if (cand.th < -0.35 || cand.th > 0.7 || Math.abs(cand.rh) > 0.5 || Math.abs(cand.ps) > 0.5) continue;
        if (cost(cand.th, cand.rh, cand.ps) < cost(cur.th, cur.rh, cur.ps) - 1e-7) { cur = cand; improved = true; }
      }
    }
    if (!improved) step *= 0.5;
  }
  return { theta: cur.th, rho: cur.rh, psi: cur.ps, cost: cost(cur.th, cur.rh, cur.ps) };
}
// Reach pose for a hand-centre target (root-local): the forearm leans forward by β (≤ 24°, keeps the cuff above the
// stones), so the elbow sits L2 behind/above the hand toward the sitter; the torso then leans just enough to bring the
// shoulder within one upper-arm length of that elbow. β is chosen per target to minimise torso effort.
function solveReachPose(lx, lz, handYLocal) {
  const hd = Math.hypot(lx, lz) || 1;
  const ux = lx / hd, uz = lz / hd;
  let best = null;
  for (const beta of [0.05, 0.14, 0.24, 0.34, 0.42]) {
    const sb = Math.sin(beta), cb = Math.cos(beta);
    const ex = lx - sb * ARM.L2 * ux, ez = lz - sb * ARM.L2 * uz, ey = handYLocal + cb * ARM.L2;
    const r = solveTorsoForElbow(ex, ey, ez);
    const c = r.cost + 0.9 * (beta - 0.14) * (beta - 0.14);
    if (!best || c < best.c) best = { r, c, beta, ex, ey, ez };
  }
  const S = torsoShoulder(best.r, _S2);
  const px = best.ex - S.x, py = best.ey - S.y, pz = best.ez - S.z, pl = Math.hypot(px, py, pz) || 1;
  return { theta: best.r.theta, rho: best.r.rho, psi: best.r.psi, pole: [px / pl, py / pl, pz / pl], beta: best.beta };
}
// 2-bone IK with the elbow steered by pose.pole; solves for the real hand-centre offset (local x = hx).
function solveArmIKLocal(pose, target, out, arm = ARM_R_CFG) {
  _qT.setFromEuler(_eTmp.set(pose.theta, pose.psi, pose.rho, 'XYZ'));
  _qTi.copy(_qT).invert();
  const S = _S.set(arm.sx, ARM.sy, 0);
  const T = _T.copy(target).sub(WAIST_LOCAL).applyQuaternion(_qTi);
  const pole = _pole.set(pose.pole[0], pose.pole[1], pose.pole[2]).normalize().applyQuaternion(_qTi);
  const axis = _axis.copy(T);
  const q1 = out.q1, q2 = out.q2;
  let Hx = 0, Hy = 0, Hz = 0;
  for (let it = 0; it < 12; it++) {
    _v.subVectors(axis, S);
    const len = _v.length() || 1e-6;
    const maxD = ARM.L1 + ARM.L2 - 0.0012, minD = Math.abs(ARM.L1 - ARM.L2) + 0.002;
    out.err = Math.max(0, len - maxD) + Math.max(0, minD - len);
    const dist = clamp(len, minD, maxD);
    _vh.copy(_v).multiplyScalar(1 / len);
    const cosA = clamp((ARM.L1 * ARM.L1 + dist * dist - ARM.L2 * ARM.L2) / (2 * ARM.L1 * dist), -1, 1);
    const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
    _pp.copy(pole).addScaledVector(_vh, -pole.dot(_vh));
    if (_pp.lengthSq() < 1e-8) _pp.set(0, 1, 0).addScaledVector(_vh, -_vh.y);
    _pp.normalize();
    _u.copy(_vh).multiplyScalar(cosA).addScaledVector(_pp, sinA).normalize();
    q1.setFromUnitVectors(DOWN_V, _u);
    _w.copy(axis).sub(S).addScaledVector(_u, -ARM.L1);   // from elbow toward the axis target
    if (_w.lengthSq() < 1e-12) _w.copy(_u); else _w.normalize();
    // roll the upper arm about its own axis so the elbow hinge (local X) is perpendicular to the bend plane
    _wl.copy(_w).applyQuaternion(_qTmp.copy(q1).invert());
    if (Math.abs(_wl.x) > 1e-7 || Math.abs(_wl.z) > 1e-7) {
      let delta = Math.atan2(_wl.x, _wl.z);
      if (delta > Math.PI / 2) delta -= Math.PI; else if (delta < -Math.PI / 2) delta += Math.PI;
      q1.multiply(_qTmp.setFromAxisAngle(UP_V, delta));
    }
    _w2.copy(_w).applyQuaternion(_qTmp.copy(q1).invert());
    const gamma = Math.atan2(-_w2.z, -_w2.y);
    q2.setFromAxisAngle(X_V, gamma);
    // forward kinematics of the actual hand centre (offset hx along the forearm's local −X)
    _E.copy(S).addScaledVector(_u, ARM.L1);
    _H.set(arm.hx, ARM.hy, 0).applyQuaternion(q2).applyQuaternion(q1).add(_E);
    Hx = _H.x; Hy = _H.y; Hz = _H.z;
    _ev.set(T.x - Hx, T.y - Hy, T.z - Hz);
    if (_ev.length() < 0.0003) break;
    axis.addScaledVector(_ev, 0.95);
  }
  out.gap = Math.hypot(T.x - Hx, T.y - Hy, T.z - Hz);
  out.hand.set(Hx, Hy, Hz).applyQuaternion(_qT).add(WAIST_LOCAL);
  return out;
}

// ---- courtyard lap rest pose: both hands rest on the lap; the arm quaternions ARE the 2-bone IK solution ----
const LAP_RIGHT = new THREE.Vector3(-0.28, 0.76, 0.20);   // root-local hand-centre targets (world y 0.44)
const LAP_LEFT = new THREE.Vector3(0.28, 0.76, 0.20);
// while the right hand reaches over the table the free left hand rests a little closer to the body, so its
// sleeve/fingers never poke under the near table rim as the torso leans and rolls
const LAP_LEFT_PLACE = new THREE.Vector3(0.28, 0.76, 0.14);
const POLE_R = [-0.45, 1.0, -0.1];                         // elbow pole while resting (down / out / slightly back)
const POLE_L = [0.45, 1.0, -0.1];
const REST_POSE = { theta: 0.07, rho: 0.0, psi: 0.0, pole: POLE_R };
const _restSolveR = { q1: new THREE.Quaternion(), q2: new THREE.Quaternion(), err: 0, gap: 0, hand: new THREE.Vector3() };
const _restSolveL = { q1: new THREE.Quaternion(), q2: new THREE.Quaternion(), err: 0, gap: 0, hand: new THREE.Vector3() };
solveArmIKLocal(REST_POSE, LAP_RIGHT, _restSolveR, ARM_R_CFG);
solveArmIKLocal({ theta: 0.07, rho: 0.0, psi: 0.0, pole: POLE_L }, LAP_LEFT, _restSolveL, ARM_L_CFG);
const REST_ARM_Q = _restSolveR.q1.clone();
const REST_FORE_R_Q = _restSolveR.q2.clone();
const REST_ARM_L_Q = _restSolveL.q1.clone();
const REST_FORE_L_Q = _restSolveL.q2.clone();
const REST_HAND_LOCAL = _restSolveR.hand.clone();
{
  const eu = (q) => new THREE.Euler().setFromQuaternion(q, 'XYZ');
  const aR = eu(REST_ARM_Q), aL = eu(REST_ARM_L_Q), fR = eu(REST_FORE_R_Q), fL = eu(REST_FORE_L_Q);
  Object.assign(REST_SIT, {
    armRX: aR.x, armRY: aR.y, armRZ: aR.z, armLX: aL.x, armLY: aL.y, armLZ: aL.z,
    foreRX: fR.x, foreRY: fR.y, foreRZ: fR.z, foreLX: fL.x, foreLY: fL.y, foreLZ: fL.z,
  });
}
const _leftPose = { theta: 0.07, rho: 0, psi: 0, pole: POLE_L };
const _ikOutL = { q1: new THREE.Quaternion(), q2: new THREE.Quaternion(), err: 0, gap: 0, hand: new THREE.Vector3() };

function makePlacePlan(rig, g) {
  if (currentActKey !== 'go' || !goFx.group || typeof g.idx !== 'number') return null;
  const rootY = rig.root.position.y, yaw = rig.root.rotation.y;
  const rx = rig.root.position.x, rz = rig.root.position.z, cy = Math.cos(yaw), sy = Math.sin(yaw);
  const rsc = rig.root.scale.x || 1;   // IK runs in unscaled model-local units; world offsets are divided by rsc
  const toLocal = (tx, tz, yWorld) => {
    const dx = tx - rx, dz = tz - rz;
    return new THREE.Vector3((dx * cy - dz * sy) / rsc, (yWorld - rootY) / rsc, (dx * sy + dz * cy) / rsc);
  };
  const target = goPoint(g.idx);
  const Pc = toLocal(target.x, target.z, HAND_CONTACT_Y);
  const Ph = toLocal(target.x, target.z, HAND_HOVER_Y);
  const pose = solveReachPose(Pc.x, Pc.z, Pc.y);
  const captured = Array.isArray(g.captured) ? g.captured.slice() : [];
  const color = g.color || (rig.id === 'laozi' ? 'white' : 'black');
  // captured-stone pick-up & deposit cycles (deposit slot index = already deposited + other pending of same colour + k)
  const pend = pendingCaptures();
  const baseSlot = goFx.prisoners[color].length + pend[color];
  const caps = captured.map((ci, k) => {
    const cp = goPoint(ci);
    const capPc = toLocal(cp.x, cp.z, HAND_CONTACT_Y);
    const capPh = toLocal(cp.x, cp.z, HAND_HOVER_Y);
    const capPose = solveReachPose(capPc.x, capPc.z, capPc.y);
    const slot = prisonerSlot(color, baseSlot + k);
    const depPc = toLocal(slot.x, slot.z, PILE_HAND_Y);
    const depPh = toLocal(slot.x, slot.z, HAND_HOVER_Y);
    const depPose = solveReachPose(depPc.x, depPc.z, depPc.y);
    return { ci, Pc: capPc, Ph: capPh, pose: capPose, Dc: depPc, Dh: depPh, poseDep: depPose, slotIndex: baseSlot + k };
  });
  const segs = [], ev = { release: 0, grab: [], deposit: [] };
  let t = 0;
  const add = (len, fromP, fromPose, toP, toPose, arc = 0) => {
    segs.push({ t0: t, t1: t + len, fromP, fromPose, toP, toPose, arc });
    t += len; return t;
  };
  // waypoint north of the stone base, above the lap: the hand rises there before reaching forward, and returns
  // there before folding back onto the lap — so neither the hand nor the cuff sweeps low over the table edge
  const upR = new THREE.Vector3(
    lerp(REST_HAND_LOCAL.x, Ph.x, 0.45),
    (HAND_HOVER_Y - 0.04 - rootY) / rsc,
    REST_HAND_LOCAL.z + 0.01,   // directly above the lap: descend only after the hand is clear of the table front
  );
  add(0.20, REST_HAND_LOCAL, REST_POSE, upR, REST_POSE, 0);
  add(0.28, upR, REST_POSE, Ph, pose, 0.04);
  add(PLACE_TIME.descend, Ph, pose, Pc, pose, 0);
  ev.release = add(PLACE_TIME.hold, Pc, pose, Pc, pose, 0) - PLACE_TIME.hold * 0.5;
  add(PLACE_TIME.lift, Pc, pose, Ph, pose, 0);
  let curP = Ph, curPose = pose;
  caps.forEach((cap, k) => {
    add(PLACE_TIME.capMove, curP, curPose, cap.Ph, cap.pose, 0.04);
    add(PLACE_TIME.capDesc, cap.Ph, cap.pose, cap.Pc, cap.pose, 0);
    ev.grab[k] = add(PLACE_TIME.capHold, cap.Pc, cap.pose, cap.Pc, cap.pose, 0) - PLACE_TIME.capHold * 0.5;
    add(PLACE_TIME.capCarry, cap.Pc, cap.pose, cap.Dh, cap.poseDep, 0.06);
    add(PLACE_TIME.capLower, cap.Dh, cap.poseDep, cap.Dc, cap.poseDep, 0);
    ev.deposit[k] = add(PLACE_TIME.capDrop, cap.Dc, cap.poseDep, cap.Dc, cap.poseDep, 0) - PLACE_TIME.capDrop * 0.5;
    add(PLACE_TIME.capLift, cap.Dc, cap.poseDep, cap.Dh, cap.poseDep, 0);
    curP = cap.Dh; curPose = cap.poseDep;
  });
  add(0.24, curP, curPose, upR, REST_POSE, 0.02);
  add(0.19, upR, REST_POSE, REST_HAND_LOCAL, REST_POSE, 0);
  const total = t;
  const timeScale = (g.dur && g.dur > 0) ? g.dur / total : 1;
  if (timeScale !== 1) {
    segs.forEach((sg) => { sg.t0 *= timeScale; sg.t1 *= timeScale; });
    ev.release *= timeScale;
    ev.grab = ev.grab.map((v) => v * timeScale);
    ev.deposit = ev.deposit.map((v) => v * timeScale);
  }
  return {
    idx: g.idx, color, target, pose, caps, segs, ev, total: total * timeScale,
    side: Pc.x, fwd: Pc.z,
    headY: clamp(Math.atan2(Pc.x, Math.max(0.3, Pc.z)) * 0.8, -0.42, 0.42),
  };
}

function beginPlace(rig, g) {
  g.color = g.color || (rig.id === 'laozi' ? 'white' : 'black');
  g.captured = Array.isArray(g.captured) ? g.captured.slice() : [];
  g.grabbed = g.captured.map(() => false);
  g.deposited = g.captured.map(() => false);
  g.placeDone = false;
  g.held = null;
  g.plan = null;
  g.startArmQ = rig.arm_R ? rig.arm_R.quaternion.clone() : null;
  g.startForeQ = rig.forearm_R ? rig.forearm_R.quaternion.clone() : null;
  g.startArmLQ = rig.arm_L ? rig.arm_L.quaternion.clone() : null;
  g.startForeLQ = rig.forearm_L ? rig.forearm_L.quaternion.clone() : null;
  const plan = makePlacePlan(rig, g);
  if (!plan) return;
  g.plan = plan;
  // if rapid clicks already synced a stone at this point, the hand animation re-places it (remove the instant one)
  const ex = goFx.stones.get(g.idx);
  if (ex) { goFx.group.remove(ex); goFx.stones.delete(g.idx); }
  // a fresh stone carried in the right hand (it rests under the hand from the first lifted frame)
  const mesh = makeStoneMesh(g.color);
  placeOnBoard(mesh, g.idx);
  goFx.group.add(mesh);
  g.held = { mesh, kind: 'place' };
  g.meshPlace = mesh;
  goFx.pendingIdx = g.idx;
  setGoLastRing(-1);
  goFxEvent('begin', g.idx, { captured: g.captured.slice(), dur: g.dur });
}
// Events (release / grab / deposit) fire once their time is reached; the hand carries whatever stone it holds.
function updatePlaceGesture(rig, gT) {
  const g = rig.gesture;
  if (!g || g.type !== 'place' || !g.plan) return;
  const ev = g.plan.ev;
  if (!g.placeDone && gT >= ev.release) {
    g.placeDone = true;
    if (g.held && g.held.kind === 'place') {
      const mesh = g.held.mesh; g.held = null;
      placeOnBoard(mesh, g.idx);
      const old = goFx.stones.get(g.idx);
      if (old && old !== mesh) goFx.group.remove(old);
      goFx.stones.set(g.idx, mesh);
    }
    if (goFx.pendingIdx === g.idx) goFx.pendingIdx = null;
    setGoLastRing(g.idx);
    goPulse(g.idx);
    goFxEvent('release', g.idx);
  }
  g.captured.forEach((ci, k) => {
    if (!g.grabbed[k] && gT >= ev.grab[k]) {
      g.grabbed[k] = true;
      const m = goFx.stones.get(ci);
      if (m) {
        goFx.stones.delete(ci);
        g.held = { mesh: m, kind: 'prisoner', idx: ci };
        if (goFx.lastRingIdx === ci) setGoLastRing(-1);
        goFxEvent('grab', ci);
      }
    }
    if (!g.deposited[k] && gT >= ev.deposit[k]) {
      g.deposited[k] = true;
      if (g.held && g.held.kind === 'prisoner') {
        const m = g.held.mesh; g.held = null;
        const cap = g.plan.caps[k];
        const slot = prisonerSlot(g.plan.color, cap ? cap.slotIndex : goFx.prisoners[g.plan.color].length);
        m.position.set(slot.x, slot.y, slot.z);
        goFx.prisoners[g.plan.color].push(m);
        goFxEvent('deposit', ci, { pile: g.plan.color });
      }
    }
  });
}
// Read the current hand target (root-local) & torso pose from the plan's segment list.
function samplePlace(g, gT) {
  const segs = g.plan && g.plan.segs;
  if (!segs || !segs.length) return null;
  const t = clamp(gT, 0, g.plan.total);
  let seg = segs[segs.length - 1];
  for (let i = 0; i < segs.length; i++) { if (t <= segs[i].t1) { seg = segs[i]; g.curSeg = i; break; } }
  g.curT = t;
  const s = smooth01((t - seg.t0) / Math.max(1e-6, seg.t1 - seg.t0));
  const target = _pt.copy(seg.fromP).lerp(seg.toP, s);
  if (seg.arc) target.y += seg.arc * Math.sin(Math.PI * s);
  return {
    target: target.clone(),
    pose: {
      theta: lerp(seg.fromPose.theta, seg.toPose.theta, s),
      rho: lerp(seg.fromPose.rho, seg.toPose.rho, s),
      psi: lerp(seg.fromPose.psi, seg.toPose.psi, s),
      pole: [
        lerp(seg.fromPose.pole[0], seg.toPose.pole[0], s),
        lerp(seg.fromPose.pole[1], seg.toPose.pole[1], s),
        lerp(seg.fromPose.pole[2], seg.toPose.pole[2], s),
      ],
    },
  };
}
function updateGoFx(dt) {
  if (!goFx.group) return;
  for (let i = goFx.pulses.length - 1; i >= 0; i--) {
    const p = goFx.pulses[i];
    p.t += dt;
    const u = p.t / p.dur;
    if (u >= 1) { goFx.group.remove(p.mesh); p.mesh.material.dispose(); goFx.pulses.splice(i, 1); continue; }
    const s = 0.55 + 1.55 * u;
    p.mesh.scale.set(s, s, s);
    p.mesh.material.opacity = (1 - u) * 0.9;
  }
}


const WALK_Y = { archive: 0.79375 };

/* ---- Week 8-style autonomous dialogue loop ("自由对话 / 自动对话") ---- */
const autoMode = { active: false, timer: null, uiTimer: null, turnIndex: 0, stepCount: 0, nextAt: 0, busy: false };
const AUTO_INTERVAL_MS = 4200;

/* ---- Act 4 replay: automatic stepping through the imported game record ---- */
const replayAuto = { active: false, timer: null };
const REPLAY_AUTO_INTERVAL_MS = 1600;
function stopReplayAuto() {
  replayAuto.active = false;
  if (replayAuto.timer) { clearTimeout(replayAuto.timer); replayAuto.timer = null; }
}
function scheduleReplayAuto(ms = REPLAY_AUTO_INTERVAL_MS) {
  if (!replayAuto.active) return;
  if (replayAuto.timer) clearTimeout(replayAuto.timer);
  replayAuto.timer = setTimeout(runReplayAutoTick, ms);
}
async function runReplayAutoTick() {
  replayAuto.timer = null;
  if (!replayAuto.active || !state) return;
  if (state.act !== 4 || state.go.finished || state.go.cursor >= state.go.total) {
    stopReplayAuto();
    if (currentTab === 'act') renderActTab();
    return;
  }
  try {
    const p = await apiPost('/api/journey/action', { type: 'go_next' });
    if (!replayAuto.active) { applyPayload(p); return; }
    applyPayload(p);
    if (replayAuto.active && state && state.act === 4 && !state.go.finished) scheduleReplayAuto();
    else { stopReplayAuto(); if (currentTab === 'act') renderActTab(); }
  } catch (err) {
    stopReplayAuto();
    showToast(err.message || '自动落子失败', 'err');
    if (currentTab === 'act') renderActTab();
  }
}
function toggleReplayAuto() {
  if (replayAuto.active) {
    stopReplayAuto();
    if (currentTab === 'act') renderActTab();
    return;
  }
  if (!state || state.act !== 4) return;
  if (state.go.finished || state.go.cursor >= state.go.total) { showToast('此局已经终了（43 / 43 手）。', 'ok'); return; }
  replayAuto.active = true;
  if (currentTab === 'act') renderActTab();
  scheduleReplayAuto(280);
}

/* --------------------------------- helpers -------------------------------- */
function tierFor(eid) {
  const el = evidenceIndex[eid];
  return el ? el.status : 'inferred';
}

function showToast(msg, kind = 'ok', ms = 5600) {
  if (!msg) return;
  const t = $('#toast');
  t.textContent = msg;
  t.className = `toast ${kind === 'err' ? 'err' : 'ok'}`;
  t.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.add('hidden'), kind === 'err' ? 7600 : ms);
}

function showBanner(msg) {
  $('#banner-text').textContent = msg;
  $('#banner').classList.add('show');
}

function setLoading(on, msg) {
  const el = $('#loading');
  if (on) { el.textContent = msg || '正在加载 3D 场景…'; el.classList.remove('hidden'); }
  else el.classList.add('hidden');
}

async function apiGet(path) {
  const r = await fetch(path);
  let j = null;
  try { j = await r.json(); } catch (e) { j = null; }
  if (!r.ok) throw new Error((j && (j.message || j.error)) || `HTTP ${r.status}`);
  return j;
}
async function apiPost(path, body, extraHeaders) {
  const headers = { 'Content-Type': 'application/json' };
  if (extraHeaders) Object.assign(headers, extraHeaders);
  const r = await fetch(path, { method: 'POST', headers, body: JSON.stringify(body || {}) });
  let j = null;
  try { j = await r.json(); } catch (e) { j = null; }
  if (!r.ok) {
    const err = new Error((j && (j.message || j.error)) || `HTTP ${r.status}`);
    err.status = r.status; err.payload = j;
    throw err;
  }
  return j;
}

function applyMeta(payload) {
  if (!payload) return;
  if (payload.llm) llm = payload.llm;
  if (payload.logs_summary) logsSummary = payload.logs_summary;
  if (payload.state) state = payload.state;
}

function applyPayload(payload, opts = {}) {
  applyMeta(payload);
  const stage = payload.result && payload.result.stage;
  const placeCmds = Array.isArray(stage) ? stage.filter((c) => c && c.op === 'gesture' && c.gesture === 'place' && typeof c.idx === 'number') : [];
  const placeCmd = placeCmds[0] || null;
  // go_prev / go_restart (board rolled back): drop queued / running placements first, then resync stones & piles
  if (state && state.act === 4 && payload.result && payload.result.ok !== false && payload.result.go_summary && !placeCmds.length) {
    cancelGoPlacements();
  }
  // the just-requested place command(s) are still only in `stage` (not yet queued by handleResult): protect
  // their captured stones from being swept away and keep their prisoners off the pile until the hand carries them
  let extraSkip = null, extraPend = null;
  for (const c of placeCmds) {
    if (Array.isArray(c.captured) && c.captured.length) {
      if (!extraSkip) { extraSkip = new Set(); extraPend = { white: 0, black: 0 }; }
      for (const k of c.captured) extraSkip.add(k);
      const col = c.color || (c.actor === 'laozi' ? 'white' : 'black');
      extraPend[col] += c.captured.length;
    }
  }
  if (currentActKey === 'go' && root && goFx.group) syncGoBoard(placeCmd ? placeCmd.idx : null, extraSkip, extraPend);
  if (payload.result && !opts.skipResult) handleResult(payload.result);
  renderUI();
}

function handleResult(res) {
  if (!res) return;
  if (res.message) showToast(res.message, res.ok ? 'ok' : 'err', res.ok ? 5200 : 6800);
  if (res.card) showCard(res.card);
  if (res.stage && res.stage.length) applyStage(res.stage);
  if (res.ripple) triggerRipple();
  if (res.summary) showEnding(res.summary);
  if (res.transition) switchActByNum(res.transition);
}

function cardFromEvidence(eid) {
  const el = evidenceIndex[eid];
  if (!el) return null;
  const ex = el.extra || {};
  const card = {
    element_id: eid, name: el.name, english_name: el.english_name, status: el.status, tier_zh: TIER_ZH[el.status],
    category: el.category, reasoning: el.reasoning || '', basis_quote: el.basis_quote || '', detail: ex.detail || '',
    source_ids: el.source_id_list || el.source_ids || [], is_ledger: !!ex.is_ledger,
    in_ledger: !!(state && state.ledger.some((x) => x.id === eid)), act: ex.act || 'luoyi',
    act_name: ex.act_name || '洛邑礼院（Week 8 原要素）', week09_source_note: ex.week09_source_note || '',
    in_world_db: !ex.is_ledger,
  };
  for (const k of ['quote', 'gloss', 'source_label', 'sayings', 'you_long_quote', 'you_long_source']) if (ex[k] !== undefined) card[k] = ex[k];
  return card;
}

/* ------------------------------- card rendering --------------------------- */
function showCard(card) {
  if (!card) return;
  cardData = card;
  const box = $('#card');
  const status = card.status || 'inferred';
  const act = state ? state.act : 0;
  const parts = [];
  parts.push(`<button class="card-close" data-close-card aria-label="关闭证据卡">×</button>`);
  parts.push(`<div class="card-head">${badge(status)}<span class="card-name">${esc(card.name)}</span>
    <span class="card-flag ${card.in_ledger ? 'ledger' : ''}">${card.is_ledger ? (card.in_ledger ? '已入行旅账本' : '行旅账本 · 未入账') : '证据透视'}</span></div>`);
  if (card.english_name) parts.push(`<div class="card-en">${esc(card.english_name)}</div>`);
  if (card.detail) parts.push(`<div class="card-sec">${esc(card.detail)}</div>`);
  if (card.quote) parts.push(`<div class="card-sec card-quote">${esc(card.quote)}</div>`);
  if (card.gloss) parts.push(`<div class="card-sec">${esc(card.gloss)}</div>`);
  if (card.source_label) parts.push(`<div class="card-sec card-src">出处：${esc(card.source_label)}</div>`);
  if (card.you_long_quote) parts.push(`<div class="card-sec"><b>孔子“犹龙”之叹：</b>「${esc(card.you_long_quote)}」<span class="card-src">（${esc(card.you_long_source || '')}）</span></div>`);
  if (card.later_echo) parts.push(`<div class="card-echo">${esc(card.later_echo.label)} · ${esc(card.later_echo.era)}</div>`);
  if (card.reasoning) parts.push(`<div class="card-sec"><b>为何标为「${TIER_ZH[status]}」：</b>${esc(card.reasoning)}</div>`);
  if (card.basis_quote) parts.push(`<div class="card-sec"><b>依据：</b>${esc(card.basis_quote)}</div>`);
  if (card.week09_source_note) parts.push(`<div class="card-sec card-src">来源标注：${esc(card.week09_source_note)}</div>`);
  if (card.source_ids && card.source_ids.length) parts.push(`<div class="card-sec card-src">来源 ID：${card.source_ids.map(esc).join(' · ')}</div>`);

  const actions = [];
  if (act === 1 && card.element_id === 'gate-carriage') {
    const packed = new Set(state.gate.packed);
    for (const [k, lab] of [['carriage', '一乘车'], ['horses', '两马'], ['servant', '一竖子']]) {
      if (!packed.has(k)) actions.push(`<button class="primary small" data-card-pack="${k}">收入行囊：${lab}</button>`);
    }
  }
  if (act === 1 && card.element_id === 'gate-kit') {
    const packed = new Set(state.gate.packed);
    for (const [k, lab] of [['slips', '礼简'], ['xiu', '束脩'], ['rain', '蓑衣']]) {
      if (!packed.has(k)) actions.push(`<button class="small" data-card-pack="${k}">${lab} · 收入行囊</button>`);
    }
  }
  if (card.element_id && card.element_id.startsWith('person:') && state) {
    const aid = card.element_id.split(':')[1];
    if (state.dialogue.agents.includes(aid)) actions.push(`<button class="small" data-card-talk="${aid}">在右侧与${aid === 'confucius' ? '孔丘' : '老聃'}自由对话</button>`);
  }
  if (act === 5 && card.element_id === 'river-words' && !state.river.chosen && card.sayings) {
    for (const s of card.sayings) actions.push(`<button class="small" data-card-say="${s.key}">只带走这句：${esc(s.short)}</button>`);
  }
  if (card.element_id && card.element_id.startsWith(PREFIX_ARCHIVE) && act === 3) {
    const key = card.element_id.slice(PREFIX_ARCHIVE.length);
    if (['eclipse', 'masters', 'shiyi', 'boqin'].includes(key)) actions.push(`<button class="small primary" data-card-ask="${key}">取此简请问老聃</button>`);
  }
  if (actions.length) parts.push(`<div class="card-actions">${actions.join('')}</div>`);

  box.className = `card ${status}`;
  box.innerHTML = parts.join('');
}

function hideCard() {
  cardData = null;
  $('#card').classList.add('hidden');
}

/* ------------------------------- header / UI ------------------------------- */
function renderHeader() {
  if (!state) return;
  $('#stepper').innerHTML = state.route.map((r) => {
    const cls = r.current ? 'current' : r.done ? 'done' : '';
    return `<div class="step ${cls}" title="${esc(r.name)}"><span class="n">${esc(r.n)}</span><span>${esc(r.name)}</span></div>`;
  }).join('');
  const t = state.tally;
  $('#tally').innerHTML = `账本 <b>${t.total}</b> · <span class="t-ev">据 ${t.evidenced}</span> · <span class="t-in">推 ${t.inferred}</span> · <span class="t-iv">设 ${t.invented}</span>`;
}

function renderHud() {
  if (!state) return;
  const key = ACT_KEYS[state.act - 1];
  const t = ACT_TEXT[key];
  $('#act-kicker').textContent = `第 ${t.n} 幕 / 5 · 五幕行旅`;
  $('#act-title').textContent = `${t.title} · ${t.subtitle}`;
  $('#act-claim').textContent = t.claim || '';
  $('#act-claim').style.display = t.claim ? '' : 'none';
  const cfg = ACT_CONFIGS[key];
  $('#view-bar').innerHTML = cfg.views.map((v, i) => `<button data-view="${i}">${esc(v.name)}</button>`).join('');
}

function renderUI() {
  if (!state) return;
  renderHeader();
  renderHud();
  if (currentTab === 'act') renderActTab();
  if (currentTab === 'talk') renderTalkTab(true);
  if (currentTab === 'ledger') renderLedgerTab();
  updateLabelTiers();
}

function updateLabelTiers() {
  // labels are static per scene; refresh only if ledger state changes card-related visuals (no-op placeholder)
}

function activateTab(name) {
  currentTab = name;
  $$('#tabs button').forEach((b) => b.classList.toggle('active', b.dataset.tab === name));
  ['act', 'talk', 'ledger'].forEach((n) => $(`#tab-${n}`).classList.toggle('hidden', n !== name));
  if (name === 'act') renderActTab();
  if (name === 'talk') renderTalkTab(true);
  if (name === 'ledger') renderLedgerTab();
}

/* ------------------------------- act panel -------------------------------- */
function actIntro(key) {
  const t = ACT_TEXT[key];
  return `<div class="act-claim-box">${t.claim ? `<div class="claim">${esc(t.claim)}</div>` : ''}<div class="design">${esc(t.design)}</div><div class="hist">${esc(t.history)}</div></div>`;
}

function renderActTab() {
  const key = ACT_KEYS[state.act - 1];
  const el = $('#tab-act');
  let html = actIntro(key);
  if (key === 'gate') html += renderGatePanel();
  if (key === 'wilds') html += renderWildsPanel();
  if (key === 'archive') html += renderArchivePanel();
  if (key === 'go') html += renderGoPanel();
  if (key === 'river') html += renderRiverPanel();
  html += `<hr class="rule"><div class="muted">${esc(ACT_TEXT[key].talkTip)} 需要时打开“自由对话”页；点击左侧 3D 场景中的器物或悬浮铭牌可打开证据卡。</div>`;
  el.innerHTML = html;
}

function renderGatePanel() {
  const packed = new Set(state.gate.packed);
  const items = state.game_constants.gate_items;
  const rows = Object.entries(items).map(([k, it]) => {
    const isPacked = packed.has(k);
    return `<div class="check-row ${isPacked ? 'packed' : ''}">
      <span class="ck-req ${it.required ? 'must' : ''}">${it.required ? '必选' : '可选'}</span>
      <div class="ck-main"><div class="ck-name">${esc(it.name)} <span class="muted">· ${esc(it.sub)}</span></div></div>
      <button class="${it.required ? 'primary' : ''} small" data-action="pack_item" data-item="${k}" ${isPacked ? 'disabled' : ''}>${isPacked ? '已收入' : '收入行囊'}</button>
    </div>`;
  }).join('');
  const canDepart = ['carriage', 'horses', 'servant'].every((k) => packed.has(k));
  return `<h4>行装清单（3 件必选 · 3 件可选）</h4>
    <div class="checklist">${rows}</div>
    <div class="btn-col">
      <button class="primary wide big" data-action="depart_gate" ${canDepart ? '' : 'disabled'}>揖别启程 → 宋郑之野</button>
      ${canDepart ? '' : '<div class="muted">集齐有据的三件（一乘车、两马、一竖子）方可启程。</div>'}
    </div>`;
}

function renderWildsPanel() {
  const visited = new Set(state.wilds.visited);
  const stops = state.game_constants.wilds_stops;
  const cards = Object.entries(stops).map(([k, s]) => {
    const v = visited.has(k);
    const extraCls = k === 'ford' ? 'ford' : '';
    return `<div class="stop-card ${extraCls} ${v ? 'visited' : ''}">
      <div class="stop-head"><span class="stop-name">${esc(s.name)}</span><span>${badge(s.tier)}${v ? ' <span class="card-flag ledger">已记下</span>' : ''}</span></div>
      <div class="stop-sub">${esc(s.note)}</div>
      ${v ? `<div class="stop-quote">「${esc(s.quote)}」</div><div class="stop-note">${esc(s.gloss)} <br><span class="card-src">—— ${esc(s.source_label)}${s.later_echo ? ' · 东汉后世回响，不入前518年角色之口' : ''}</span></div>` : ''}
      <div class="btn-row"><button class="${v ? 'small' : 'primary small'}" data-action="visit_stop" data-stop="${k}">${v ? '再看一次见闻' : '记下见闻'}</button></div>
    </div>`;
  }).join('');
  const all = ['song', 'zheng', 'ford'].every((k) => visited.has(k));
  return `<div class="counter-big"><span class="num">0</span><span class="lbl">条 · 可完全核实者（田野只给线索，不给“足征”的结论）</span></div>
    ${cards}
    <div class="btn-col">
      <button class="primary wide big" data-action="leave_wilds" ${all ? '' : 'disabled'}>继续西行 → 周守藏室</button>
      ${all ? '' : '<div class="muted">三处都停过之后，方可西入洛邑。</div>'}
    </div>`;
}

function renderArchivePanel() {
  const asked = new Set(state.archive.asked);
  const keys = state.game_constants.slip_keys;
  const slips = keys.map((k) => {
    const el = evidenceIndex[PREFIX_ARCHIVE + k];
    const ex = (el && el.extra) || {};
    const short = (el ? el.name : k).replace(/^问礼·/, '').split('（')[0];
    const isAsked = asked.has(k);
    return `<button class="slip-btn ${isAsked ? 'asked' : ''}" data-action="ask_slip" data-key="${k}">
      <div class="sl-t">${badge('evidenced')} ${esc(short)}</div>
      <div class="sl-s">${isAsked ? '已问 · 点击重听' : esc((ex.gloss || '').slice(0, 26) + '…')}</div>
    </button>`;
  }).join('');
  const r = state.archive.reply;
  let reply = '';
  if (r) {
    reply = `<div class="reply-box" id="archive-reply">
      <div class="rb-title">${r.silent ? '老聃默然' : `老聃答 · ${esc(r.title)}`} ${badge(r.tier)}</div>
      <div class="rb-quote">${r.silent ? esc(r.quote) : `「${esc(r.quote)}」`}</div>
      <div class="rb-gloss">${esc(r.gloss)}</div>
      <div class="rb-src">—— ${esc(r.source_label)}</div>
    </div>`;
  } else {
    reply = '<div class="reply-box"><div class="rb-gloss">案上四枚竹简。取一枚请问老聃，或请他默然——礼案不是训诫，是有出处的对答。</div></div>';
  }
  const canLeave = asked.size >= 1;
  return `<h4>四枚礼案竹简（据《礼记·曾子问》· 只取原文）</h4>
    <div class="slip-list">${slips}</div>
    <div class="btn-row"><button class="small" data-action="ask_silence">请老聃默然</button></div>
    ${reply}
    <div class="btn-col">
      <button class="primary wide big" data-action="leave_archive" ${canLeave ? '' : 'disabled'}>辞别老聃，入庭弈棋 →</button>
      ${canLeave ? '' : '<div class="muted">至少请问一则礼案，才可辞别。</div>'}
    </div>
    <div class="muted" style="margin-top:6px">四案全问：账本“据”由 5 增至 8，总账 18 条。</div>`;
}

function renderGoPanel() {
  const g = state.go;
  const N = state.game_constants.go_n;
  const total = g.total;
  const lastIdx = g.last_move ? g.last_move.idx : -1;
  const stars = N === 19
    ? new Set(['3,3', '3,9', '3,15', '9,3', '9,9', '9,15', '15,3', '15,9', '15,15'])
    : new Set(['3,3', '3,13', '13,3', '13,13', '8,8']);
  let cells = '';
  for (let i = 0; i < N * N; i++) {
    const r = Math.floor(i / N), c = i % N, v = g.board[i];
    const cls = ['go-cell'];
    if (c === 0) cls.push('edge-l');
    if (c === N - 1) cls.push('edge-r');
    if (r === 0) cls.push('edge-t');
    if (r === N - 1) cls.push('edge-b');
    if (stars.has(`${r},${c}`)) cls.push('star');
    if (v === 1) cls.push('black'); else if (v === 2) cls.push('white');
    if (i === lastIdx) cls.push('last');
    cells += `<div class="${cls.join(' ')}" title="（${r + 1},${c + 1}）"><span class="dot"></span><span class="stone"></span></div>`;
  }
  const comments = g.commentary.slice(-4).map((c) => `<div>${esc(c)}</div>`).join('') || '<div class="muted">尚未开始对弈：盘上只有四枚座子（黑白各二，对角星位）。点「下一手」或「自动落子」逐手推进；下方弈语为本项目为这盘对局所配的旁白。</div>';
  const pct = Math.round((g.cursor / Math.max(1, total)) * 100);
  const lastMoveTxt = g.last_move ? `第 ${g.last_move.n} 手 · ${g.last_move.color === 'white' ? '白' : '黑'}（${g.last_move.x + 1},${g.last_move.y + 1}）` : '尚未落子（仅四座子）';
  return `<div class="go-status">
      <span>对弈 ${g.cursor} / ${total} 手</span><span>黑 ${state.go_summary.black} 子</span><span>白 ${state.go_summary.white} 子</span>
      <span>黑提白 ${g.captures_black}</span><span>白提黑 ${g.captures_white}</span><span>${g.finished ? '对弈已毕' : '对弈中'}</span>
    </div>
    <div class="go-progress" title="对弈进度"><span style="width:${pct}%"></span></div>
    <div class="replay-bar">
      <button class="small" data-action="go_prev" ${g.cursor <= 0 ? 'disabled' : ''}>◀ 上一手</button>
      <button class="small primary" data-action="go_next" ${g.finished ? 'disabled' : ''}>下一手 ▶</button>
      <button class="small ${replayAuto.active ? 'active' : ''}" data-replay-auto="1">${replayAuto.active ? '⏸ 暂停自动落子' : '▶ 自动落子'}</button>
      <button class="small" data-action="go_restart" ${g.cursor <= 0 ? 'disabled' : ''}>↺ 从头重来</button>
    </div>
    <div class="go-board static ${g.finished ? 'finished' : ''}" id="go-board" style="grid-template-columns: repeat(${N}, 1fr)">${cells}</div>
    <div class="go-commentary">${comments}</div>
    <div class="muted replay-note">老聃执白、孔丘执黑，四枚座子（黑白各二）、白先、共 43 手着法；你在东席逐手或自动续弈。当前：<b>${esc(lastMoveTxt)}</b>。十九道盘制与材质属推，对弈与落子交互为设。</div>
    <h4>弈中论道 · 与对坐二老谈“弈之道”</h4>
    <div class="talk-actions">
      <button class="small" data-auto-toggle="1" id="btn-go-auto">${autoMode.active ? '⏸ 暂停自动论道' : '▶ 自动论道：孔老隔枰边弈边谈'}</button>
    </div>
    <div class="quick-prompts" style="margin-top:6px">
      <button class="small" data-ask-agent="laozi" data-prompt="这盘棋，先生观来“弈”中何者为要？">问老聃：此局“不争”在何处？</button>
      <button class="small" data-ask-agent="confucius" data-prompt="夫子观这盘棋，敢问“君子无所争……其争也君子”于弈中何解？">问孔丘：何谓“其争也君子”？</button>
      <button class="small" data-ask-agent="laozi" data-prompt="先生常言上善若水。眼前这盘棋，何处见“不争”之味？">问老聃：弈与水何以相通？</button>
      <button class="small" data-ask-agent="confucius" data-prompt="夫子既言“游于艺”，又言“不有博弈者乎，为之犹贤乎已”。对弈可当游于艺否？">问孔丘：对弈可当“游于艺”否？</button>
    </div>
    <div class="muted" style="margin:4px 0 6px">对弈到哪一手，对话就扣住哪一手的盘面与形势（手数、落子、提子、弈语）。点上面任一句会切到“自由对话”并填入问题（二老隔枰面对面）；开启“自动论道”后，孔丘（南席）与老聃（北席）坐席上轮流谈“争 / 不争”——孔丘本“其争也君子”“游于艺”，老聃本“不争”“上善若水”“处下”。每次发言均为真实 DeepSeek 调用并计费。</div>
    <div class="btn-row">
      <button class="small" data-action="inspect_board">观弈盘 · 盘制与来源（推/设）</button>
    </div>
    <div class="btn-col">
      <button class="primary wide big" data-action="leave_court" ${g.finished ? '' : 'disabled'}>往洛邑河边 → 临水赠言</button>
    </div>
    <div class="muted" style="margin-top:6px">弈之存在 ${badge('evidenced')}；汉魏 17 道与隋唐以后 19 道盘制、材质与棋风 ${badge('inferred')}；老聃孔丘对弈一局（19 路 · 43 手）与落子交互 ${badge('invented')}。</div>`;
}

function renderRiverPanel() {
  const rv = state.river;
  const el = evidenceIndex['river-words'];
  const ex = (el && el.extra) || {};
  const sayings = ex.sayings || [];
  if (!rv.chosen) {
    const cards = sayings.map((s) => `<div class="saying-card">
        <div class="sc-q">「${esc(s.q)}」</div>
        <div class="sc-g">${esc(s.g)}</div>
        <div class="sc-src">—— ${esc(s.src)} · ${badge('evidenced')}</div>
        <button class="primary small" data-action="choose_saying" data-key="${esc(s.key)}">只带走这一句：${esc(s.short)}</button>
      </div>`).join('');
    return `<h4>三句赠言 · 只能选一句带走</h4>${cards}
      <div class="muted" style="margin-top:8px">选择后：水面起涟漪，孔子叹“其犹龙邪”，并展开五幕账本。三句赠言与“犹龙”之叹有《史记》原文；河边送别与三选一、涟漪分别为推与设。</div>`;
  }
  const s = rv.chosen_data || {};
  return `<h4>你只带走了一句 ${badge('evidenced')}</h4>
    <div class="saying-card chosen"><div class="sc-q">「${esc(s.q)}」</div><div class="sc-g">${esc(s.g)}</div><div class="sc-src">—— ${esc(s.src)} · ${esc(s.short)}</div></div>
    <div class="ending-quote">「${esc(ex.you_long_quote || '')}」<br><span class="card-src">—— 孔子“犹龙”之叹，${esc(ex.you_long_source || '《史记·老子韩非列传》')}</span></div>
    ${state.complete ? '' : `<div class="btn-col"><button class="primary wide big" data-action="finish_journey">展开行旅账本 · 结束行旅</button></div>`}
    ${state.complete ? `<div class="btn-col"><button class="primary wide big" data-action="reset">重新启程（重置五幕）</button><button class="wide" data-tab-jump="ledger">查看行旅账本</button></div>` : ''}`;
}

/* ------------------------------- talk panel ------------------------------- */
function renderTalkTab(keepDraft = true) {
  const el = $('#tab-talk');
  const draft = keepDraft ? ($('#talk-input')?.value ?? '') : '';
  const key = ACT_KEYS[state.act - 1];
  const agents = state.dialogue.agents;
  const names = state.dialogue.agent_names;
  if (!agents.includes(selectedAgent)) selectedAgent = agents[0];
  const chips = agents.map((a) => `<button class="agent-chip ${a === selectedAgent ? 'active' : ''}" data-agent="${a}">${esc(names[a] || a)}</button>`).join('');
  const playerKey = getPlayerApiKey();
  const hasPlayerKey = !!playerKey;
  const statusCls = hasPlayerKey ? 'ok' : 'warn';
  const statusTxt = hasPlayerKey
    ? `玩家 Key 已就绪（${esc(maskPlayerApiKey(playerKey))}）· 模型 ${esc(llm.model || 'deepseek-chat')} · 累计真实调用 ${logsSummary.total_calls} 次 · $${Number(logsSummary.total_cost_usd || 0).toFixed(6)}`
    : '未输入玩家 DeepSeek API Key：自由对话与自动对话不会使用服务器端 Key，也不会伪造模型答话。请在下方输入你自己的 Key。';

  const msgs = state.dialogue.messages;
  let logHtml = '';
  if (!msgs.length) {
    logHtml = `<div class="msg sys">还没有对话。点击下方建议问题，或直接输入你想对${esc(names[selectedAgent] || '')}说的话。</div>`;
  } else {
    logHtml = msgs.map((m) => {
      if (m.role === 'player') return `<div class="msg player">${esc(m.text)}</div>`;
      const tel = m.telemetry || {};
      const tags = `${m.auto ? '<span class="m-mood auto">自动' + (m.walk_target ? '·走动' : '') + '</span>' : ''}${m.mood ? `<span class="m-mood">${esc(m.mood)}</span>` : ''}${m.action === 'remain_silent' ? '<span class="m-mood">默然</span>' : ''}${m.action === 'bow' ? '<span class="m-mood">作揖</span>' : ''}`;
      const meta = tel.model ? `<div class="m-meta">${esc(tel.model)} · ${esc(tel.latency_ms)} ms · ${esc((tel.usage || {}).total_tokens || 0)} tokens · $${Number(tel.cost_usd || 0).toFixed(6)}</div>` : '';
      return `<div class="msg agent"><span class="m-name">${esc(m.name)}</span><span class="m-text">${esc(m.text)}</span>${tags}${meta}</div>`;
    }).join('');
  }
  const prompts = (QUICK_PROMPTS[key] && QUICK_PROMPTS[key][selectedAgent]) || [];
  const promptHtml = prompts.map((p) => `<button class="small" data-prompt="${esc(p)}">${esc(p)}</button>`).join('');
  const autoHtml = agents.map((a) => `<button class="small" data-auto="${a}">让${esc(names[a] || a)}自主一言</button>`).join('');

  el.innerHTML = `
    <div class="talk-top"><span class="muted">在场可对话：</span>${chips}</div>
    <div class="llm-status ${statusCls}">${statusTxt}</div>
    <div class="key-box">
      <div class="key-row">
        <input id="player-key-input" type="password" maxlength="200" autocomplete="off" spellcheck="false" placeholder="${hasPlayerKey ? `已保存 ${esc(maskPlayerApiKey(playerKey))}；输入新 Key 可替换` : '输入你的 DeepSeek API Key（sk-…）'}" />
        <button id="player-key-save" class="small primary">保存 Key</button>
        ${hasPlayerKey ? '<button id="player-key-clear" class="small">清除</button>' : ''}
      </div>
      <div class="key-note">Key 仅保存在本标签页 sessionStorage；仅随自由对话/自动对话请求经同源 Cloudflare Function 临时转发至 DeepSeek，不写入项目 <code>.env</code>、日志或数据库，关闭标签页即清除。费用由你的 DeepSeek 账户承担。</div>
    </div>
    <div class="auto-row">
      <button id="btn-auto-mode" class="${autoMode.active ? 'active' : 'primary'}">${autoMode.active ? '⏸ 暂停自动对话' : '▶ 开启自动对话'}</button>
      <span id="auto-mode-status" class="auto-status"></span>
    </div>
    <div class="quick-prompts">${promptHtml}</div>
    <div class="talk-log" id="talk-log">${logHtml}</div>
    <div class="talk-input">
      <input id="talk-input" type="text" maxlength="200" autocomplete="off" placeholder="对${esc(names[selectedAgent] || '')}说…（回车发送）" value="${esc(draft)}" />
      <button id="talk-send" class="primary">说</button>
    </div>
    <div class="talk-actions">${autoHtml}</div>
    <div class="talk-note">「开启自动对话」参照 Week 8 的“自由演算”：在场者每约 4.2 秒轮流自主行动一次（发言 / 走动 / 作揖 / 默然，对弈中则坐着谈弈道），由真实 DeepSeek 生成并驱动 3D 人物；可随时暂停，费用逐笔留痕。每次发言只发送当前场景的局部感知与检索到的前 518 年可及史料（后世文本屏蔽）；答话若含后世书名、朝代词或后世棋经/“围棋”等词会被“时代越界拦截”退回；模型、耗时、tokens 与美元成本显示在消息下方，并在本次浏览器会话中汇总。对弈一幕的对话会扣住当前棋局（手数、提子、最近落点与评语），孔丘从“其争也君子 / 游于艺”论争中有礼，老聃从“不争 / 上善若水 / 处下”论不争之德。</div>
    ${hasPlayerKey ? '' : '<div class="muted" style="margin-top:6px">提示：不输入 Key 也可走完五幕规则、走动与 3D 对弈全部流程；只有自由对话与自动对话需要你自己的 DeepSeek Key，服务器端 Key 不会用于这两项。</div>'}`;

  const input = $('#talk-input');
  const send = $('#talk-send');
  const keyInput = $('#player-key-input');
  const keySave = $('#player-key-save');
  const commitKey = () => {
    const v = ((keyInput && keyInput.value) || '').trim();
    if (!v) { showToast('请输入你的 DeepSeek API Key。', 'err', 4000); if (keyInput) keyInput.focus(); return; }
    setPlayerApiKey(v);
    showToast('已保存玩家 DeepSeek Key（仅本标签页）。', 'ok', 3200);
    renderTalkTab(true);
  };
  if (keySave) keySave.addEventListener('click', commitKey);
  if (keyInput) keyInput.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); commitKey(); } });
  const keyClear = $('#player-key-clear');
  if (keyClear) keyClear.addEventListener('click', () => {
    setPlayerApiKey('');
    if (autoMode.active) stopAutoMode('已清除玩家 API Key：自动对话已停止。');
    else showToast('已清除本标签页保存的玩家 Key。', 'ok', 3200);
    renderTalkTab(true);
  });
  const doSend = () => {
    const text = input.value.trim();
    if (!text) { input.focus(); return; }
    sendDialogue(text, send, input);
  };
  send.addEventListener('click', doSend);
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); doSend(); } });
  const log = $('#talk-log');
  if (log && log.lastElementChild) {
    try { log.lastElementChild.scrollIntoView({ block: 'nearest' }); } catch (e) { /* ignore */ }
  }
  updateAutoModeUI();
}

async function sendDialogue(text, btn, input) {
  const key = getPlayerApiKey();
  if (!key) {
    showToast('请先在下方输入你自己的 DeepSeek API Key（不会使用服务器端 Key）。', 'err', 6000);
    const ki = $('#player-key-input'); if (ki) ki.focus();
    return;
  }
  if (btn) btn.disabled = true;
  try {
    const p = await apiPost('/api/dialogue/say', { agent_id: selectedAgent, text }, { 'X-DeepSeek-Key': key });
    applyMeta(p);
    state = p.state;
    if (p.result && p.result.stage) applyStage(p.result.stage);
    showToast(`${state.dialogue.agent_names[selectedAgent] || selectedAgent} 已回应（真实 API）。`, 'ok', 3600);
    renderHeader();
    renderTalkTab(false);
  } catch (err) {
    showToast(err.message || '对话请求失败', 'err', 7600);
    if (err.status === 503) llm = (err.payload && err.payload.llm) || llm;
    if (err.status === 401 || err.status === 503) renderTalkTab(true);
    else if (input) input.focus();
  } finally {
    const b = $('#talk-send'); if (b) b.disabled = false;
  }
}

async function sendAuto(agentId, btn) {
  const key = getPlayerApiKey();
  if (!key) {
    showToast('请先在“自由对话”页输入你自己的 DeepSeek API Key（不会使用服务器端 Key）。', 'err', 6000);
    return;
  }
  if (btn) btn.disabled = true;
  try {
    const p = await apiPost('/api/dialogue/auto', { agent_id: agentId }, { 'X-DeepSeek-Key': key });
    applyMeta(p); state = p.state;
    if (p.result && p.result.stage) applyStage(p.result.stage);
    const actTxt = { speak: '发言', bow: '作揖', walk: '走动', remain_silent: '默然' }[p.result && p.result.action] || '行动';
    showToast(`${state.dialogue.agent_names[agentId] || agentId} 自主${actTxt}（真实 API）。`, 'ok', 3600);
    renderHeader();
    renderTalkTab(true);
  } catch (err) {
    showToast(err.message || '自主推演失败', 'err', 7600);
    if (err.status === 503) llm = (err.payload && err.payload.llm) || llm;
    renderTalkTab(true);
  } finally {
    if (btn) btn.disabled = false;
  }
}

/* ---- 自动对话（参照 Week 8 自由演算：定时器让在场者轮流自主行动，真实 API） ---- */
function autoNextAgent() {
  const agents = (state && state.dialogue && state.dialogue.agents) || [];
  if (!agents.length) return null;
  return agents[autoMode.turnIndex % agents.length];
}

function updateAutoModeUI() {
  const btn = document.getElementById('btn-auto-mode');
  const st = document.getElementById('auto-mode-status');
  const goBtn = document.getElementById('btn-go-auto');
  const label = autoMode.active ? '⏸ 暂停自动对话' : '▶ 开启自动对话';
  if (btn) { btn.textContent = label; btn.classList.toggle('active', autoMode.active); btn.classList.toggle('primary', !autoMode.active); }
  if (goBtn) { goBtn.textContent = autoMode.active ? '⏸ 暂停自动论道' : '▶ 自动论道：孔老隔枰边弈边谈'; goBtn.classList.toggle('active', autoMode.active); }
  if (st) {
    const names = (state && state.dialogue && state.dialogue.agent_names) || {};
    const next = autoNextAgent();
    if (autoMode.active) {
      const remain = Math.max(0, Math.ceil((autoMode.nextAt - performance.now()) / 1000));
      st.innerHTML = `<span class="auto-dot">●</span> 自动对话进行中 · 已自动 <b>${autoMode.stepCount}</b> 步 · 下一位：<b>${esc(names[next] || next || '—')}</b>（${autoMode.busy ? '思考中…' : `约 ${remain}s 后`}）`;
    } else {
      st.textContent = autoMode.stepCount > 0
        ? `已暂停 · 本轮自动对话已进行 ${autoMode.stepCount} 步（全部记入成本账本）`
        : '开启后在场者每约 4.2 秒轮流自主发言 / 走动 / 作揖 / 默然；对弈中则坐着谈弈道（每步真实 API，计入成本账本）。';
    }
  }
}

function scheduleAutoTick(ms) {
  if (autoMode.timer) clearTimeout(autoMode.timer);
  autoMode.nextAt = performance.now() + ms;
  autoMode.timer = setTimeout(runAutoTick, ms);
}

async function runAutoTick() {
  autoMode.timer = null;
  if (!autoMode.active) return;
  const key = getPlayerApiKey();
  if (!key) { stopAutoMode('未输入玩家 DeepSeek API Key：自动对话已停止。'); return; }
  if (autoMode.busy || !state) { scheduleAutoTick(900); return; }
  const agents = state.dialogue.agents || [];
  if (!agents.length) { stopAutoMode('此刻没有可对话者：自动对话已暂停。'); return; }
  const aid = agents[autoMode.turnIndex % agents.length];
  autoMode.turnIndex++;
  autoMode.busy = true;
  autoMode.nextAt = performance.now() + 60000;
  updateAutoModeUI();
  try {
    const p = await apiPost('/api/dialogue/auto', { agent_id: aid }, { 'X-DeepSeek-Key': key });
    applyMeta(p);
    state = p.state;
    if (p.result && p.result.stage) applyStage(p.result.stage);
    autoMode.stepCount++;
    const res = p.result || {};
    const actTxt = { speak: '发言', bow: '作揖', walk: '起身走动', remain_silent: '默然' }[res.action] || '行动';
    showToast(`自动对话 · ${state.dialogue.agent_names[aid] || aid} ${actTxt}：「${(res.reply || '').slice(0, 44)}」`, 'ok', 4600);
    renderHeader();
    if (currentTab === 'talk') renderTalkTab(true);
    else if (currentTab === 'act') renderActTab();
    else if (currentTab === 'ledger') renderLedgerTab();
  } catch (err) {
    if (err.status === 503) llm = (err.payload && err.payload.llm) || llm;
    stopAutoMode(err.message || '自动对话失败，已暂停。');
    return;
  } finally {
    autoMode.busy = false;
  }
  if (autoMode.active) {
    scheduleAutoTick(AUTO_INTERVAL_MS);
    updateAutoModeUI();
  }
}

function startAutoMode() {
  if (!getPlayerApiKey()) {
    const msg = '未输入玩家 DeepSeek API Key：请先在“自由对话”页输入你自己的 Key 后再开启自动对话。本页面不会使用服务器端 Key，也不会伪造模型回答。';
    showToast(msg, 'err', 7600);
    showBanner(msg);
    return;
  }
  if (autoMode.active) return;
  autoMode.active = true;
  autoMode.turnIndex = 0;
  autoMode.stepCount = 0;
  if (autoMode.uiTimer) clearInterval(autoMode.uiTimer);
  autoMode.uiTimer = setInterval(updateAutoModeUI, 500);
  scheduleAutoTick(600);
  if (currentTab !== 'talk') activateTab('talk');
  updateAutoModeUI();
}

function stopAutoMode(reason = '') {
  autoMode.active = false;
  if (autoMode.timer) { clearTimeout(autoMode.timer); autoMode.timer = null; }
  if (autoMode.uiTimer) { clearInterval(autoMode.uiTimer); autoMode.uiTimer = null; }
  updateAutoModeUI();
  if (reason) showToast(reason, 'err', 7000);
}

function toggleAutoMode() {
  if (autoMode.active) stopAutoMode();
  else startAutoMode();
}

/* ------------------------------- ledger tab ------------------------------- */
function renderLedgerTab() {
  const el = $('#tab-ledger');
  const t = state.tally;
  const groups = {};
  for (const x of state.ledger) (groups[x.act] ||= []).push(x);
  const order = [['gate', '一 · 鲁城门'], ['wilds', '二 · 宋郑之野'], ['archive', '三 · 周守藏室'], ['go', '四 · 庭院弈棋'], ['river', '五 · 洛邑河边']];
  let list = '';
  for (const [aid, title] of order) {
    const arr = groups[aid];
    if (!arr || !arr.length) continue;
    list += `<div class="ledger-act-title">${title}（${arr.length}）</div>`;
    list += arr.map((x) => `<div class="ledger-item" data-ledger-id="${esc(x.id)}">
        ${badge(x.tier)}<div class="li-main"><div class="li-label">${esc(x.label)}</div><div class="li-src">${esc(x.source || '')}</div></div>
      </div>`).join('');
  }
  if (!list) list = '<div class="ledger-empty">账本尚空。每幕的“据/推/设”会随你的操作自动入账。</div>';
  el.innerHTML = `
    <div class="ledger-tally">
      <div class="tally-box ev"><div class="tb-n">${t.evidenced}</div><div class="tb-l">据 evidenced</div></div>
      <div class="tally-box in"><div class="tb-n">${t.inferred}</div><div class="tb-l">推 inferred</div></div>
      <div class="tally-box iv"><div class="tb-n">${t.invented}</div><div class="tb-l">设 invented</div></div>
      <div class="tally-box all"><div class="tb-n">${t.total}</div><div class="tb-l">合计</div></div>
    </div>
    ${list}
    <div class="ledger-foot">最少完成度 15 条（据 5 · 推 6 · 设 4＝三件有据之物、三处观风、守藏室、问一则礼案、第四幕对弈、赠言）；四则礼案全问则据 +3，共 18 条。点击任一条目回看证据卡。</div>`;
}

/* ------------------------------- modal utils ------------------------------- */
function openModal(html) {
  $('#modal-body').innerHTML = html;
  $('#modal').classList.remove('hidden');
}
function closeModal() { $('#modal').classList.add('hidden'); }

function showSourcesModal() {
  if (!evidence) return;
  const meta = evidence.meta || {};
  const sources = evidence.sources || [];
  const passages = evidence.passages || [];
  const srcRows = sources.map((s) => `<tr><td class="src-id">${esc(s.source_id)}</td><td>${esc(s.title)}<br><span class="muted">${esc(s.author_or_credit)} · ${esc(s.period_or_licence)}</span></td><td class="src-id">${esc(s.local_path)}</td></tr>`).join('');
  const pasRows = passages.map((p) => `<tr class="${p.era_accessible_to_agents ? '' : 'passage-blocked'}"><td class="src-id">${esc(p.passage_id)}</td><td>${esc(p.work)}<br><span class="muted">${esc(p.topic)}</span></td><td>${p.era_accessible_to_agents ? '前518年可检索' : '后世回响 · 屏蔽'}</td></tr>`).join('');
  openModal(`
    <h2>史料库与证据边界</h2>
    <p>数据库共 <b>${esc(meta.source_count || sources.length)}</b> 条来源、<b>${esc(meta.passage_count || passages.length)}</b> 段史料、<b>${esc(meta.element_count || '')}</b> 项要素（据 ${esc(meta.evidenced_count || '')} · 推 ${esc(meta.inferred_count || '')} · 设 ${esc(meta.invented_count || '')}）。其中前518年可检索史料 ${passages.filter((p) => p.era_accessible_to_agents).length} 段；标“后世回响·屏蔽”的文本（如《庄子·天运》《汉书·艺文志》《论语·子罕》川上章）不进入任何角色或 Agent 的记忆。</p>
    <p class="muted">“据 evidenced”只表示有传世文本出处，不等于同时代实录或考古实证；“推 inferred”为合理推论；“设 invented”为可玩性设计。低模像素视觉不是考古复原。</p>
    <h3>来源（${sources.length}）</h3>
    <table class="src-table"><tbody>${srcRows}</tbody></table>
    <h3>史料（${passages.length}）</h3>
    <table class="src-table"><thead><tr><th>ID</th><th>出处 / 主题</th><th>Agent 可及性</th></tr></thead><tbody>${pasRows}</tbody></table>`);
}

function showEnding(summary) {
  const t = summary.tally || {};
  const s = summary.saying || {};
  const groups = {};
  for (const x of summary.ledger || []) (groups[x.act] ||= []).push(x);
  const order = [['gate', '一 · 鲁城门'], ['wilds', '二 · 宋郑之野'], ['archive', '三 · 周守藏室'], ['go', '四 · 庭院弈棋'], ['river', '五 · 洛邑河边']];
  let list = '';
  for (const [aid, title] of order) {
    const arr = groups[aid] || [];
    list += `<div class="ledger-act-title">${title}（${arr.length}）</div>` + arr.map((x) => `<div class="ledger-item">${badge(x.tier)}<div class="li-main"><div class="li-label">${esc(x.label)}</div><div class="li-src">${esc(x.source || '')}</div></div></div>`).join('');
  }
  openModal(`
    <h2>五幕行旅终 · 行旅账本</h2>
    <div class="ending-grid">
      <div class="tally-box ev"><div class="tb-n">${t.evidenced || 0}</div><div class="tb-l">据 evidenced</div></div>
      <div class="tally-box in"><div class="tb-n">${t.inferred || 0}</div><div class="tb-l">推 inferred</div></div>
      <div class="tally-box iv"><div class="tb-n">${t.invented || 0}</div><div class="tb-l">设 invented</div></div>
    </div>
    <p>你只带走了一句：<b>「${esc(s.short || '')}」</b>「${esc(s.q || '')}」<span class="muted">—— ${esc(s.src || '')}</span></p>
    <p class="muted">${esc((summary.you_long || {}).quote || '')} —— ${esc((summary.you_long || {}).source || '')}</p>
    <p>账本合计 <b>${t.total || 0}</b> 条；第 4 幕对弈 <b>${summary.go_moves || 0} / ${summary.go_total || 43}</b> 手（黑 ${(summary.go_summary || {}).black || 0} 子、白 ${(summary.go_summary || {}).white || 0} 子；黑提白 ${(summary.go_captures || {}).black || 0}、白提黑 ${(summary.go_captures || {}).white || 0}）；问礼 ${((summary.archive_asked || []).length)} 则。</p>
    ${list}
    <p class="muted">最少完成度 15 条（据 5 · 推 6 · 设 4）；四则礼案全问则据 +3，共 18 条。每一幕的证据等级都随操作写入账本——情感体验与证据边界并置，这是本模拟的收束。</p>
    <div class="btn-row"><button class="primary" data-modal-action="reset">重新启程</button><button data-modal-action="close">继续看看场景</button></div>`);
}

/* --------------------------------- actions -------------------------------- */
async function runAction(payload) {
  try {
    const p = await apiPost('/api/journey/action', payload);
    applyPayload(p);
    return p;
  } catch (err) {
    showToast(err.message || '操作失败', 'err');
    return null;
  }
}

function handleSceneClick(node) {
  if (!state) return;
  const key = ACT_KEYS[state.act - 1];
  runAction({ type: 'click', act: ACT_CONFIGS[key].nodeAct, node });
}

/* ------------------------- character rigs & stage --------------------------- */
function setupCharacterRigs() {
  charRigs.clear();
  if (!root) return;
  for (const id of ['confucius', 'laozi', 'servant']) {
    const base = `char_${id}`;
    const rootNode = root.getObjectByName(base);
    if (!rootNode) continue;
    const rig = {
      id, root: rootNode, baseY: rootNode.position.y,
      phase: Math.random() * Math.PI * 2,
      legs: null, torso: null, head: null, arm_L: null, arm_R: null,
      torsoBaseY: 0, queue: [], walking: null, turn: null,
      sitBlend: 0, sitTarget: 0, gesture: null, persistentPose: 'idle',
    };
    for (const key of RIG_LIMBS) rig[key] = root.getObjectByName(`${base}_${key}`) || null;
    rig.forearm_L = root.getObjectByName(`${base}_forearm_L`) || null;
    rig.forearm_R = root.getObjectByName(`${base}_forearm_R`) || null;
    if (rig.torso) rig.torsoBaseY = rig.torso.position.y;
    rig.root.scale.setScalar(currentActKey === 'go' ? GO_RIG_SCALE : 1);
    charRigs.set(id, rig);
  }
}

function applySitTransform(rig, key = currentActKey) {
  const f = rig.sitBlend;
  rig.root.position.y = rig.baseY - sitDropFor(key) * f;
  if (rig.legs) rig.legs.scale.y = 1 - 0.58 * f;
}

function applyStageSnapshot(key) {
  if (!state) return;
  const stageAct = state.stage && state.stage[key];
  if (!stageAct) return;
  for (const [actor, st] of Object.entries(stageAct)) {
    const rig = charRigs.get(actor);
    if (!rig || !st) continue;
    rig.queue = []; rig.walking = null; rig.turn = null; rig.gesture = null; rig.persistentPose = 'idle';
    rig.baseY = st.pos[1];
    rig.root.position.set(st.pos[0], st.pos[1], st.pos[2]);
    rig.root.rotation.set(0, st.yaw, 0);
    rig.root.scale.setScalar(key === 'go' ? GO_RIG_SCALE : 1);
    if (rig.forearm_L) rig.forearm_L.rotation.set(REST_SIT.foreLX, REST_SIT.foreLY, REST_SIT.foreLZ);
    if (rig.forearm_R) rig.forearm_R.rotation.set(REST_SIT.foreRX, REST_SIT.foreRY, REST_SIT.foreRZ);
    if (rig.arm_L) rig.arm_L.rotation.set(REST_SIT.armLX, REST_SIT.armLY, REST_SIT.armLZ);
    if (rig.arm_R) rig.arm_R.rotation.set(REST_SIT.armRX, REST_SIT.armRY, REST_SIT.armRZ);
    rig.sitTarget = st.pose === 'sitting' ? 1 : 0;
    rig.sitBlend = rig.sitTarget;
    applySitTransform(rig, key);
  }
}

function applyStage(commands) {
  if (!Array.isArray(commands) || !commands.length) return;
  for (const cmd of commands) {
    const rig = charRigs.get(cmd.actor);
    if (!rig) continue;
    rig.queue.push(cmd);
  }
}

function startRigWalk(rig, cmd) {
  const path = (cmd.path || []).map((p) => new THREE.Vector3(p[0], p[1], p[2]));
  if (path.length < 2) {
    if (path.length === 1) { rig.root.position.copy(path[0]); rig.baseY = path[0].y; }
    rig.root.rotation.y = cmd.yaw ?? rig.root.rotation.y;
    if (cmd.pose_after === 'sitting') rig.sitTarget = 1;
    else if (cmd.pose_after && cmd.pose_after !== 'idle') rig.persistentPose = cmd.pose_after;
    return;
  }
  rig.persistentPose = 'idle';
  rig.walking = { path, seg: 0, speed: cmd.speed || 1.7, yaw: cmd.yaw ?? rig.root.rotation.y, poseAfter: cmd.pose_after || 'idle' };
}

function startRigTurn(rig, yaw) {
  const from = rig.root.rotation.y;
  let diff = ((yaw - from + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
  rig.turn = { from, to: from + diff, t: 0, dur: 0.48 };
}

function updateRigs(dt, time) {
  if (!charRigs.size) return;
  for (const rig of charRigs.values()) {
    // ---- start the next queued command when free ----
    if (!rig.walking && !rig.turn && !rig.gesture && rig.queue.length) {
      const next = rig.queue[0];
      if (next.op === 'walk') {
        if (rig.sitBlend > 0.12) { rig.sitTarget = 0; } // stand up first, then walk
        else { rig.queue.shift(); startRigWalk(rig, next); }
      } else if (next.op === 'sit') {
        rig.queue.shift(); rig.sitTarget = 1;
      } else if (next.op === 'stand') {
        rig.sitTarget = 0;
        if (rig.sitBlend < 0.03) { rig.queue.shift(); rig.persistentPose = 'idle'; }
      } else if (next.op === 'face') {
        rig.queue.shift(); startRigTurn(rig, next.yaw);
      } else if (next.op === 'gesture') {
        rig.queue.shift();
        rig.gesture = {
          type: next.gesture, t: 0, dur: next.dur || GESTURE_DUR[next.gesture] || 1.0,
          idx: next.idx, color: next.color || null, captured: Array.isArray(next.captured) ? next.captured.slice() : [], delay: next.delay || 0,
        };
        if (next.gesture === 'place') beginPlace(rig, rig.gesture);
      } else {
        rig.queue.shift();
      }
    }
    // ---- sit blend ----
    if (rig.sitBlend !== rig.sitTarget) {
      const step = dt * 4.2;
      rig.sitBlend += Math.sign(rig.sitTarget - rig.sitBlend) * Math.min(Math.abs(rig.sitTarget - rig.sitBlend), step);
    }
    // ---- turn in place ----
    if (rig.turn) {
      rig.turn.t += dt;
      const u = Math.min(1, rig.turn.t / rig.turn.dur);
      const e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
      rig.root.rotation.y = rig.turn.from + (rig.turn.to - rig.turn.from) * e;
      if (u >= 1) { rig.root.rotation.y = rig.turn.to; rig.turn = null; }
    }
    // ---- walking along grounded path ----
    if (rig.walking) {
      const w = rig.walking;
      let remaining = w.speed * dt;
      while (remaining > 0 && w.seg < w.path.length - 1) {
        const wp = w.path[w.seg + 1];
        const dx = wp.x - rig.root.position.x, dy = wp.y - rig.root.position.y, dz = wp.z - rig.root.position.z;
        const segLen = Math.hypot(dx, dy, dz);
        if (segLen <= 0.0001) { w.seg++; continue; }
        if (Math.hypot(dx, dz) > 0.02) {
          const moveYaw = Math.atan2(dx, dz);
          let diff = ((moveYaw - rig.root.rotation.y + Math.PI) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2) - Math.PI;
          rig.root.rotation.y += diff * Math.min(1, dt * 9);
        }
        if (remaining >= segLen) {
          rig.root.position.copy(wp); remaining -= segLen; w.seg++;
        } else {
          const k = remaining / segLen;
          rig.root.position.x += dx * k; rig.root.position.y += dy * k; rig.root.position.z += dz * k;
          remaining = 0;
        }
      }
      if (w.seg >= w.path.length - 1) {
        const end = w.path[w.path.length - 1];
        rig.root.position.copy(end);
        rig.baseY = end.y;
        rig.walking = null;
        startRigTurn(rig, w.yaw); // turn to the final facing smoothly
        if (w.poseAfter === 'sitting') rig.sitTarget = 1;
        else if (w.poseAfter && w.poseAfter !== 'idle') rig.persistentPose = w.poseAfter;
      }
    }
    // ---- gestures (optional start delay; the stone-placement gesture drives torso IK + arm IK + held stones) ----
    if (rig.gesture) {
      rig.gesture.t += dt;
      const gDelay = rig.gesture.delay || 0;
      const gDur = rig.gesture.dur || 1.0;
      if (rig.gesture.type === 'place') updatePlaceGesture(rig, Math.max(0, rig.gesture.t - gDelay));
      if (rig.gesture.t >= gDur + gDelay) {
        if (rig.gesture.type === 'place' && rig.gesture.plan) {
          // safety: make sure the placed stone (and any picked-up stone) finished, then settle exactly into the
          // seated rest pose (both arms folded onto the lap)
          updatePlaceGesture(rig, rig.gesture.dur + 1);
          if (rig.arm_R) rig.arm_R.quaternion.copy(REST_ARM_Q);
          if (rig.forearm_R) rig.forearm_R.quaternion.copy(REST_FORE_R_Q);
          if (rig.arm_L) rig.arm_L.quaternion.copy(REST_ARM_L_Q);
          if (rig.forearm_L) rig.forearm_L.quaternion.copy(REST_FORE_L_Q);
        }
        rig.gesture = null;
      }
    }
    // ---- compute target limb rotations ----
    const f = rig.sitBlend;
    const idleSway = Math.sin(time * 1.15 + (rig.id === 'laozi' ? 1.7 : 0.4)) * 0.014;
    let torsoX = idleSway, torsoY = 0, torsoZ = 0, headX = 0, armLX = 0, armRX = 0, armLZ = 0, armRZ = 0, armLY = 0, armRY = 0, legsX = 0, legsZ = 0;
    let headY = 0;
    const gDelay = rig.gesture ? (rig.gesture.delay || 0) : 0;
    const gActive = !!(rig.gesture && rig.gesture.t >= gDelay);
    let gestureType = gActive ? rig.gesture.type : null;
    let gT = 0, gEnv = 0;
    if (gActive) { gT = rig.gesture.t - gDelay; gEnv = Math.sin(Math.PI * Math.min(1, gT / (rig.gesture.dur || 1.0))); }
    // active hand-placement: sample the plan (torso pose + hand target), IK is applied after the torso is set
    let placeNow = null;
    if (gActive && gestureType === 'place' && rig.gesture.plan) placeNow = samplePlace(rig.gesture, gT);
    if (rig.walking) {
      rig.phase += dt * 8.4;
      torsoX = 0.07; torsoY = Math.sin(rig.phase) * 0.06; torsoZ = Math.sin(rig.phase * 2) * 0.015;
      armLX = Math.sin(rig.phase) * 0.55; armRX = -Math.sin(rig.phase) * 0.55;
      legsX = Math.sin(rig.phase) * 0.045; legsZ = Math.sin(rig.phase * 2) * 0.015;
    } else if (gestureType === 'bow') {
      const b = Math.sin(Math.PI * Math.min(1, (gT / rig.gesture.dur) / 0.86));
      torsoX = 0.62 * b; headX = 0.24 * b; armLX = armRX = -0.95 * b; armLZ = -0.32 * b; armRZ = 0.32 * b;
    } else if (gestureType === 'place') {
      // standing fallback (the courtyard act is always seated and uses the IK plan below)
      torsoX = 0.10 + 0.26 * gEnv; headX = 0.16 * gEnv; headY = Math.sin(gT * 2.2) * 0.05;
      armLX = -0.36; armRX = -0.40 - 0.85 * gEnv; armLZ = -0.10; armRZ = 0.10 + 0.14 * gEnv;
    } else if (gestureType === 'speak') {
      torsoX = 0.06 + 0.06 * gEnv + Math.sin(gT * 4.6) * 0.018;
      headX = 0.05 + 0.05 * gEnv + Math.sin(gT * 5.6) * 0.035; headY = Math.sin(gT * 2.0) * 0.06;
      armRX = -0.30 - 0.22 * gEnv + Math.sin(gT * 5.2) * 0.07; armLX = -0.22 - 0.08 * gEnv;
      armLZ = -0.08; armRZ = 0.08;
    } else if (gestureType === 'nod') {
      const b = Math.sin(Math.PI * Math.min(1, gT / rig.gesture.dur));
      headX = 0.22 * b; torsoX = 0.05 * b;
    } else if (gestureType === 'inspect' || (!rig.gesture && rig.persistentPose === 'inspecting')) {
      torsoX = 0.22; headX = 0.16; armLX = -0.28; armRX = -0.28; armLZ = -0.18; armRZ = 0.18;
    } else if (gestureType === 'still') {
      torsoX = 0.04; headX = 0.14; armLX = -0.25; armRX = -0.25; armLZ = -0.18; armRZ = 0.18;
    }
    if (!rig.walking && !rig.gesture && rig.persistentPose === 'inspecting') {
      torsoX = 0.22; headX = 0.16; armLX = -0.28; armRX = -0.28; armLZ = -0.18; armRZ = 0.18;
    }
    // ---- blend into the seated (跽坐) rest pose ----
    let sTorsoX = REST_SIT.torsoX + idleSway, sTorsoY = 0, sTorsoZ = 0;
    let sHeadX = 0.04, sHeadY = 0;
    let sArmLX = REST_SIT.armLX, sArmRX = REST_SIT.armRX, sArmLZ = REST_SIT.armLZ, sArmRZ = REST_SIT.armRZ;
    let sArmLY = REST_SIT.armLY, sArmRY = REST_SIT.armRY;
    let sForeRX = REST_SIT.foreRX, sForeRY = REST_SIT.foreRY, sForeRZ = REST_SIT.foreRZ;
    let sForeLX = REST_SIT.foreLX, sForeLY = REST_SIT.foreLY, sForeLZ = REST_SIT.foreLZ;
    if (f > 0.001) {
      // seated in the courtyard: heads follow the latest stone on the board (or the one about to be placed)
      if (currentActKey === 'go' && state && state.go) {
        let watchIdx = null;
        if (rig.gesture && rig.gesture.plan) watchIdx = rig.gesture.plan.idx;
        else if (state.go.last_move && typeof state.go.last_move.idx === 'number') watchIdx = state.go.last_move.idx;
        if (typeof watchIdx === 'number') {
          const p = goPoint(watchIdx);
          const yaw = rig.root.rotation.y;
          const dx = p.x - rig.root.position.x, dz = p.z - rig.root.position.z;
          const side = dx * Math.cos(yaw) - dz * Math.sin(yaw);
          const forward = dx * Math.sin(yaw) + dz * Math.cos(yaw);
          const look = Math.atan2(side, Math.max(0.3, forward));
          const queued = rig.queue.some((c) => c && c.op === 'gesture' && c.gesture === 'place');
          const amt = rig.gesture ? (gActive ? 1 : 0.55) : (queued ? 0.85 : 1);
          sHeadY = clamp(look * 0.55 * amt, -0.34, 0.34);
          sHeadX = 0.04 + 0.09 * amt;
        }
      }
      if (!rig.walking && gestureType === 'speak') {
        sTorsoX = REST_SIT.torsoX + 0.06 * gEnv + Math.sin(gT * 4.6) * 0.016;
        sHeadX = 0.06 + 0.05 * gEnv + Math.sin(gT * 5.4) * 0.035;
        sArmRX = REST_SIT.armRX - 0.16 * gEnv + Math.sin(gT * 5.0) * 0.05;
        sArmLX = REST_SIT.armLX - 0.05 * gEnv;
      } else if (!rig.walking && gestureType === 'nod') {
        const b = Math.sin(Math.PI * Math.min(1, gT / rig.gesture.dur));
        sHeadX = 0.04 + 0.20 * b; sTorsoX = REST_SIT.torsoX + 0.05 * b;
      } else if (!rig.walking && gestureType === 'bow') {
        // seated bow (courtyard): the torso bows, the folded arms only tuck a little so the hands stay on the lap
        const b = Math.sin(Math.PI * Math.min(1, (gT / rig.gesture.dur) / 0.86));
        sTorsoX = REST_SIT.torsoX + 0.34 * b; sHeadX = 0.04 + 0.20 * b;
        sArmLX = REST_SIT.armLX + 0.16 * b; sArmRX = REST_SIT.armRX + 0.16 * b;
        sForeLX = REST_SIT.foreLX + 0.10 * b; sForeRX = REST_SIT.foreRX + 0.10 * b;
      } else if (!rig.walking && gestureType === 'place' && placeNow) {
        // hand placement: torso pose from the IK plan; both arms are driven by IK after the torso is set
        sTorsoX = placeNow.pose.theta; sTorsoY = placeNow.pose.psi; sTorsoZ = placeNow.pose.rho;
        sHeadX = 0.04 - 0.30 * clamp((placeNow.pose.theta - REST_SIT.torsoX) / 0.5, 0, 1);
        sHeadY = rig.gesture.plan.headY * 0.8;
      } else if (!rig.walking && gestureType === 'still') {
        sTorsoX = REST_SIT.torsoX + 0.03; sHeadX = 0.16;
      }
      torsoX = torsoX * (1 - f) + sTorsoX * f; torsoY = torsoY * (1 - f) + sTorsoY * f; torsoZ = torsoZ * (1 - f) + sTorsoZ * f;
      headX = headX * (1 - f) + sHeadX * f; headY = headY * (1 - f) + sHeadY * f;
      armLX = armLX * (1 - f) + sArmLX * f; armRX = armRX * (1 - f) + sArmRX * f;
      armLY = armLY * (1 - f) + sArmLY * f; armRY = armRY * (1 - f) + sArmRY * f;
      armLZ = armLZ * (1 - f) + sArmLZ * f; armRZ = armRZ * (1 - f) + sArmRZ * f;
      legsX *= (1 - f); legsZ *= (1 - f);
    }
    // ---- apply with smoothing ----
    const k = Math.min(1, dt * (placeNow ? 14 : 9));
    const smoothRot = (obj, axis, target) => { if (obj) obj.rotation[axis] += (target - obj.rotation[axis]) * k; };
    if (placeNow) {
      // torso follows the IK pose exactly (no smoothing lag) so the shoulder/elbow solve stays consistent
      rig.torso.rotation.set(placeNow.pose.theta, placeNow.pose.psi, placeNow.pose.rho, 'XYZ');
    } else {
      smoothRot(rig.torso, 'x', torsoX); smoothRot(rig.torso, 'y', torsoY); smoothRot(rig.torso, 'z', torsoZ);
    }
    smoothRot(rig.head, 'x', headX); smoothRot(rig.head, 'y', headY);
    if (!placeNow) {
      smoothRot(rig.arm_L, 'x', armLX); smoothRot(rig.arm_L, 'y', armLY); smoothRot(rig.arm_L, 'z', armLZ);
      smoothRot(rig.arm_R, 'x', armRX); smoothRot(rig.arm_R, 'y', armRY); smoothRot(rig.arm_R, 'z', armRZ);
      if (rig.forearm_R) {
        smoothRot(rig.forearm_R, 'x', f * sForeRX);
        smoothRot(rig.forearm_R, 'y', lerp(0, REST_SIT.foreRY, f));
        smoothRot(rig.forearm_R, 'z', lerp(0, REST_SIT.foreRZ, f));
      }
      if (rig.forearm_L) {
        smoothRot(rig.forearm_L, 'x', f * sForeLX);
        smoothRot(rig.forearm_L, 'y', lerp(0, REST_SIT.foreLY, f));
        smoothRot(rig.forearm_L, 'z', lerp(0, REST_SIT.foreLZ, f));
      }
    }
    smoothRot(rig.legs, 'x', legsX); smoothRot(rig.legs, 'z', legsZ);
    if (rig.torso) rig.torso.position.y += (rig.torsoBaseY - rig.torso.position.y) * k;
    if (!rig.walking) rig.root.position.y = rig.baseY - sitDropFor() * rig.sitBlend;
    if (rig.legs) rig.legs.scale.y = 1 - 0.58 * rig.sitBlend;
    // ---- hand-placement IK (right arm) + held stone ----
    if (placeNow && rig.arm_R && rig.forearm_R) {
      const g = rig.gesture;
      solveArmIKLocal(placeNow.pose, placeNow.target, _ikOut);
      const q1 = _q1b.copy(_ikOut.q1), q2 = _q2b.copy(_ikOut.q2);
      // blend out of the previous arm pose at the start, and settle into the rest pose at the very end
      const startBlend = 0.16, endBlend = 0.22;
      let wBlend = 0, sArm = REST_ARM_Q, sFore = REST_FORE_R_Q;
      if (gT < startBlend && g.startArmQ) { wBlend = 1 - smooth01(gT / startBlend); sArm = g.startArmQ; sFore = g.startForeQ || REST_FORE_R_Q; }
      else if (gT > g.dur - endBlend) { wBlend = smooth01((gT - (g.dur - endBlend)) / endBlend); }
      if (wBlend > 0) { q1.slerp(sArm, wBlend); q2.slerp(sFore, wBlend); }
      rig.arm_R.quaternion.copy(q1);
      rig.forearm_R.quaternion.copy(q2);
      if (rig.arm_L && rig.forearm_L) {
        // free (left) hand: IK keeps it resting on the lap while the torso leans and rolls over the board
        _leftPose.theta = placeNow.pose.theta; _leftPose.rho = placeNow.pose.rho; _leftPose.psi = placeNow.pose.psi; _leftPose.pole = POLE_L;
        solveArmIKLocal(_leftPose, LAP_LEFT_PLACE, _ikOutL, ARM_L_CFG);
        const ql1 = _q1c.copy(_ikOutL.q1), ql2 = _q2c.copy(_ikOutL.q2);
        if (wBlend > 0) {
          const sAl = (gT < startBlend && g.startArmLQ) ? g.startArmLQ : REST_ARM_L_Q;
          const sFl = (gT < startBlend && g.startForeLQ) ? g.startForeLQ : REST_FORE_L_Q;
          ql1.slerp(sAl, wBlend); ql2.slerp(sFl, wBlend);
        }
        rig.arm_L.quaternion.copy(ql1);
        rig.forearm_L.quaternion.copy(ql2);
      }
      // where is the hand now? (root-local → world) the carried stone hangs just under the hand centre
      _qT.setFromEuler(_eTmp.set(placeNow.pose.theta, placeNow.pose.psi, placeNow.pose.rho, 'XYZ'));
      const S = _S.set(ARM.sx, ARM.sy, 0);
      _E.set(0, -ARM.L1, 0).applyQuaternion(q1).add(S);
      _H.set(ARM.hx, ARM.hy, 0).applyQuaternion(q2).applyQuaternion(q1).add(_E).applyQuaternion(_qT).add(WAIST_LOCAL);
      const c = Math.cos(rig.root.rotation.y), s = Math.sin(rig.root.rotation.y);
      const rsc = rig.root.scale.x || 1;
      const hxw = rig.root.position.x + (_H.x * c + _H.z * s) * rsc;
      const hzw = rig.root.position.z + (-_H.x * s + _H.z * c) * rsc;
      const hyw = rig.root.position.y + _H.y * rsc;
      g.lastHand = [hxw, hyw, hzw];
      g.lastIkGap = _ikOut.gap; g.lastIkErr = _ikOut.err;
      if (g.held) g.held.mesh.position.set(hxw, hyw - HAND_UNDER, hzw);
    }
  }
}


/* ------------------------------- scene loading ----------------------------- */
function disposeCurrent() {
  if (root) {
    scene.remove(root);
    root.traverse((o) => {
      if (o.isMesh) {
        if (o.geometry) o.geometry.dispose();
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (!m) continue;
          if (m.map) m.map.dispose();
          m.dispose();
        }
      }
    });
    root = null;
  }
  for (const r of ripples) { scene.remove(r.mesh); r.mesh.geometry.dispose(); r.mesh.material.dispose(); }
  ripples = [];
  goFxReset();
  charRigs.clear();
  labelItems = [];
  labelsEl.innerHTML = '';
  tween = null;
}

function applyLighting(cfg) {
  scene.background = new THREE.Color(cfg.sky);
  scene.fog = new THREE.Fog(cfg.fogColor, cfg.fogNear, cfg.fogFar);
  hemi.color.set(cfg.hemiSky); hemi.groundColor.set(cfg.hemiGround); hemi.intensity = cfg.hemiIntensity;
  sun.color.set(cfg.sunColor); sun.intensity = cfg.sunIntensity; sun.position.set(...cfg.sunPos); sun.target.position.set(0, 0, 0); sun.target.updateMatrixWorld();
  for (const l of pointLights) scene.remove(l);
  pointLights = (cfg.points || []).map((p) => {
    const pl = new THREE.PointLight(p.color, p.intensity, p.distance, p.decay);
    pl.position.set(...p.pos); scene.add(pl); return pl;
  });
}

function groundYFor(key, x, z) {
  const cfg = ACT_CONFIGS[key];
  return typeof cfg.groundY === 'function' ? cfg.groundY(x, z) : 0;
}

let debugCam = null;
function setCameraFromPlayer() {
  if (debugCam) {
    camera.position.set(debugCam.x, debugCam.y, debugCam.z);
    camera.rotation.set(debugCam.pitch, debugCam.yaw, 0, 'YXZ');
    return;
  }
  const key = currentActKey;
  camera.position.set(player.x, groundYFor(key, player.x, player.z) + 1.62, player.z);
  camera.rotation.set(player.pitch, player.yaw, 0, 'YXZ');
}

function buildLabels(key, cfg) {
  const maps = (state && state.node_maps && state.node_maps[cfg.nodeAct]) || {};
  const anchors = cfg.anchors || {};
  labelItems = [];
  labelsEl.innerHTML = '';
  for (const [node, info] of Object.entries(maps)) {
    const a = anchors[node];
    if (!a) continue;
    if (!root.getObjectByName(node)) continue;
    const tier = tierFor(info.element);
    const el = document.createElement('button');
    el.type = 'button';
    el.className = `float-label ${tier} ${info.element.startsWith('person:') ? 'character' : ''}`;
    el.dataset.node = node;
    el.innerHTML = `<span class="lab-name">${esc(info.label)}</span><span class="lab-hint">${esc(info.hint)}</span>`;
    el.addEventListener('click', (ev) => { ev.stopPropagation(); handleSceneClick(node); });
    labelsEl.appendChild(el);
    labelItems.push({ el, node, pos: new THREE.Vector3(a[0], a[1], a[2]), tier });
  }
}

async function loadScene(key) {
  const token = ++loadToken;
  const cfg = ACT_CONFIGS[key];
  setLoading(true);
  disposeCurrent();
  applyLighting(cfg);
  sceneReady = false;
  try {
    const gltf = await gltfLoader.loadAsync(cfg.glb);
    if (token !== loadToken) return;
    root = gltf.scene;
    scene.add(root);
    root.traverse((o) => {
      if (o.isMesh) {
        o.frustumCulled = true;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (!m) continue;
          if (m.map) {
            m.map.magFilter = THREE.NearestFilter; m.map.minFilter = THREE.NearestFilter;
            m.map.generateMipmaps = false; m.map.colorSpace = THREE.SRGBColorSpace; m.map.needsUpdate = true;
          }
          m.metalness = 0.04; m.roughness = 0.9;
        }
      }
    });
    const nangong = root.getObjectByName('char_nangong');
    if (nangong) nangong.visible = false;
    for (const [nm, ov] of Object.entries(cfg.overrides || {})) {
      const n = root.getObjectByName(nm);
      if (!n) continue;
      if (ov.pos) n.position.set(ov.pos[0], ov.pos[1], ov.pos[2]);
      if (ov.rotY !== undefined) n.rotation.set(0, ov.rotY, 0);
    }
    if (key === 'go') {
      const scroll = root.getObjectByName('char_laozi_scroll');
      if (scroll) scroll.visible = false;  // the hand is free for the Go stones in this act
    }
    setupCharacterRigs();
    applyStageSnapshot(key);
    if (key === 'go') {
      goFxInit();
      syncGoBoard(null);
    }
    buildLabels(key, cfg);
    player = { x: cfg.start.x, z: cfg.start.z, yaw: cfg.start.yaw, pitch: cfg.start.pitch };
    tween = null;
    setCameraFromPlayer();
    sceneReady = true;
    setLoading(false);
    // Notify the rules layer that this act's 3D scene is now on screen (idempotent; may add entry ledger lines)
    try {
      if (state && ACT_NUM[key] === state.act) {
        const p = await apiPost('/api/journey/action', { type: 'scene_shown', act: ACT_NUM[key] });
        applyMeta(p);
        state = p.state;
        if (p.result && p.result.stage && p.result.stage.length) applyStage(p.result.stage);
        renderHeader();
        if (currentTab === 'act') renderActTab();
        if (currentTab === 'ledger') renderLedgerTab();
      }
    } catch (e) { /* non-fatal */ }
  } catch (err) {
    if (token !== loadToken) return;
    console.error('GLB load failed', err);
    setLoading(false);
    showToast(`3D 场景加载失败：${err.message}`, 'err');
  }
}

async function switchActByNum(n) {
  if (!state) return;
  const key = ACT_KEYS[n - 1];
  if (!key) return;
  if (key !== 'go') stopReplayAuto();
  const changed = currentActKey !== key;
  currentActKey = key;
  hideCard();
  try { history.replaceState(null, '', `#${key}`); } catch (e) { /* file:// or sandbox */ }
  renderUI();
  if (changed || !root) await loadScene(key);
}

/* --------------------------------- render loop ----------------------------- */
function resizeRenderer() {
  const wrap = $('#viewport-wrap');
  const w = Math.max(1, wrap.clientWidth), h = Math.max(1, wrap.clientHeight);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resizeRenderer);

function isTypingTarget(el) {
  if (!el) return false;
  const tag = el.tagName;
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.isContentEditable;
}

function updateLabels() {
  if (!root) return;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  const v = new THREE.Vector3();
  for (const it of labelItems) {
    if (it.node.startsWith('char_')) {
      const rig = charRigs.get(it.node.slice(5));
      if (rig) {
        const baseLift = rig.id === 'servant' ? 2.05 : (rig.id === 'laozi' ? 2.5 : 2.55);
        const lift = currentActKey === 'go'
          ? baseLift * GO_RIG_SCALE - GO_SIT_DROP * rig.sitBlend
          : baseLift - 0.38 * rig.sitBlend;
        it.pos.set(rig.root.position.x, rig.baseY + lift, rig.root.position.z);
      }
    }
    if (it.node === 'obj_go_board') {
      // keep the floating “十九道棋枰” tag out of the way while a hand is placing / taking a stone
      let placing = false;
      for (const r of charRigs.values()) if (r.gesture && r.gesture.type === 'place') { placing = true; break; }
      if (placing) { it.el.style.display = 'none'; continue; }
    }
    v.copy(it.pos).project(camera);
    const vis = v.z > -1 && v.z < 1 && Math.abs(v.x) < 0.985 && Math.abs(v.y) < 0.94;
    if (!vis) { it.el.style.display = 'none'; continue; }
    it.el.style.display = 'flex';
    it.el.style.left = `${(v.x * 0.5 + 0.5) * w}px`;
    it.el.style.top = `${(-v.y * 0.5 + 0.5) * h}px`;
  }
}

function triggerRipple() {
  if (!root || currentActKey !== 'river') return;
  for (let i = 0; i < 4; i++) {
    const geo = new THREE.RingGeometry(0.55, 0.67, 48);
    const mat = new THREE.MeshBasicMaterial({ color: 0xd6efff, transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false });
    const m = new THREE.Mesh(geo, mat);
    m.rotation.x = -Math.PI / 2;
    m.position.set(0.2 + i * 0.55, 0.02 - i * 0.012, -7.3 - (i % 2) * 0.55);
    scene.add(m);
    ripples.push({ mesh: m, t: -i * 0.42, life: 3.4 });
  }
}

function rootChildOf(obj) {
  let c = obj;
  while (c && c.parent !== root) c = c.parent;
  return c && c.parent === root ? c : null;
}

function pickNodeAt(clientX, clientY) {
  if (!root || !state) return null;
  const rect = canvas.getBoundingClientRect();
  const nx = ((clientX - rect.left) / rect.width) * 2 - 1;
  const ny = -((clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera({ x: nx, y: ny }, camera);
  const maps = state.node_maps[ACT_CONFIGS[currentActKey].nodeAct] || {};
  const hits = raycaster.intersectObjects(root.children, true);
  for (const hit of hits) {
    let o = hit.object, visible = true;
    while (o) { if (o.visible === false) { visible = false; break; } o = o.parent; }
    if (!visible) continue;
    const node = rootChildOf(hit.object);
    if (node && maps[node.name]) return node.name;
  }
  return null;
}

function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  const t = clock.elapsedTime;

  // camera view-preset tween
  if (tween) {
    tween.t += dt;
    const k = Math.min(1, tween.t / tween.dur);
    const e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    player.x = tween.from.x + (tween.to.x - tween.from.x) * e;
    player.z = tween.from.z + (tween.to.z - tween.from.z) * e;
    player.yaw = tween.from.yaw + (tween.to.yaw - tween.from.yaw) * e;
    player.pitch = tween.from.pitch + (tween.to.pitch - tween.from.pitch) * e;
    if (k >= 1) tween = null;
  } else if (sceneReady && root && !isTypingTarget(document.activeElement) && keysDown.size && $('#modal').classList.contains('hidden')) {
    let mz = 0, mx = 0;
    if (keysDown.has('w') || keysDown.has('arrowup')) mz += 1;
    if (keysDown.has('s') || keysDown.has('arrowdown')) mz -= 1;
    if (keysDown.has('d') || keysDown.has('arrowright')) mx += 1;
    if (keysDown.has('a') || keysDown.has('arrowleft')) mx -= 1;
    if (mz || mx) {
      const len = Math.hypot(mz, mx) || 1;
      mz /= len; mx /= len;
      const speed = (keysDown.has('shift') ? 4.2 : 2.7) * dt;
      const fx = -Math.sin(player.yaw), fz = -Math.cos(player.yaw);
      const rx = Math.cos(player.yaw), rz = -Math.sin(player.yaw);
      const b = ACT_CONFIGS[currentActKey].bounds;
      player.x = Math.min(b.maxX, Math.max(b.minX, player.x + (fx * mz + rx * mx) * speed));
      player.z = Math.min(b.maxZ, Math.max(b.minZ, player.z + (fz * mz + rz * mx) * speed));
    }
  }
  if (sceneReady && root) setCameraFromPlayer();
  updateRigs(dt, t);
  updateGoFx(dt);

  // water ripples
  for (let i = ripples.length - 1; i >= 0; i--) {
    const r = ripples[i];
    r.t += dt;
    if (r.t < 0) { r.mesh.material.opacity = 0; continue; }
    const k = r.t / r.life;
    if (k >= 1) { scene.remove(r.mesh); r.mesh.geometry.dispose(); r.mesh.material.dispose(); ripples.splice(i, 1); continue; }
    const s = 0.5 + k * 2.6;
    r.mesh.scale.set(s, s, s);
    r.mesh.material.opacity = Math.sin(Math.PI * k) * 0.85;
  }
  // gentle water shimmer for the river act
  if (currentActKey === 'river' && root) {
    const water = root.getObjectByName('scene_river_water');
    if (water) water.position.y = Math.sin(t * 1.2) * 0.012;
  }

  renderer.render(scene, camera);
  updateLabels();
}

/* ---------------------------------- events --------------------------------- */
canvas.addEventListener('pointerdown', (ev) => {
  if (ev.button !== 0) return;
  dragging = true; dragDist = 0; lastPointer = { x: ev.clientX, y: ev.clientY };
  canvas.setPointerCapture?.(ev.pointerId);
});
canvas.addEventListener('pointermove', (ev) => {
  if (!dragging) return;
  const dx = ev.clientX - lastPointer.x, dy = ev.clientY - lastPointer.y;
  lastPointer = { x: ev.clientX, y: ev.clientY };
  dragDist += Math.abs(dx) + Math.abs(dy);
  if (dragDist > 4) {
    tween = null;
    player.yaw -= dx * 0.0031;
    player.pitch = Math.max(-1.0, Math.min(0.82, player.pitch - dy * 0.0027));
  }
});
canvas.addEventListener('pointerup', (ev) => {
  if (!dragging) return;
  dragging = false;
  canvas.releasePointerCapture?.(ev.pointerId);
  if (dragDist < 6 && ev.button === 0) {
    const node = pickNodeAt(ev.clientX, ev.clientY);
    if (node) handleSceneClick(node);
  }
});
canvas.addEventListener('pointerleave', () => { dragging = false; });
canvas.addEventListener('pointercancel', () => { dragging = false; });
canvas.addEventListener('wheel', (ev) => { ev.preventDefault(); }, { passive: false });

window.addEventListener('keydown', (ev) => {
  if (isTypingTarget(ev.target)) return;
  const k = ev.key.toLowerCase();
  if (['w', 'a', 's', 'd', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright', 'shift'].includes(k)) {
    keysDown.add(k);
    if (k.startsWith('arrow')) ev.preventDefault();
  }
});
window.addEventListener('keyup', (ev) => { keysDown.delete(ev.key.toLowerCase()); });
window.addEventListener('blur', () => keysDown.clear());

$('#view-bar').addEventListener('click', (ev) => {
  const b = ev.target.closest('button[data-view]');
  if (!b || !currentActKey) return;
  const v = ACT_CONFIGS[currentActKey].views[Number(b.dataset.view)];
  if (!v) return;
  tween = { t: 0, dur: 0.55, from: { ...player }, to: { x: v.x, z: v.z, yaw: v.yaw, pitch: v.pitch } };
});

sideEl.addEventListener('click', (ev) => {
  const tabBtn = ev.target.closest('#tabs button');
  if (tabBtn) { activateTab(tabBtn.dataset.tab); return; }
  const b = ev.target.closest('button');
  if (!b || b.disabled) return;
  const d = b.dataset;
  if (b.id === 'btn-auto-mode' || d.autoToggle !== undefined) { toggleAutoMode(); return; }
  if (d.replayAuto !== undefined) { toggleReplayAuto(); return; }
  if (d.askAgent) {
    selectedAgent = d.askAgent;
    activateTab('talk');
    const inp = $('#talk-input');
    if (inp) { inp.value = d.prompt || ''; inp.focus(); }
    return;
  }
  if (d.action) {
    const payload = { type: d.action };
    if (d.item) payload.item = d.item;
    if (d.stop) payload.stop = d.stop;
    if (d.key) payload.key = d.key;
    if (d.level) payload.level = d.level;
    runAction(payload);
    return;
  }
  if (d.go !== undefined) { runAction({ type: 'go_move', idx: Number(d.go) }); return; }
  if (d.auto) { sendAuto(d.auto, b); return; }
  if (d.prompt) { const inp = $('#talk-input'); if (inp) { inp.value = d.prompt; inp.focus(); } return; }
  if (d.agent) { selectedAgent = d.agent; renderTalkTab(true); return; }
  if (d.tabJump) { activateTab(d.tabJump); return; }
  if (d.ledgerId) { const c = cardFromEvidence(d.ledgerId); if (c) showCard(c); return; }
});

$('#card').addEventListener('click', (ev) => {
  const b = ev.target.closest('button');
  if (!b) return;
  if (b.hasAttribute('data-close-card')) { hideCard(); return; }
  if (b.dataset.cardPack) { runAction({ type: 'pack_item', item: b.dataset.cardPack }); return; }
  if (b.dataset.cardTalk) { selectedAgent = b.dataset.cardTalk; activateTab('talk'); return; }
  if (b.dataset.cardSay) { runAction({ type: 'choose_saying', key: b.dataset.cardSay }); return; }
  if (b.dataset.cardAsk) { runAction({ type: 'ask_slip', key: b.dataset.cardAsk }); return; }
});

$('#modal').addEventListener('click', (ev) => {
  if (ev.target === $('#modal')) { closeModal(); return; }
  const b = ev.target.closest('button');
  if (!b) return;
  if (b.id === 'modal-close' || b.dataset.modalAction === 'close') { closeModal(); return; }
  if (b.dataset.modalAction === 'reset') { closeModal(); doReset(); return; }
  const item = ev.target.closest('[data-ledger-id]');
  if (item) { const c = cardFromEvidence(item.dataset.ledgerId); if (c) showCard(c); }
});

$('#btn-ledger').addEventListener('click', () => activateTab('ledger'));
$('#btn-sources').addEventListener('click', showSourcesModal);
$('#btn-reset').addEventListener('click', doReset);
$('#banner-close').addEventListener('click', () => $('#banner').classList.remove('show'));
$('#btn-enter').addEventListener('click', () => $('#welcome').classList.add('hidden'));

async function doReset() {
  try {
    stopAutoMode();
    stopReplayAuto();
    const p = await apiPost('/api/journey/reset', {});
    applyMeta(p);
    state = p.state;
    hideCard();
    selectedAgent = null;
    currentActKey = null;
    activateTab('act');
    await switchActByNum(1);
    showToast('已重置五幕行旅：回到鲁城门，行囊与账本皆空。', 'ok', 4200);
  } catch (err) {
    showToast(err.message || '重置失败', 'err');
  }
}

/* debugging / automated-walkthrough handle (read-only inspection from Playwright) */
window.__journey = {
  charRigs, autoMode, getState: () => state, getLlm: () => llm, getPlayerApiKey, setPlayerApiKey, goFx, GO3D, REST_SIT, ARM, PRISONER,
  GO_RIG_SCALE, GO_SIT_DROP,
  applyStage, goPoint, prisonerSlot, solveArmIKLocal, solveReachPose, solveTorsoForElbow, samplePlace, makePlacePlan, REST_HAND_LOCAL, ARM_L_CFG, ARM_R_CFG, LAP_LEFT, LAP_LEFT_PLACE, POLE_L, REST_ARM_Q, REST_FORE_R_Q,
  scene, camera, renderer, player, THREE,
  setDebugCam: (x, y, z, yaw, pitch) => { debugCam = (x == null) ? null : { x, y, z, yaw, pitch }; },
};

/* ---------------------------------- boot ----------------------------------- */
async function boot() {
  try {
    const [st, ev] = await Promise.all([apiGet('/api/journey/state'), apiGet('/api/evidence')]);
    evidence = ev;
    evidenceIndex = Object.fromEntries((ev.elements || []).map((e) => [e.element_id, e]));
    applyMeta(st);
    state = st.state;
    resizeRenderer();
    renderHeader();
    renderHud();
    activateTab('act');
    const key = ACT_KEYS[state.act - 1];
    currentActKey = key;
    try { history.replaceState(null, '', `#${key}`); } catch (e) { /* ignore */ }
    animate();
    await loadScene(key);
  } catch (err) {
    console.error('boot failed', err);
    setLoading(false);
    showToast(`启动失败：${err.message}`, 'err', 10000);
  }
}

boot();
