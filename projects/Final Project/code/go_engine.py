#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Authoritative 17×17 “礼弈” Go engine + Lao Dan's move AI.

Two strength levels are provided:

  level="strong" (default, 2026-12-27 upgrade, “不争·精进”)
      A tactical/positional evaluator with one-ply tactical look-ahead:
        * captures and saves own groups in atari (救气)
        * refuses self-atari (禁自紧气) and filling own eyes (不填己眼)
        * connects weak friendly groups / cuts adjacent opponent groups
        * atari threats only when the attacking stone is safe
        * 3rd/4th-line opening values, star points, extension & influence
        * mild “不争” restraint: dislikes unnecessary contact / over-concentration,
          follows solid, balanced moves rather than greedy fights
        * worst-case check: for the top candidates, if the opponent can capture
          a white group or put a big group into atari next turn, the move is penalised
  level="basic" (the original heuristic kept for comparison / “初学” strength)
      liberties + avoid captures + avoid contact + centre distance.

Evidence boundary (Week 9):
  - 弈之存在: evidenced (《左传·襄公二十五年》前548、《论语·阳货》17.22)
  - 17×17 盘制/材质/棋风: inferred (Han–Wei standard board, 289 points)
  - Simplified rules + AI evaluator/weights/difficulty levels: invented (design)
"""

from __future__ import annotations

from typing import Any

GO_N = 17
EMPTY, BLACK, WHITE = 0, 1, 2

# 17×17 hoshi (star) points and komoku-like 3-4 points used for opening guidance.
_STAR_17 = {(3, 3), (3, 13), (13, 3), (13, 13), (3, 8), (8, 3), (8, 13), (13, 8), (8, 8)}
_KOMOKU_17 = {(3, 4), (4, 3), (3, 12), (4, 13), (12, 3), (13, 4), (12, 13), (13, 12)}


def neighbors(idx: int, n: int = GO_N) -> list[int]:
    r, c = divmod(idx, n)
    out = []
    if r > 0:
        out.append(idx - n)
    if r < n - 1:
        out.append(idx + n)
    if c > 0:
        out.append(idx - 1)
    if c < n - 1:
        out.append(idx + 1)
    return out


def group_and_liberties(board: list[int], start: int, n: int = GO_N) -> tuple[list[int], set[int]]:
    color = board[start]
    seen = {start}
    stones: list[int] = []
    libs: set[int] = set()
    stack = [start]
    while stack:
        cur = stack.pop()
        stones.append(cur)
        for nb in neighbors(cur, n):
            if board[nb] == EMPTY:
                libs.add(nb)
            elif board[nb] == color and nb not in seen:
                seen.add(nb)
                stack.append(nb)
    return stones, libs


def try_move(
    board: list[int],
    idx: int,
    color: int,
    ko_idx: int | None = None,
    n: int = GO_N,
) -> dict[str, Any]:
    if not (0 <= idx < n * n):
        return {"ok": False, "reason": "越界"}
    if board[idx] != EMPTY:
        return {"ok": False, "reason": "该交叉点已有棋子"}
    if ko_idx is not None and idx == ko_idx:
        return {"ok": False, "reason": "劫：不可立即回提"}

    nb_board = list(board)
    nb_board[idx] = color
    opp = WHITE if color == BLACK else BLACK
    captured: list[int] = []
    for nb in neighbors(idx, n):
        if nb_board[nb] == opp and nb not in captured:
            stones, libs = group_and_liberties(nb_board, nb, n)
            if not libs:
                captured.extend(stones)
    for s in captured:
        nb_board[s] = EMPTY

    own_stones, own_libs = group_and_liberties(nb_board, idx, n)
    if not own_libs:
        return {"ok": False, "reason": "禁自杀：落子后己方无气"}

    ko_point = None
    if len(captured) == 1 and len(own_stones) == 2 and len(own_libs) == 1:
        ko_point = captured[0]
    return {
        "ok": True,
        "reason": "",
        "board": nb_board,
        "captured": len(captured),
        "captured_points": captured,
        "ko_point": ko_point,
        "own_liberties": len(own_libs),
        "own_size": len(own_stones),
    }


def legal_moves(board: list[int], color: int, ko_idx: int | None = None) -> list[int]:
    out = []
    for i in range(len(board)):
        if board[i] != EMPTY:
            continue
        res = try_move(board, i, color, ko_idx)
        if res["ok"]:
            out.append(i)
    return out


def board_summary(board: list[int]) -> dict[str, Any]:
    b = sum(1 for v in board if v == BLACK)
    w = sum(1 for v in board if v == WHITE)
    return {"black": b, "white": w, "moves": b + w}


def score_area(board: list[int], n: int = GO_N) -> dict[str, Any]:
    """Simple Chinese-style area estimate: stones + empty regions bordered by one colour only.
    Used for the offline AI-strength benchmark (not for in-game adjudication)."""
    seen = [False] * (n * n)
    terr_b = terr_w = 0
    for i in range(n * n):
        if board[i] != EMPTY or seen[i]:
            continue
        seen[i] = True
        stack = [i]
        region: list[int] = []
        border: set[int] = set()
        while stack:
            cur = stack.pop()
            region.append(cur)
            for nb in neighbors(cur, n):
                if board[nb] == EMPTY:
                    if not seen[nb]:
                        seen[nb] = True
                        stack.append(nb)
                else:
                    border.add(board[nb])
        if border == {BLACK}:
            terr_b += len(region)
        elif border == {WHITE}:
            terr_w += len(region)
    b = sum(1 for v in board if v == BLACK) + terr_b
    w = sum(1 for v in board if v == WHITE) + terr_w
    return {"black": b, "white": w, "black_territory": terr_b, "white_territory": terr_w, "winner": "black" if b > w else ("white" if w > b else "draw"), "margin": abs(b - w)}


# --------------------------------------------------------------------------- #
# Legacy heuristic (“初学”): liberties + few captures + little contact + edge
# --------------------------------------------------------------------------- #

def choose_move_basic(board: list[int], color: int = WHITE, ko_idx: int | None = None, n: int = GO_N) -> int | None:
    opp = WHITE if color == BLACK else BLACK
    center = (n - 1) / 2.0
    best_idx: int | None = None
    best_score = float("-inf")
    for i in legal_moves(board, color, ko_idx):
        res = try_move(board, i, color, ko_idx)
        score = 2.2 * res["own_liberties"] - 4.0 * res["captured"]
        r, c = divmod(i, n)
        opp_neighbors = sum(1 for nb in neighbors(i, n) if board[nb] == opp)
        score -= 1.3 * opp_neighbors
        dist = ((r - center) ** 2 + (c - center) ** 2) ** 0.5
        score -= 0.02 * dist
        if res["captured"] == 0 and opp_neighbors == 0:
            score += 0.35
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx


# --------------------------------------------------------------------------- #
# Upgraded evaluator (“不争·精进”)
# --------------------------------------------------------------------------- #

def _adjacent_groups(board: list[int], idx: int, n: int) -> tuple[list[tuple[list[int], set[int]]], list[tuple[list[int], set[int]]]]:
    """Return (friendly_groups, opponent_groups) adjacent to empty point idx (before the move)."""
    me = board[idx]  # normally EMPTY
    # We infer colours from neighbours by checking each neighbour's group only once.
    seen: set[int] = set()
    by_color: dict[int, list[tuple[list[int], set[int]]]] = {BLACK: [], WHITE: []}
    for nb in neighbors(idx, n):
        v = board[nb]
        if v == EMPTY or nb in seen:
            continue
        stones, libs = group_and_liberties(board, nb)
        seen.update(stones)
        by_color[v].append((stones, libs))
    return by_color[BLACK], by_color[WHITE]


def _local_neighbourhood(board: list[int], idx: int, color: int, n: int = GO_N) -> dict[str, int]:
    r, c = divmod(idx, n)
    opp = WHITE if color == BLACK else BLACK
    out = {"own1": 0, "own2": 0, "own3": 0, "opp1": 0, "opp2": 0, "opp3": 0}
    for dr in range(-3, 4):
        for dc in range(-3, 4):
            if dr == 0 and dc == 0:
                continue
            rr, cc = r + dr, c + dc
            if not (0 <= rr < n and 0 <= cc < n):
                continue
            v = board[rr * n + cc]
            d = max(abs(dr), abs(dc))
            if v == color:
                out[f"own{d}"] += 1
            elif v == opp:
                out[f"opp{d}"] += 1
    return out


def _worst_reply_penalty(board: list[int], color: int, n: int = GO_N) -> float:
    """One-ply worst-case check: how much can the opponent hurt us immediately?
    Looks at opponent captures of our stones and atari threats against our groups with 2 liberties."""
    opp = WHITE if color == BLACK else BLACK
    cand: set[int] = set()
    checked_groups: set[int] = set()
    for i, v in enumerate(board):
        if v != color:
            continue
        # find this stone's group once
        stones, libs = group_and_liberties(board, i)
        rep = min(stones)
        if rep in checked_groups:
            continue
        checked_groups.add(rep)
        if len(libs) == 1:
            # opponent can capture by playing on the last liberty
            cand.update(libs)
        elif len(libs) == 2 and len(stones) >= 2:
            # opponent may threaten atari; only consider if one of the liberties is adjacent to opponent stones
            for lib in libs:
                if any(board[p] == opp for p in neighbors(lib, n)):
                    cand.add(lib)
    penalty = 0.0
    for p in cand:
        r = try_move(board, p, opp, None, n)
        if not r["ok"]:
            continue
        nb = r["board"]
        if r["captured"]:
            pen = r["captured"] * 10.5 + 2.5
            if r.get("ko_point") is not None:
                pen *= 0.5
            if pen > penalty:
                penalty = pen
        else:
            # did the opponent put one of our groups into atari?
            worst = 0
            for q in neighbors(p, n):
                if nb[q] != color:
                    continue
                st, lb = group_and_liberties(nb, q)
                if len(lb) == 1 and len(st) >= 2:
                    # we could still save it by extending, so the threat is partial
                    worst = max(worst, len(st))
            if worst:
                penalty = max(penalty, worst * 1.15)
    return penalty


def _evaluate_move(board: list[int], idx: int, color: int, ko_idx: int | None, n: int) -> tuple[float, dict[str, Any]] | None:
    res = try_move(board, idx, color, ko_idx, n)
    if not res["ok"]:
        return None
    nb: list[int] = res["board"]
    opp = WHITE if color == BLACK else BLACK
    captured: int = res["captured"]
    nbrs = neighbors(idx, n)

    friendly_adj, opp_adj = _adjacent_groups(board, idx, n)
    f_groups = friendly_adj if color == BLACK else opp_adj
    o_groups = opp_adj if color == BLACK else friendly_adj

    own_stones, own_libs = group_and_liberties(nb, idx)
    own_size = len(own_stones)
    own_lib = len(own_libs)

    score = 0.0
    tactical = captured > 0

    # 1) captures: real profit; more valuable when they also rescue a friendly group
    if captured:
        score += captured * 11.0 + 3.0

    # 2) saving friendly groups that were in atari
    saved = sum(len(st) for st, lb in f_groups if len(lb) == 1)
    weak_friends = sum(1 for st, lb in f_groups if len(lb) <= 2)
    if saved:
        score += 16.0 + saved * 7.0
        tactical = True

    # 3) own group liberties / refuse self-atari & heavy shapes
    if own_lib == 1:
        if captured == 0:
            score -= 26.0 + 2.2 * own_size
        else:
            score -= 6.0
    else:
        score += min(own_lib, 5) * (1.05 + 0.13 * min(own_size, 8))
        if own_lib == 2:
            score -= 0.7 + 0.45 * max(0, own_size - 2)

    # 4) atari on adjacent opponent groups (only valuable if our stone is safe or captures)
    atari_bonus = 0.0
    for st, lb_before in o_groups:
        rep = st[0]
        if nb[rep] != opp:  # captured
            continue
        st2, lb2 = group_and_liberties(nb, rep)
        if len(lb2) == 1:
            atari_bonus += min(len(st2), 8) * 2.4 + 2.0
            tactical = True
        elif len(lb2) == 2 and len(st2) >= 3 and own_lib >= 3:
            # attacking a heavy group with 2 liberties is a mild plus
            atari_bonus += 0.6
    score += atari_bonus if (own_lib >= 2 or captured) else atari_bonus * 0.25

    # 5) connection / cut
    if len(f_groups) >= 2:
        score += 2.5 + weak_friends * 1.6
    elif weak_friends and own_lib >= 2:
        score += 2.0
    adjacent_opp_count = sum(1 for p in nbrs if board[p] == opp)
    adjacent_own_count = sum(1 for p in nbrs if board[p] == color)
    if adjacent_opp_count >= 2 and adjacent_own_count == 0 and own_lib >= 2:
        score += 2.2  # cutting point
    if adjacent_own_count == 2 and adjacent_opp_count == 2 and own_lib >= 3:
        score += 1.2  # bamboo/connection junction

    # 6) eyes: never fill own eye unless capturing
    if not captured and nbrs and all(board[p] == color for p in nbrs):
        score -= 15.0

    # 7) lines / opening values
    r, c = divmod(idx, n)
    line = min(r, c, n - 1 - r, n - 1 - c)
    stones_total = sum(1 for v in board if v != EMPTY)
    opening = stones_total <= 14
    if line == 0:
        score -= 0.7 if tactical else 3.2
    elif line == 1:
        score += 0.3 if tactical else -1.0
    elif line == 2:
        score += 1.5
    elif line == 3:
        score += 2.0
    elif line == 4:
        score += 0.7
    if opening and not tactical:
        if line in (2, 3):
            score += 0.8
        elif line in (1, 4):
            score -= 0.4
        if (r, c) in _STAR_17:
            score += 1.5
        if (r, c) in _KOMOKU_17:
            score += 1.0
        if (r, c) == (8, 8):
            score += 0.6  # 守中 / 天元

    # 8) neighbourhood: extension, over-concentration, contact restraint (“不争”), intrusion
    if not tactical:
        loc = _local_neighbourhood(board, idx, color, n)
        # over-concentration next to an already healthy own group (not in the opening)
        if not opening and len(f_groups) == 1:
            st, lb = f_groups[0]
            if len(lb) >= 3 and len(st) >= 2:
                score -= 1.0
        # extension / influence around friendly stones
        score += min(loc["own2"], 3) * 0.55 + min(loc["own3"], 4) * 0.38
        # contact restraint: Lao Dan dislikes unnecessary close fighting
        contact_pen = min(loc["opp1"], 3) * 0.85
        if loc["own1"] >= 1 or own_lib >= 4:
            contact_pen *= 0.45
        score -= contact_pen
        # don't jump deep into a strong opponent area with no support
        if loc["opp1"] + loc["opp2"] >= 4 and loc["own1"] + loc["own2"] == 0:
            score -= 2.6
        # prefer the side with some friendly support in the middle game
        if not opening and loc["own2"] + loc["own3"] == 0 and loc["opp2"] + loc["opp3"] >= 2:
            score -= 0.8

    # 9) ko: creating a ko without saving anything is usually a small loss
    if res.get("ko_point") is not None and not saved:
        score -= 1.5

    return score, {"captured": captured, "own_lib": own_lib, "own_size": own_size, "saved": saved, "tactical": tactical, "atari_bonus": atari_bonus}


def choose_move_strong(
    board: list[int],
    color: int = WHITE,
    ko_idx: int | None = None,
    n: int = GO_N,
    lookahead: bool = True,
    top_k: int = 10,
) -> int | None:
    """Strong heuristic + one-ply tactical look-ahead. Deterministic."""
    if ko_idx is not None:
        # ko_idx is only meaningful as a prohibition; try_move checks the exact point
        pass
    scored: list[tuple[float, int]] = []
    for i in range(n * n):
        if board[i] != EMPTY:
            continue
        ev = _evaluate_move(board, i, color, ko_idx, n)
        if ev is None:
            continue
        scored.append((ev[0], i))
    if not scored:
        return None
    scored.sort(key=lambda t: (-t[0], t[1]))
    if not lookahead:
        return scored[0][1]
    # shortlist: top_k static candidates + a few clearly tactical ones (captures / saves / atari)
    cand: list[tuple[float, int]] = []
    seen: set[int] = set()
    for sc, i in scored[:top_k]:
        cand.append((sc, i))
        seen.add(i)
    for sc, i in scored:
        if len(cand) >= top_k + 6:
            break
        if i in seen:
            continue
        ev = _evaluate_move(board, i, color, ko_idx, n)
        if ev and ev[1]["tactical"]:
            cand.append((sc, i))
            seen.add(i)
    best_idx: int | None = None
    best_val = float("-inf")
    for sc, i in cand:
        ev = _evaluate_move(board, i, color, ko_idx, n)
        if ev is None:
            continue
        res = try_move(board, i, color, ko_idx, n)
        if res.get("captured", 0) > 0:
            # capturing moves cannot be refuted by an immediate recapture of the same stones;
            # only apply the opponent threat check for non-capturing moves
            val = sc
        else:
            val = sc - _worst_reply_penalty(res["board"], color, n)
        if val > best_val:
            best_val = val
            best_idx = i
    return best_idx


def choose_move(board: list[int], color: int, ko_idx: int | None = None, n: int = GO_N, level: str = "strong") -> int | None:
    if level == "basic":
        return choose_move_basic(board, color, ko_idx, n)
    return choose_move_strong(board, color, ko_idx, n)


def choose_laozi_move(board: list[int], ko_idx: int | None = None, n: int = GO_N, level: str = "strong") -> int | None:
    """Lao Dan's move chooser (white). `level` = 'strong' (default, 不争·精进) or 'basic' (legacy)."""
    return choose_move(board, WHITE, ko_idx, n, level=level)


if __name__ == "__main__":
    b = [EMPTY] * (GO_N * GO_N)
    moves = []
    ko = None
    for _ in range(6):
        for col in (BLACK, WHITE):
            mv = choose_laozi_move(b, ko) if col == WHITE else choose_move_strong(b, BLACK, ko)
            if mv is None:
                break
            r = try_move(b, mv, col, ko)
            b, ko = r["board"], r["ko_point"]
            moves.append((col, divmod(mv, GO_N)))
    print("sample legal sequence:", moves, board_summary(b))
