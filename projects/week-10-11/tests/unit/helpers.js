import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Journey } from '../../src/core/journey.js';

export const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');

export function readJson(rel) {
  return JSON.parse(readFileSync(resolve(ROOT, rel), 'utf8'));
}

export function makeJourney() {
  const journeyData = readJson('data/journey_data.json');
  const importedGame = readJson('data/imported_game.json');
  return new Journey({ elements: journeyData.elements, importedGame, acts: journeyData.acts || [] });
}

export const EVIDENCE = readJson('data/evidence.json');
export const PASSAGES = readJson('data/passages.json');
export const SKILLS = readJson('data/skills.json');

/** Play the full required flow. askAllSlips=false asks only one ritual case (15 entries); true asks four (18). */
export function playThrough(journey, { askAllSlips = false, saying = 'pride' } = {}) {
  for (const item of ['carriage', 'horses', 'servant']) {
    const r = journey.action({ type: 'pack_item', item });
    if (!r.ok) throw new Error(`pack ${item}: ${r.message}`);
  }
  const depart = journey.action({ type: 'depart_gate' });
  if (!depart.ok) throw new Error(`depart: ${depart.message}`);
  for (const stop of ['song', 'zheng', 'ford']) {
    const r = journey.action({ type: 'visit_stop', stop });
    if (!r.ok) throw new Error(`stop ${stop}: ${r.message}`);
  }
  const leaveWilds = journey.action({ type: 'leave_wilds' });
  if (!leaveWilds.ok) throw new Error(`leaveWilds: ${leaveWilds.message}`);
  const slips = askAllSlips ? ['eclipse', 'masters', 'shiyi', 'boqin'] : ['eclipse'];
  for (const key of slips) {
    const r = journey.action({ type: 'ask_slip', key });
    if (!r.ok) throw new Error(`ask_slip ${key}: ${r.message}`);
  }
  const leaveArchive = journey.action({ type: 'leave_archive' });
  if (!leaveArchive.ok) throw new Error(`leaveArchive: ${leaveArchive.message}`);
  let lastGo = null;
  for (let i = 0; i < 43; i += 1) {
    lastGo = journey.action({ type: 'go_next' });
    if (!lastGo.ok) throw new Error(`go_next ${i + 1}: ${lastGo.message}`);
  }
  const leaveCourt = journey.action({ type: 'leave_court' });
  if (!leaveCourt.ok) throw new Error(`leaveCourt: ${leaveCourt.message}`);
  const choose = journey.action({ type: 'choose_saying', key: saying });
  if (!choose.ok) throw new Error(`choose: ${choose.message}`);
  const finish = journey.action({ type: 'finish_journey' });
  if (!finish.ok) throw new Error(`finish: ${finish.message}`);
  return { lastGo, finish };
}
