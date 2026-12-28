#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline strength benchmark for the Go engine: “不争·精进” (strong) vs “初学” (legacy basic).

Plays deterministic games on the 17×17 board until two consecutive passes / no legal move,
then compares Chinese-style area scores (stones + single-colour enclosed empty regions).

Run from the project root:

    python -X utf8 code/bench_go.py
"""

from __future__ import annotations

import time
from typing import Any

from go_engine import BLACK, EMPTY, GO_N, WHITE, board_summary, choose_move, score_area, try_move


def play_game(black_level: str, white_level: str, first_black: int | None = None, max_moves: int = 420) -> dict[str, Any]:
    n = GO_N
    board = [EMPTY] * (n * n)
    ko: int | None = None
    passes = 0
    moves = 0
    t0 = time.perf_counter()
    strong_time = 0.0
    strong_moves = 0
    for m in range(max_moves):
        color = BLACK if m % 2 == 0 else WHITE
        level = black_level if color == BLACK else white_level
        if m == 0 and first_black is not None:
            idx = first_black
        else:
            ts = time.perf_counter()
            idx = choose_move(board, color, ko, n, level=level)
            if level == "strong":
                strong_time += time.perf_counter() - ts
                strong_moves += 1
        if idx is None:
            passes += 1
            if passes >= 2:
                break
            continue
        res = try_move(board, idx, color, ko)
        if not res["ok"]:
            # should not happen: legal move generator returned an illegal point
            raise RuntimeError(f"illegal AI move {idx} for color {color}: {res['reason']}")
        board, ko = res["board"], res["ko_point"]
        passes = 0
        moves += 1
    sc = score_area(board, n)
    return {
        "black_level": black_level,
        "white_level": white_level,
        "first_black": first_black,
        "moves": moves,
        "stones": board_summary(board),
        "score": sc,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "avg_strong_ms": round(1000 * strong_time / strong_moves, 1) if strong_moves else 0.0,
    }


def main() -> int:
    games: list[tuple[str, str, int | None, str]] = [
        # Strong Lao Dan (white) vs legacy basic (black): the actual in-game matchup
        ("basic", "strong", 54, "A1 strong-W vs basic-B, black opens 3-3 star"),
        ("basic", "strong", 212, "A2 strong-W vs basic-B, black opens 4-4 star area"),
        ("basic", "strong", 55, "A3 strong-W vs basic-B, black opens 3-4 komoku"),
        ("basic", "strong", 144, "A4 strong-W vs basic-B, black opens centre"),
        # Strong as black vs basic as white (swap colours)
        ("strong", "basic", 54, "B1 strong-B vs basic-W, black opens 3-3"),
        ("strong", "basic", 144, "B2 strong-B vs basic-W, black opens centre"),
    ]
    rows = []
    for bl, wl, fb, label in games:
        r = play_game(bl, wl, fb)
        rows.append((label, r))
        sc = r["score"]
        print(
            f"{label:<52} moves={r['moves']:>3}  score B {sc['black']:>3} : W {sc['white']:>3}  "
            f"winner={sc['winner']:<5} margin={sc['margin']:>3}  time={r['elapsed_s']:>5}s  "
            f"avg strong move={r['avg_strong_ms']}ms",
            flush=True,
        )
    strong_wins = sum(1 for _, r in rows if (r["white_level"] == "strong" and r["score"]["winner"] == "white") or (r["black_level"] == "strong" and r["score"]["winner"] == "black"))
    strong_games = sum(1 for _, r in rows if r["white_level"] == "strong" or r["black_level"] == "strong")
    print(f"\nSTRONG (不争·精进) won {strong_wins}/{strong_games} benchmark games against BASIC (初学).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
