import { EVIDENCE, PASSAGES, makeJourney, playThrough, readJson } from './helpers.js';

const TIERS = ['evidenced', 'inferred', 'invented'];

describe('historical evidence boundary', () => {
  it('keeps the source/passage/element counts stable', () => {
    expect(EVIDENCE.sources).toHaveLength(25);
    expect(EVIDENCE.passages).toHaveLength(36);
    expect(EVIDENCE.elements).toHaveLength(39);
    const counts = { evidenced: 0, inferred: 0, invented: 0 };
    for (const el of EVIDENCE.elements) counts[el.status] += 1;
    expect(counts).toEqual({ evidenced: 19, inferred: 12, invented: 8 });
  });

  it('gives every element a valid 据/推/设 tier and reasoning', () => {
    for (const el of EVIDENCE.elements) {
      expect(TIERS, el.element_id).toContain(el.status);
      expect(String(el.reasoning || '').trim().length, `${el.element_id} reasoning`).toBeGreaterThan(0);
      if (el.status === 'evidenced') {
        expect((el.source_id_list || el.source_ids || []).length, `${el.element_id} sources`).toBeGreaterThan(0);
      }
    }
  });

  it('keeps all 18 ledger definitions with valid tiers and source notes', () => {
    const jd = readJson('data/journey_data.json');
    const ledger = jd.elements.filter((e) => e.is_ledger);
    expect(ledger).toHaveLength(18);
    for (const el of ledger) {
      expect(TIERS, el.element_id).toContain(el.status);
      expect(String(el.week09_source_note || el.basis_quote || '').trim().length, `${el.element_id} note`).toBeGreaterThan(0);
      expect(String(el.reasoning || '').trim().length, `${el.element_id} reasoning`).toBeGreaterThan(0);
    }
    const count = { evidenced: 0, inferred: 0, invented: 0 };
    for (const el of ledger) count[el.status] += 1;
    expect(count).toEqual({ evidenced: 8, inferred: 6, invented: 4 });
  });

  it('every ledger entry admitted during a full playthrough has a valid tier, label, source and act', () => {
    const j = makeJourney();
    playThrough(j, { askAllSlips: true });
    expect(j.ledger).toHaveLength(18);
    for (const entry of j.ledger) {
      expect(TIERS, entry.id).toContain(entry.tier);
      expect(['据', '推', '设']).toContain(entry.tier_zh);
      expect(entry.label.length).toBeGreaterThan(0);
      expect(entry.source.length, `${entry.id} source`).toBeGreaterThan(0);
      expect(entry.act.length).toBeGreaterThan(0);
    }
  });

  it('keeps exactly three later passages blocked from agents', () => {
    expect(PASSAGES).toHaveLength(36);
    expect(PASSAGES.filter((p) => Number(p.era_accessible_to_agents) === 1)).toHaveLength(33);
    const blocked = PASSAGES.filter((p) => Number(p.era_accessible_to_agents) === 0).map((p) => p.passage_id).sort();
    expect(blocked).toEqual(['PAS-11', 'PAS-35', 'PAS-36']);
    const blockedText = PASSAGES.filter((p) => Number(p.era_accessible_to_agents) === 0).map((p) => p.work + p.topic).join(' ');
    expect(blockedText).toContain('天运');
    expect(blockedText).toContain('艺文志');
    expect(blockedText).toContain('子罕');
  });

  it('uses exact locators in the four ritual slips', () => {
    const jd = readJson('data/journey_data.json');
    const want = ['archive-eclipse', 'archive-masters', 'archive-shiyi', 'archive-boqin'];
    for (const id of want) {
      const el = jd.elements.find((e) => e.element_id === id);
      expect(el.status).toBe('evidenced');
      expect(el.source_label).toContain('《礼记·曾子问》');
      expect(String(el.quote || '').length).toBeGreaterThan(20);
      expect((el.source_ids || []).length).toBeGreaterThan(0);
    }
  });

  it('keeps the 19-line Go game explicitly marked inferred/invented, with only "弈存在" evidenced', () => {
    const jd = readJson('data/journey_data.json');
    const byId = Object.fromEntries(jd.elements.map((e) => [e.element_id, e]));
    expect(byId['go-game'].status).toBe('evidenced');
    expect(byId['go-style'].status).toBe('inferred');
    expect(byId['go-board'].status).toBe('invented');
    expect(byId['go-board'].tier_zh).toBe('设');
    expect(byId['go-board'].ledger_label).toContain('19 路');
    expect(byId['go-board'].ledger_label).toContain('43 手');
  });
});
