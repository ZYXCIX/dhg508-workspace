import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';

const ROOT = process.cwd();
const html = readFileSync(resolve(ROOT, 'code/journey.html'), 'utf8');
const bodyHtml = html.slice(html.indexOf('<body>') + 6, html.indexOf('<script>'));
const script = html.slice(html.indexOf('<script>') + 8, html.indexOf('</script>'));

function makeContext() {
  const gradient = { addColorStop() {} };
  const target = {
    canvas: null,
    createLinearGradient: () => gradient,
    createRadialGradient: () => gradient,
    measureText: () => ({ width: 0 })
  };
  return new Proxy(target, {
    get(obj, prop) {
      if (prop in obj) return obj[prop];
      return () => {};
    },
    set(obj, prop, value) {
      obj[prop] = value;
      return true;
    }
  });
}

beforeAll(() => {
  document.body.innerHTML = bodyHtml;
  HTMLCanvasElement.prototype.getContext = function getContext() {
    return makeContext();
  };
  window.requestAnimationFrame = () => 0;
  window.cancelAnimationFrame = () => {};
  window.eval(script);
});

describe('journey.html · 五场与第一人称', () => {
  it('loads five scenes and 74 lines', () => {
    const { SCENES, LINES } = window.__scene;
    expect(Object.keys(SCENES)).toEqual(['gate', 'road', 'archive', 'court', 'river']);
    expect(LINES).toHaveLength(74);

    const counts = LINES.reduce((acc, line) => {
      acc[line.scene] = (acc[line.scene] || 0) + 1;
      return acc;
    }, {});
    expect(counts).toEqual({ gate: 5, road: 6, archive: 45, court: 10, river: 8 });
  });

  it('switches to 南宫敬叔 as the first-person camera, not a visible character', () => {
    const { LINES, cast, SCENE_CAST } = window.__scene;
    expect(LINES.some((line) => line.who === '你')).toBe(false);
    expect(LINES.some((line) => line.who === '南宫敬叔')).toBe(false);
    expect(LINES.some((line) => line.who === '我')).toBe(true);
    expect(LINES.some((line) => line.who === '竖子')).toBe(false);

    expect(cast.nan).toBeUndefined();
    expect(cast.shu).toBeDefined();
    expect(SCENE_CAST.court.kong).toMatchObject({ x: 105, pose: 'seated', facing: 1 });
    expect(SCENE_CAST.court.lao).toMatchObject({ x: 215, pose: 'seated', facing: -1 });
    expect(SCENE_CAST.court.shu).toMatchObject({ x: 300, pose: 'standing' });
    expect(SCENE_CAST.gate.shu).toBeDefined();
    expect(SCENE_CAST.road.shu).toBeDefined();
  });

  it('does not render a player body / foreground hand', () => {
    expect(html).not.toContain('drawForeground');
    expect(html).not.toContain('povHand');
    expect(html).not.toContain('povArm');
  });

  it('gives every line a scene, shot, source and evidence level', () => {
    const { LINES, SCENES } = window.__scene;
    for (const line of LINES) {
      expect(SCENES[line.scene], line.cls).toBeDefined();
      expect(typeof line.shot, line.cls).toBe('string');
      expect(line.src.length, line.cls).toBeGreaterThan(0);
      expect(['A', 'B', 'C', 'D']).toContain(line.ev);
    }
    for (const level of ['A', 'B', 'C', 'D']) {
      expect(LINES.some((line) => line.ev === level)).toBe(true);
    }
  });

  it('keeps the film defaults: voxel, detail and 3× pixelation', () => {
    const { state } = window.__scene;
    expect(state.voxel).toBe(true);
    expect(state.detail).toBe(true);
    expect(state.pixel).toBe(3);
  });

  it('keeps the scene order and boundaries stable', () => {
    const { LINES } = window.__scene;
    const scenes = LINES.map((line) => line.scene);
    const first = (name) => scenes.indexOf(name);
    const last = (name) => scenes.lastIndexOf(name);
    expect(first('gate')).toBe(0);
    expect(last('gate')).toBe(4);
    expect(first('road')).toBe(5);
    expect(last('road')).toBe(10);
    expect(first('archive')).toBe(11);
    expect(last('archive')).toBe(55);
    expect(first('court')).toBe(56);
    expect(last('court')).toBe(65);
    expect(first('river')).toBe(66);
    expect(last('river')).toBe(73);
  });

  it('has six “我” lines and no “竖子” dialogue', () => {
    const { LINES } = window.__scene;
    expect(LINES.filter((line) => line.who === '我')).toHaveLength(6);
    expect(LINES.filter((line) => line.who === '竖子')).toHaveLength(0);
    expect(LINES.filter((line) => line.who === '南宫敬叔')).toHaveLength(0);
  });

  it('uses first-person narration for the player actions', () => {
    const { LINES } = window.__scene;
    for (const text of [
      '我握住缰绳。车轴响了一声。',
      '夫子在院里摆开棋盘。老子坐下。我在廊下看。',
      '我往后退了半步。'
    ]) {
      expect(LINES.some((line) => line.cls.includes(text)), text).toBe(true);
    }
  });

  it('ends the court scene on the placed stone', () => {
    const { LINES, GO_POSITION, GO_LINES } = window.__scene;
    expect(LINES[65].cls).toContain('我往后退了半步');
    expect(GO_LINES).toBe(17);
    expect(GO_POSITION[GO_POSITION.length - 1]).toEqual([9, 9, 'w']);
  });

  it('marks the Kong–Lao game as constructed and keeps the Go philosophy lines sourced', () => {
    const { LINES } = window.__scene;
    const court = LINES.filter((line) => line.scene === 'court');
    expect(court[0].note).toContain('拟构');
    expect(court.some((line) => line.who === '孔子')).toBe(true);
    expect(court.some((line) => line.who === '老子')).toBe(true);
    expect(court.some((line) => line.cls.includes('知其白，守其黑'))).toBe(true);
    expect(court.some((line) => line.cls.includes('举棋不定'))).toBe(true);
  });

  it('stays a single offline file with inlined scripts and styles', () => {
    expect(html).not.toMatch(/<script[^>]+src=/i);
    expect(html).not.toMatch(/<link[^>]+href=/i);
    expect(html).toContain('id="btnPixel"');
    expect(html).toContain("params.get('px')");
    expect(html).toContain('pixelBuf');
  });
});

describe('围棋 · 17 路与拟构开局', () => {
  it('uses 17 lines and 17 coordinates', () => {
    const { GO_LINES, GO_POSITION } = window.__scene;
    expect(GO_LINES).toBe(17);
    expect(GO_POSITION).toHaveLength(20);
    for (const [i, j] of GO_POSITION) {
      expect(Number.isInteger(i) && i >= 0 && i <= 16).toBe(true);
      expect(Number.isInteger(j) && j >= 0 && j <= 16).toBe(true);
    }
  });

  it('places every stone on a unique intersection', () => {
    const { GO_POSITION } = window.__scene;
    const keys = GO_POSITION.map(([i, j]) => `${i},${j}`);
    expect(new Set(keys).size).toBe(GO_POSITION.length);
  });

  it('is a balanced opening with four 4-4 points and White last', () => {
    const { GO_POSITION } = window.__scene;
    const black = GO_POSITION.filter(([, , color]) => color === 'b');
    const white = GO_POSITION.filter(([, , color]) => color === 'w');
    expect(black).toHaveLength(10);
    expect(white).toHaveLength(10);

    const keys = new Set(GO_POSITION.map(([i, j]) => `${i},${j}`));
    for (const point of ['3,3', '3,13', '13,3', '13,13']) {
      expect(keys.has(point)).toBe(true);
    }
    expect(GO_POSITION[GO_POSITION.length - 1]).toEqual([9, 9, 'w']);
  });

  it('uses side stars and a centre contact, not a random scatter', () => {
    const { GO_POSITION } = window.__scene;
    const keys = new Set(GO_POSITION.map(([i, j]) => `${i},${j}`));
    for (const point of ['8,3', '8,13', '3,8', '13,8', '8,8', '9,9']) {
      expect(keys.has(point), point).toBe(true);
    }
  });

  it('alternates Black and White in move order', () => {
    const { GO_POSITION } = window.__scene;
    GO_POSITION.forEach(([, , color], index) => {
      expect(color, `move ${index + 1}`).toBe(index % 2 === 0 ? 'b' : 'w');
    });
  });
});

describe('交付物与文档', () => {
  it('has a single-file architecture explainer with the required sections', () => {
    const doc = readFileSync(resolve(ROOT, 'docs/architecture-explainer.html'), 'utf8');
    for (const heading of ['系统架构', '五场流程', '空间平面图', '渲染管线', '证据与边界', '三个待定']) {
      expect(doc).toContain(heading);
    }
    expect(doc).toContain('第一人称南宫敬叔');
    expect(doc).not.toMatch(/<script[^>]+src=/i);
    expect(doc).not.toMatch(/<link[^>]+href=/i);
  });

  it('keeps the architecture explainer out of the app entry page', () => {
    const index = readFileSync(resolve(ROOT, 'index.html'), 'utf8');
    expect(index).toContain('code/journey.html');
    expect(index).not.toContain('docs/architecture-explainer.html');
  });

  it('documents the Vitest workflow', () => {
    const readme = readFileSync(resolve(ROOT, 'README.md'), 'utf8');
    expect(readme).toContain('npm test');
    expect(readme).toContain('tests/journey.test.js');
    const pkg = JSON.parse(readFileSync(resolve(ROOT, 'package.json'), 'utf8'));
    expect(pkg.scripts.test).toBe('vitest run');
    expect(pkg.devDependencies.vitest).toBeTruthy();
    expect(pkg.devDependencies.jsdom).toBeTruthy();
    const config = readFileSync(resolve(ROOT, 'vitest.config.js'), 'utf8');
    expect(config).toContain("environment: 'jsdom'");
  });

  it('lets the optional chat proxy keep the player “我” in history', () => {
    const server = readFileSync(resolve(ROOT, 'code/chat_server.py'), 'utf8');
    expect(server).toContain('"孔子", "老子", "你", "我"');
    expect(server).toContain('南宫敬叔');
  });
});
