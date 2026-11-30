"""
board.py

Helpers for reasoning about a Sudoku grid: which cells "see" each other, which
placements clash, and whether a grid breaks the rules.

Grid format: a list of 9 rows, each a list of 9 ints, 0 = empty cell.
Cells are (row, col) pairs, 0-indexed.
"""

from __future__ import annotations

Grid = list[list[int]]

SIZE = 9
BOX = 3


def _build_peers() -> dict[tuple[int, int], frozenset]:
    """
    Precompute the peers of every cell once, when the module is imported.

    The peers of a cell are the 20 other cells that share its row, its column
    or its 3x3 box. A digit can never repeat between two peers.
    """
    table = {}
    for r in range(SIZE):
        for c in range(SIZE):
            cells = set()
            for i in range(SIZE):
                cells.add((r, i))                    # same row
                cells.add((i, c))                    # same column

            # Top-left corner of the box containing (r, c).
            box_r, box_c = (r // BOX) * BOX, (c // BOX) * BOX
            for dr in range(BOX):
                for dc in range(BOX):
                    cells.add((box_r + dr, box_c + dc))

            cells.discard((r, c))                    # a cell is not its own peer
            table[(r, c)] = frozenset(cells)
    return table


_PEERS = _build_peers()


def peers(r: int, c: int) -> frozenset:
    """
    Return the 20 cells that share a row, column or box with (r, c).

    The result is a frozenset, so it is read-only; copy it with set(...) if it
    needs to be modified.
    """
    return _PEERS[(r, c)]


def conflicts(grid: Grid, r: int, c: int, v: int) -> list[tuple[int, int]]:
    """
    Return the cells that already hold digit `v` among the peers of (r, c).

    These are exactly the cells that would clash if `v` were placed at (r, c).
    The cell (r, c) itself is never included. Returns [] for v == 0 (empty).
    The list is sorted so the result is the same every time.
    """
    if v == 0:
        return []
    return sorted(cell for cell in _PEERS[(r, c)] if grid[cell[0]][cell[1]] == v)


def is_valid_partial(grid: Grid) -> bool:
    """
    Return True if the grid has the right shape and no rule violations.

    "Partial" means empty cells are allowed: the grid only has to avoid
    repeating a digit in any row, column or box. It may still be unsolvable.
    """
    if len(grid) != SIZE or any(len(row) != SIZE for row in grid):
        return False

    for r in range(SIZE):
        for c in range(SIZE):
            v = grid[r][c]
            if not isinstance(v, int) or not 0 <= v <= 9:
                return False
            if v != 0 and conflicts(grid, r, c, v):
                return False
    return True


def copy_grid(grid: Grid) -> Grid:
    """Return an independent copy of the grid (the rows are copied too)."""
    return [row[:] for row in grid]