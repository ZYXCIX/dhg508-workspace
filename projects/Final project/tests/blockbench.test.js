import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';

const ROOT = process.cwd();
const DIR = resolve(ROOT, 'code/blockbench');
const MODELS = ['kongzi', 'laozi', 'shu', 'kongzi_seated', 'laozi_seated', 'shu_seated', 'cast', 'gate', 'road', 'archive', 'court', 'river'];
const EXPECTED_CUBES = {
  kongzi: 38,
  laozi: 40,
  shu: 31,
  kongzi_seated: 36,
  laozi_seated: 38,
  shu_seated: 30,
  cast: 109,
  gate: 101,
  road: 48,
  archive: 313,
  court: 133,
  river: 74
};

function readModel(name) {
  return JSON.parse(readFileSync(resolve(DIR, `${name}.bbmodel`), 'utf8'));
}

describe('Blockbench source models', () => {
  it('has a 64×64 pixel texture atlas', () => {
    const png = readFileSync(resolve(DIR, 'cast_texture.png'));
    expect([...png.subarray(0, 8)]).toEqual([137, 80, 78, 71, 13, 10, 26, 10]);
    expect(png.readUInt32BE(16)).toBe(64);
    expect(png.readUInt32BE(20)).toBe(64);
  });

  for (const name of MODELS) {
    it(`${name}.bbmodel opens as a free model with an embedded atlas`, () => {
      const model = readModel(name);
      expect(model.meta.model_format).toBe('free');
      expect(model.resolution).toEqual({ width: 64, height: 64 });
      expect(model.elements).toHaveLength(EXPECTED_CUBES[name]);
      expect(model.textures[0].source.startsWith('data:image/png;base64,')).toBe(true);
      expect(model.textures[0].width).toBe(64);
      expect(model.textures[0].height).toBe(64);
    });

    it(`${name}.bbmodel has valid cubes and six face UVs`, () => {
      const model = readModel(name);
      for (const el of model.elements) {
        expect(el.type).toBe('cube');
        expect(el.from).toHaveLength(3);
        expect(el.to).toHaveLength(3);
        for (let i = 0; i < 3; i++) expect(el.to[i]).toBeGreaterThan(el.from[i]);
        expect(Object.keys(el.faces)).toEqual(['north', 'east', 'south', 'west', 'up', 'down']);
        for (const face of Object.values(el.faces)) {
          expect(face.texture).toBe(0);
          expect(face.uv).toHaveLength(4);
          expect(face.uv[0]).toBeGreaterThanOrEqual(0);
          expect(face.uv[2]).toBeLessThanOrEqual(64);
          expect(face.uv[1]).toBeGreaterThanOrEqual(0);
          expect(face.uv[3]).toBeLessThanOrEqual(64);
        }
      }
    });
  }

  it('has a combined cast with three named groups', () => {
    const cast = readModel('cast');
    expect(cast.outliner.map((group) => group.name)).toEqual(['kongzi', 'laozi', 'shu']);
    for (const group of cast.outliner) {
      expect(group.children.length).toBeGreaterThan(20);
    }
  });

  it('has a viewer that reads .bbmodel and uses Three.js', () => {
    const viewer = readFileSync(resolve(DIR, 'viewer.html'), 'utf8');
    expect(viewer).toContain('.bbmodel');
    expect(viewer).toContain("load('cast')");
    expect(viewer).toContain('three.module.js');
    expect(viewer).toContain('OrbitControls');
    expect(viewer).toContain('fetch(`${name}.bbmodel`');
  });

  it('has five environment sets with grouped cubes', () => {
    for (const name of ['gate', 'road', 'archive', 'court', 'river']) {
      const model = readModel(name);
      const groups = model.outliner.map((g) => g.name);
      expect(groups).toContain('props');
      expect(groups.length).toBeGreaterThanOrEqual(3);
      const children = model.outliner.flatMap((g) => g.children);
      expect(children).toHaveLength(model.elements.length);
    }
    const court = readModel('court');
    const stones = court.elements.filter((el) => el.name.startsWith('stone')).length;
    expect(stones).toBe(20);
    expect(court.elements.some((el) => el.name === 'grid_x')).toBe(true);
    expect(court.elements.some((el) => el.name.startsWith('last_'))).toBe(true);
    const gate = readModel('gate');
    expect(gate.elements.some((el) => el.name === 'wheel_rim')).toBe(true);
    expect(gate.elements.some((el) => el.name === 'horse_body')).toBe(true);
  });

  it('has walking actors with speech-driven expressions', () => {
    const page = readFileSync(resolve(DIR, 'journey3d.html'), 'utf8');
    expect(page).toContain('class Actor');
    expect(page).toContain('MOODS');
    expect(page).toContain('pickTarget');
    expect(page).toContain('speakTimer');
    expect(page).toContain('brow_l');
    expect(page).toContain('mouth.scale');
    for (const name of ['kongzi', 'laozi', 'shu']) {
      const model = readModel(name);
      expect(model.elements.some((el) => el.name === 'brow_l')).toBe(true);
      expect(model.elements.some((el) => el.name === 'brow_r')).toBe(true);
      expect(model.elements.some((el) => el.name === 'pupil_l')).toBe(true);
      expect(model.elements.some((el) => el.name === 'pupil_r')).toBe(true);
    }
  });

  it('has a five-scene first-person 3D page', () => {
    const page = readFileSync(resolve(DIR, 'journey3d.html'), 'utf8');
    for (const id of ['gate', 'road', 'archive', 'court', 'river']) {
      expect(page).toContain(`data-scene="${id}"`);
    }
    expect(page).toContain("'gate', 'road', 'archive', 'court', 'river'");
    expect(page).toContain('cast_texture.png');
    expect(page).toContain('第一人称');
    expect(page).toContain('scene=court');
    expect(page).toContain('SphereGeometry');
    expect(page).toContain('TorusGeometry');
    expect(page).toContain('id="intro"');
    expect(page).toContain('btnEnter');
  });

  it('has a first-person archive scene with seated models', () => {
    const scene = readFileSync(resolve(DIR, 'scene.html'), 'utf8');
    expect(scene).toContain("loadModel('kongzi_seated')");
    expect(scene).toContain("loadModel('laozi_seated')");
    expect(scene).toContain('第一人称');
    expect(scene).toContain('const EYE');
  });

  it('documents how to open and export the files', () => {
    const readme = readFileSync(resolve(DIR, 'README.md'), 'utf8');
    expect(readme).toContain('cast.bbmodel');
    expect(readme).toContain('Blockbench');
    expect(readme).toContain('GLTF');
    expect(readme).toContain('Java Entity');
    const index = readFileSync(resolve(ROOT, 'index.html'), 'utf8');
    expect(index).toContain('code/blockbench/viewer.html');
    expect(index).toContain('code/blockbench/scene.html');
  });
});
