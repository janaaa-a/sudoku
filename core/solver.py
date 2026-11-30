"""
solver.py

Solves a Sudoku and records every move it makes, so the solution process can
be replayed step by step.

The search is backtracking with the MRV heuristic (always fill the empty cell
with the fewest legal digits). It does not use arc consistency, so the
arc_revisions count in the result is always 0.

Result of solve_with_csp(grid): a SolveResult holding the solved grid, a flag,
the list of moves (Step objects), the time taken, and the counters.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .board import Grid, copy_grid, is_valid_partial

SIZE = 9
BOX = 3
ALL_DIGITS = 0b1111111110      # bits 1..9 set: all digits still available


@dataclass
class Step:
    """
    One recorded move.

    kind  : "assign"    a digit placed in a cell that had only one legal digit
            "guess"     a digit placed in a cell that had several legal digits
            "backtrack" the digit in `cell` is removed again (a dead end)
            "revise"    an arc revision (only recorded by arc consistency code)
    cell  : (row, col) the move applies to, or None
    value : the digit placed, or None
    arc   : ((r1, c1), (r2, c2)) for "revise" moves, otherwise None
    """
    kind: str
    cell: tuple[int, int] | None = None
    value: int | None = None
    arc: tuple | None = None


@dataclass
class SolveResult:
    """Everything the solver reports about one run."""
    grid: Grid | None              # the solved grid, or None if unsolvable
    solved: bool
    steps: list[Step] = field(default_factory=list)
    time_s: float = 0.0            # seconds spent solving
    arc_revisions: int = 0         # arc revisions performed (0 without arc consistency)
    backtracks: int = 0            # how many placed digits had to be undone


def _box_index(r: int, c: int) -> int:
    """Index 0..8 of the 3x3 box containing (r, c)."""
    return (r // BOX) * BOX + (c // BOX)


def _pick_cell(grid: Grid, rows, cols, boxes):
    """
    Pick the empty cell with the fewest legal digits (MRV).

    Returns (r, c, candidates) where candidates is the list of legal digits,
    or None when no empty cell is left. An empty candidates list means a dead end.
    """
    best = None
    best_count = 10

    for r in range(SIZE):
        for c in range(SIZE):
            if grid[r][c] != 0:
                continue
            used = rows[r] | cols[c] | boxes[_box_index(r, c)]
            legal = ALL_DIGITS & ~used
            count = legal.bit_count()
            if count < best_count:
                digits = [d for d in range(1, 10) if (legal >> d) & 1]
                best, best_count = (r, c, digits), count
                if count <= 1:
                    return best
    return best


def _search(grid: Grid, rows, cols, boxes, steps: list, stats: dict) -> bool:
    """
    Recursive backtracking that records a Step for every placement and undo.

    The grid and the row/column/box bitmasks are modified in place. Returns
    True once the grid is completely filled, False if this branch is a dead end.
    """
    pick = _pick_cell(grid, rows, cols, boxes)
    if pick is None:
        return True

    r, c, digits = pick
    kind = "assign" if len(digits) == 1 else "guess"
    b = _box_index(r, c)

    for d in digits:
        bit = 1 << d
        grid[r][c] = d
        rows[r] |= bit
        cols[c] |= bit
        boxes[b] |= bit
        steps.append(Step(kind, (r, c), d))

        if _search(grid, rows, cols, boxes, steps, stats):
            return True

        # Dead end below: undo the digit and record that it was removed.
        grid[r][c] = 0
        rows[r] &= ~bit
        cols[c] &= ~bit
        boxes[b] &= ~bit
        steps.append(Step("backtrack", (r, c)))
        stats["backtracks"] += 1

    return False


def solve_with_csp(grid: Grid) -> SolveResult:
    """
    Solve the puzzle and return a SolveResult.

    The input grid is not modified. If the grid breaks the rules or has no
    solution, the result has solved=False and grid=None.
    """
    start = time.perf_counter()

    if not is_valid_partial(grid):
        return SolveResult(None, False, [], time.perf_counter() - start)

    work = copy_grid(grid)
    rows = [0] * SIZE
    cols = [0] * SIZE
    boxes = [0] * SIZE
    for r in range(SIZE):
        for c in range(SIZE):
            if work[r][c]:
                bit = 1 << work[r][c]
                rows[r] |= bit
                cols[c] |= bit
                boxes[_box_index(r, c)] |= bit

    steps: list[Step] = []
    stats = {"backtracks": 0}
    solved = _search(work, rows, cols, boxes, steps, stats)

    return SolveResult(
        grid=work if solved else None,
        solved=solved,
        steps=steps,
        time_s=time.perf_counter() - start,
        arc_revisions=0,
        backtracks=stats["backtracks"],
    )