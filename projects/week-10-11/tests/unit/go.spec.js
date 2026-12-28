import { BLACK, EMPTY, WHITE, boardSummary, tryMove } from '../../src/core/go.js';
import { ROOT, makeJourney, readJson } from './helpers.js';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

describe('19×19 Go record', () => {
  const game = readJson('data/imported_game.json');

  it('is a 19-line, white-first, 4-setup-stone, 43-move record', () => {
    expect(game.board_size).toBe(19);
    expect(game.first_color).toBe('white');
    expect(game.setup).toHaveLength(4);
    expect(game.moves).toHaveLength(43);
    expect(game.moves[0].color).toBe('white');
    // 43 is odd, so with strict alternation white also plays the last move.
    expect(game.moves[42].color).toBe('white');
    expect(game.moves.filter((m) => m.color === 'white')).toHaveLength(22);
    expect(game.moves.filter((m) => m.color === 'black')).toHaveLength(21);
  });

  it('keeps only the seven record fields (no players, era, commentary or result)', () => {
    expect(Object.keys(game).sort()).toEqual([
      'board_size', 'coordinate_note', 'first_color', 'moves', 'provenance_note', 'record_id', 'setup',
    ]);
    for (const mv of game.moves) {
      expect(Object.keys(mv).every((k) => ['n', 'x', 'y', 'color'].includes(k))).toBe(true);
    }
  });

  it('replays all 43 moves legally, captures one white stone at move 36, ends black 23 / white 23 / 46 stones', () => {
    const j = makeJourney();
    // direct state-machine setup through the real actions
    j.action({ type: 'pack_item', item: 'carriage' });
    j.action({ type: 'pack_item', item: 'horses' });
    j.action({ type: 'pack_item', item: 'servant' });
    j.action({ type: 'depart_gate' });
    for (const stop of ['song', 'zheng', 'ford']) j.action({ type: 'visit_stop', stop });
    j.action({ type: 'leave_wilds' });
    j.action({ type: 'ask_slip', key: 'eclipse' });
    j.action({ type: 'leave_archive' });

    const start = j.snapshot();
    expect(start.go.cursor).toBe(0);
    expect(start.go.board.filter((v) => v !== EMPTY)).toHaveLength(4);

    let move36 = null;
    for (let i = 0; i < 43; i += 1) {
      const r = j.action({ type: 'go_next' });
      expect(r.ok, `move ${i + 1}`).toBe(true);
      if (i + 1 === 36) move36 = j.go.moves[35];
    }
    expect(move36.color).toBe('black');
    expect(move36.captured).toBe(1);
    expect(move36.captured_idx).toEqual([78]); // move 7 white (2,4), zero-based
    expect(move36.x).toBe(3);
    expect(move36.y).toBe(4);
    expect(j.go.finished).toBe(true);
    expect(j.go.captures_black).toBe(1);
    expect(j.go.captures_white).toBe(0);
    expect(boardSummary(j.go.board)).toEqual({ black: 23, white: 23, moves: 46 });
    expect(j.go.board.filter((v) => v === EMPTY)).toHaveLength(361 - 46);
  });

  it('produces the exact capture at move 36 with the pure rules engine', () => {
    const game = readJson('data/imported_game.json');
    const n = 19;
    let board = new Array(n * n).fill(EMPTY);
    for (const s of game.setup) board[s.y * n + s.x] = s.color === 'black' ? BLACK : WHITE;
    let ko = null;
    for (let i = 0; i < 36; i += 1) {
      const mv = game.moves[i];
      const res = tryMove(board, mv.y * n + mv.x, mv.color === 'black' ? BLACK : WHITE, ko, n);
      expect(res.ok, `move ${i + 1}: ${res.reason}`).toBe(true);
      board = res.board;
      ko = res.ko_point;
      if (i === 35) {
        expect(res.captured).toBe(1);
        expect(res.captured_points).toEqual([78]);
      }
    }
  });

  it('rejects occupied points, out-of-range indexes and suicide', () => {
    const n = 19;
    const board = new Array(n * n).fill(EMPTY);
    expect(tryMove(board, 0, BLACK, null, n).ok).toBe(true);
    board[0] = WHITE;
    expect(tryMove(board, 0, BLACK, null, n)).toMatchObject({ ok: false, reason: '该交叉点已有棋子' });
    expect(tryMove(board, -1, BLACK, null, n)).toMatchObject({ ok: false, reason: '越界' });
    expect(tryMove(board, n * n, BLACK, null, n)).toMatchObject({ ok: false, reason: '越界' });

    // Black surrounded at corner (0,0): white at (1,0),(0,1); black move at corner would have no liberties.
    const suicideBoard = new Array(n * n).fill(EMPTY);
    suicideBoard[1] = WHITE;
    suicideBoard[n] = WHITE;
    expect(tryMove(suicideBoard, 0, BLACK, null, n)).toMatchObject({ ok: false, reason: '禁自杀：落子后己方无气' });
  });

  it('the JS rules engine declares the 19x19 capture constraints', () => {
    const js = readFileSync(resolve(ROOT, 'src/core/go.js'), 'utf8');
    expect(js).toContain('groupAndLiberties');
    expect(js).toContain('export function tryMove');
    expect(js).toContain('captured_points');
  });
});
