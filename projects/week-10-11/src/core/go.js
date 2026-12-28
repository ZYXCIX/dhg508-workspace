// Authoritative Go rules used by the static journey and the dialogue Worker.
// Ported 1:1 from code/go_engine.py (rules only; the offline AI stayed in Python).

export const EMPTY = 0;
export const BLACK = 1;
export const WHITE = 2;

export const indexToXy = (idx, n) => ({ x: idx % n, y: Math.floor(idx / n) });
export const xyToIndex = (x, y, n) => y * n + x;

export function neighbors(idx, n) {
  const x = idx % n;
  const y = Math.floor(idx / n);
  const out = [];
  if (y > 0) out.push(idx - n);
  if (y < n - 1) out.push(idx + n);
  if (x > 0) out.push(idx - 1);
  if (x < n - 1) out.push(idx + 1);
  return out;
}

export function groupAndLiberties(board, start, n) {
  const color = board[start];
  const seen = new Set([start]);
  const stones = [];
  const libs = new Set();
  const stack = [start];
  while (stack.length) {
    const cur = stack.pop();
    stones.push(cur);
    for (const nb of neighbors(cur, n)) {
      if (board[nb] === EMPTY) libs.add(nb);
      else if (board[nb] === color && !seen.has(nb)) {
        seen.add(nb);
        stack.push(nb);
      }
    }
  }
  return { stones, libs };
}

export function tryMove(board, idx, color, koIdx = null, n) {
  if (!Number.isInteger(idx) || idx < 0 || idx >= n * n) {
    return { ok: false, reason: '越界' };
  }
  if (board[idx] !== EMPTY) return { ok: false, reason: '该交叉点已有棋子' };
  if (koIdx !== null && koIdx !== undefined && idx === koIdx) {
    return { ok: false, reason: '劫：不可立即回提' };
  }
  const nextBoard = board.slice();
  nextBoard[idx] = color;
  const opp = color === BLACK ? WHITE : BLACK;
  const captured = [];
  for (const nb of neighbors(idx, n)) {
    if (nextBoard[nb] === opp && !captured.includes(nb)) {
      const { stones, libs } = groupAndLiberties(nextBoard, nb, n);
      if (!libs.size) {
        for (const s of stones) if (!captured.includes(s)) captured.push(s);
      }
    }
  }
  for (const s of captured) nextBoard[s] = EMPTY;

  const own = groupAndLiberties(nextBoard, idx, n);
  if (!own.libs.size) return { ok: false, reason: '禁自杀：落子后己方无气' };

  let koPoint = null;
  if (captured.length === 1 && own.stones.length === 2 && own.libs.size === 1) {
    koPoint = captured[0];
  }
  return {
    ok: true,
    reason: '',
    board: nextBoard,
    captured: captured.length,
    captured_points: captured,
    ko_point: koPoint,
    own_liberties: own.libs.size,
    own_size: own.stones.length,
  };
}

export function boardSummary(board) {
  let black = 0;
  let white = 0;
  for (const v of board) {
    if (v === BLACK) black += 1;
    else if (v === WHITE) white += 1;
  }
  return { black, white, moves: black + white };
}
