import { makeJourney, playThrough } from './helpers.js';

describe('five-act journey state machine', () => {
  it('starts at act 1 with an empty ledger and no unlocked future acts', () => {
    const j = makeJourney();
    const s = j.snapshot();
    expect(s.act).toBe(1);
    expect(s.act_id).toBe('gate');
    expect(s.tally).toEqual({ evidenced: 0, inferred: 0, invented: 0, total: 0 });
    expect(s.route.map((r) => r.id)).toEqual(['gate', 'wilds', 'archive', 'go', 'river']);
    expect(s.route[0].current).toBe(true);
    expect(s.route.filter((r) => r.unlocked)).toHaveLength(1);
    expect(s.go.board.filter((v) => v !== 0)).toHaveLength(4);
    expect(s.go.total).toBe(43);
  });

  it('requires the three evidenced gate items before departing', () => {
    const j = makeJourney();
    expect(j.action({ type: 'depart_gate' }).ok).toBe(false);
    j.action({ type: 'pack_item', item: 'carriage' });
    j.action({ type: 'pack_item', item: 'horses' });
    const fail = j.action({ type: 'depart_gate' });
    expect(fail.ok).toBe(false);
    expect(fail.message).toContain('一竖子');
    j.action({ type: 'pack_item', item: 'servant' });
    const ok = j.action({ type: 'depart_gate' });
    expect(ok.ok).toBe(true);
    expect(ok.transition).toBe(2);
    expect(j.act).toBe(2);
  });

  it('gives 15 entries (据5 推6 设4) for the minimal full playthrough', () => {
    const j = makeJourney();
    const { finish } = playThrough(j, { askAllSlips: false });
    const s = j.snapshot();
    expect(s.complete).toBe(true);
    expect(s.tally).toEqual({ evidenced: 5, inferred: 6, invented: 4, total: 15 });
    expect(finish.summary.tally).toEqual(s.tally);
    expect(new Set(s.ledger.map((x) => x.id)).size).toBe(15);
  });

  it('gives 18 entries (据8 推6 设4) when all four ritual slips are asked', () => {
    const j = makeJourney();
    playThrough(j, { askAllSlips: true });
    const s = j.snapshot();
    expect(s.tally).toEqual({ evidenced: 8, inferred: 6, invented: 4, total: 18 });
    expect(s.archive.asked).toEqual(['eclipse', 'masters', 'shiyi', 'boqin']);
  });

  it('blocks shortcuts at every act boundary', () => {
    const j = makeJourney();
    expect(j.action({ type: 'go_next' }).ok).toBe(false);
    for (const item of ['carriage', 'horses', 'servant']) j.action({ type: 'pack_item', item });
    j.action({ type: 'depart_gate' });
    expect(j.action({ type: 'leave_wilds' }).ok).toBe(false);
    for (const stop of ['song', 'zheng', 'ford']) j.action({ type: 'visit_stop', stop });
    j.action({ type: 'leave_wilds' });
    expect(j.action({ type: 'leave_archive' }).ok).toBe(false);
    j.action({ type: 'ask_slip', key: 'eclipse' });
    j.action({ type: 'leave_archive' });
    expect(j.action({ type: 'leave_court' }).ok).toBe(false);
    expect(j.action({ type: 'go_move', idx: 10 }).ok).toBe(false);
    expect(j.action({ type: 'set_go_level' }).ok).toBe(false);
    expect(j.action({ type: 'choose_saying', key: 'pride' }).ok).toBe(false);
    expect(j.action({ type: 'finish_journey' }).ok).toBe(false);
  });

  it('supports go_prev, go_restart and go_finish with authoritative board resync', () => {
    const j = makeJourney();
    for (const item of ['carriage', 'horses', 'servant']) j.action({ type: 'pack_item', item });
    j.action({ type: 'depart_gate' });
    for (const stop of ['song', 'zheng', 'ford']) j.action({ type: 'visit_stop', stop });
    j.action({ type: 'leave_wilds' });
    j.action({ type: 'ask_slip', key: 'eclipse' });
    j.action({ type: 'leave_archive' });

    for (let i = 0; i < 36; i += 1) j.action({ type: 'go_next' });
    expect(j.go.cursor).toBe(36);
    expect(j.go.captures_black).toBe(1);
    const after36 = j.snapshot().go_summary;
    expect(after36).toEqual({ black: 20, white: 19, moves: 39 });

    const prev = j.action({ type: 'go_prev' });
    expect(prev.ok).toBe(true);
    expect(j.go.cursor).toBe(35);
    expect(j.go.captures_black).toBe(0);
    expect(j.go.board[78]).toBe(2); // captured white stone is back
    expect(j.go.board[79]).toBe(0);

    j.action({ type: 'go_next' });
    expect(j.go.cursor).toBe(36);
    expect(j.go.board[78]).toBe(0);

    const restart = j.action({ type: 'go_restart' });
    expect(restart.ok).toBe(true);
    expect(j.go.cursor).toBe(0);
    expect(j.snapshot().go_summary).toEqual({ black: 2, white: 2, moves: 4 });
    expect(j.go.finished).toBe(false);

    for (let i = 0; i < 43; i += 1) j.action({ type: 'go_next' });
    expect(j.go.finished).toBe(true);
    // go_finish is rejected once the game is already finished (same contract as Python)
    expect(j.action({ type: 'go_finish' }).ok).toBe(false);
  });

  it('emits hand-placement gestures with capture timing and seated opposite seats', () => {
    const j = makeJourney();
    for (const item of ['carriage', 'horses', 'servant']) j.action({ type: 'pack_item', item });
    j.action({ type: 'depart_gate' });
    for (const stop of ['song', 'zheng', 'ford']) j.action({ type: 'visit_stop', stop });
    j.action({ type: 'leave_wilds' });
    j.action({ type: 'ask_slip', key: 'eclipse' });
    j.action({ type: 'leave_archive' });

    const shown = j.action({ type: 'scene_shown', act: 4 });
    expect(shown.ok).toBe(true);
    expect(shown.stage).toHaveLength(2);
    expect(shown.stage.every((c) => c.op === 'walk' && c.pose_after === 'sitting')).toBe(true);
    const seat = j.snapshot().stage.go;
    expect(seat.laozi.pos).toEqual([4.6, 0.06, 0.06]);
    expect(seat.confucius.pos).toEqual([4.6, 0.06, 1.34]);
    expect(Math.abs(seat.laozi.yaw - seat.confucius.yaw)).toBeCloseTo(Math.PI, 5);

    let r = null;
    for (let i = 0; i < 36; i += 1) r = j.action({ type: 'go_next' });
    const place = r.stage.find((c) => c.gesture === 'place');
    expect(place.actor).toBe('confucius');
    expect(place.color).toBe('black');
    expect(place.captured).toEqual([78]);
    expect(place.dur).toBeCloseTo(1.45 + 1.10, 6);
    expect(r.stage.some((c) => c.gesture === 'nod' && c.delay === 0.8)).toBe(true);
  });

  it('keeps at least one required slip and lets 老聃 remain silent', () => {
    const j = makeJourney();
    for (const item of ['carriage', 'horses', 'servant']) j.action({ type: 'pack_item', item });
    j.action({ type: 'depart_gate' });
    for (const stop of ['song', 'zheng', 'ford']) j.action({ type: 'visit_stop', stop });
    j.action({ type: 'leave_wilds' });
    const silent = j.action({ type: 'ask_silence' });
    expect(silent.ok).toBe(true);
    expect(j.archive.silent_count).toBe(1);
    expect(silent.reply.tier).toBe('invented');
    expect(silent.stage.some((c) => c.op === 'walk')).toBe(true);
    expect(j.action({ type: 'leave_archive' }).ok).toBe(false);
    j.action({ type: 'ask_slip', key: 'masters' });
    expect(j.action({ type: 'leave_archive' }).ok).toBe(true);
  });

  it('never lets a second farewell saying be chosen', () => {
    const j = makeJourney();
    playThrough(j, { saying: 'hidden' });
    expect(j.river.chosen).toBe('hidden');
    expect(j.action({ type: 'choose_saying', key: 'words' }).ok).toBe(false);
  });

  it('marks the 野渡 card as a later echo, never as a 518 BCE slogan', () => {
    const j = makeJourney();
    for (const item of ['carriage', 'horses', 'servant']) j.action({ type: 'pack_item', item });
    j.action({ type: 'depart_gate' });
    const r = j.action({ type: 'visit_stop', stop: 'ford' });
    expect(r.later_echo).toBe(true);
    expect(r.card.later_echo.era).toContain('东汉');
    expect(r.message).toContain('不是前518年的现场口号');
  });

  it('reset returns to a clean act 1 state', () => {
    const j = makeJourney();
    playThrough(j);
    j.action({ type: 'reset' });
    const s = j.snapshot();
    expect(s.act).toBe(1);
    expect(s.tally.total).toBe(0);
    expect(s.complete).toBe(false);
    expect(s.dialogue.messages).toHaveLength(0);
  });
});
