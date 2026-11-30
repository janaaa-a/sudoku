"""
backtracking.py
---------------
Sudoku solving with backtracking search.

Public functions
----------------
backtrack_solve(grid, randomize=False)
    Solve a puzzle and return the completed grid (or None if unsolvable).
is_solvable(grid)
    True if the puzzle has at least one solution.
count_solutions(grid, limit=2)
    Count how many solutions the puzzle has, stopping at `limit`.
has_unique_solution(grid)
    True if the puzzle has exactly one solution.

The idea behind backtracking
----------------------------
Backtracking is a depth-first search over partial grids:

    1. Pick an empty cell.
    2. Try each digit that does not clash with its row, column or 3x3 box.
    3. Place the digit and recurse to fill the next empty cell.
    4. If the recursion fails (some later cell had no legal digit), remove
       the digit again ("backtrack") and try the next one.
    5. If every digit fails, report failure to the caller, which then backtracks
       one level further up.

Two techniques make it fast without changing that idea:

    * MRV (minimum remaining values): instead of taking the first empty cell,
      always take the empty cell with the FEWEST legal digits. Cells with one
      legal digit are filled immediately, and a cell with zero legal digits
      exposes a dead end right away, so wrong branches are cut off early.

    * Bitmasks: the digits already used in each row, column and box are stored
      as integers. Bit d of the integer is 1 when digit d is already used.
      For example, a row containing 1, 3 and 9 is stored as
      0b1000001010  (bits 1, 3 and 9 set). "Which digits are still legal in
      this cell?" then becomes a few bitwise operations instead of a loop.

Grid format: a list of 9 rows, each a list of 9 ints. 0 means an empty cell.
"""

from __future__ import annotations

import random

Grid = list[list[int]]

SIZE = 9          # the grid is 9 x 9
BOX = 3           # each box is 3 x 3

# A mask with bits 1..9 set (bit 0 is unused because there is no digit 0):
#   0b1111111110
# Used to turn "digits already used" into "digits still available".
ALL_DIGITS = 0b1111111110


# --------------------------------------------------------------------------- #
# Internal helpers
# --------------------------------------------------------------------------- #

def _box_index(r: int, c: int) -> int:
    """
    Return which 3x3 box (numbered 0..8, left to right, top to bottom)
    contains the cell at row r, column c.

        box 0 | box 1 | box 2
        box 3 | box 4 | box 5
        box 6 | box 7 | box 8

    Integer division by 3 maps rows/columns 0-2 -> 0, 3-5 -> 1, 6-8 -> 2,
    so (r // 3) is the box row and (c // 3) is the box column.
    """
    return (r // BOX) * BOX + (c // BOX)


def _init_masks(grid: Grid):
    """
    Read the digits already on the grid and build three lists of bitmasks:
    rows[r], cols[c] and boxes[b]. Bit d is set in rows[r] when digit d is
    already somewhere in row r (and likewise for columns and boxes).

    Returns the tuple (rows, cols, boxes), or None when the grid is invalid:
        - it is not 9 x 9,
        - it contains a value that is not an integer from 0 to 9, or
        - the same digit appears twice in one row, column or box.
    An invalid grid can never be completed, so callers treat None as
    "no solution".
    """
    if len(grid) != SIZE or any(len(row) != SIZE for row in grid):
        return None

    rows = [0] * SIZE
    cols = [0] * SIZE
    boxes = [0] * SIZE

    for r in range(SIZE):
        for c in range(SIZE):
            v = grid[r][c]
            if not isinstance(v, int) or not 0 <= v <= 9:
                return None
            if v == 0:
                continue                      # empty cell: nothing to record

            bit = 1 << v                      # e.g. digit 5 -> 0b100000
            b = _box_index(r, c)

            # If the digit's bit is already set in the row, column or box,
            # the same digit has been placed twice.
            if rows[r] & bit or cols[c] & bit or boxes[b] & bit:
                return None

            rows[r] |= bit                    # set the bit (mark digit as used)
            cols[c] |= bit
            boxes[b] |= bit

    return rows, cols, boxes


def _pick_cell(grid: Grid, rows, cols, boxes):
    """
    Choose the next cell to fill using the MRV rule (fewest legal digits).

    For every empty cell:
        used  = rows[r] | cols[c] | boxes[box]     digits blocked by any unit
        legal = ALL_DIGITS & ~used                 digits that are still allowed
        count = number of bits set in `legal`

    Returns (r, c, legal_mask) for the empty cell with the smallest count,
    or None if there are no empty cells (the grid is complete).

    If the returned legal_mask is 0, that cell has no legal digit at all, which
    means the current partial grid is a dead end.
    """
    best = None
    best_count = 10                           # larger than any real count (max 9)

    for r in range(SIZE):
        for c in range(SIZE):
            if grid[r][c] != 0:
                continue

            used = rows[r] | cols[c] | boxes[_box_index(r, c)]
            legal = ALL_DIGITS & ~used        # '~' flips bits, '&' keeps bits 1..9
            count = legal.bit_count()         # how many digits are possible

            if count < best_count:
                best, best_count = (r, c, legal), count
                if count <= 1:
                    # Nothing can beat 0 (dead end) or 1 (forced move), so
                    # stop scanning.
                    return best
    return best


def _search(grid: Grid, rows, cols, boxes, limit: int, randomize: bool,
            found: list[Grid]) -> bool:
    """
    The recursive backtracking step.

    `grid`, `rows`, `cols` and `boxes` describe the current partial grid and
    are modified in place while searching (and restored when backtracking).
    Every complete grid reached is appended to `found` as an independent copy.

    Return value:
        True   the search should stop, because `limit` solutions are collected.
        False  this branch is exhausted; the caller should try something else.
    """
    pick = _pick_cell(grid, rows, cols, boxes)

    # No empty cell left: the grid is completely and validly filled.
    if pick is None:
        found.append([row[:] for row in grid])    # store a copy, not the live grid
        return len(found) >= limit

    r, c, legal = pick

    # Turn the bitmask into a list of candidate digits, e.g. 0b1010100 -> [2, 4, 6].
    # `(legal >> d) & 1` shifts bit d to the lowest position and tests it.
    digits = [d for d in range(1, 10) if (legal >> d) & 1]

    # Shuffling the candidates makes the search pick different digits each run,
    # which yields a different solution each time on a mostly empty grid.
    if randomize:
        random.shuffle(digits)

    b = _box_index(r, c)
    for d in digits:
        bit = 1 << d

        # Place the digit and record it in the three masks.
        grid[r][c] = d
        rows[r] |= bit
        cols[c] |= bit
        boxes[b] |= bit

        if _search(grid, rows, cols, boxes, limit, randomize, found):
            return True                           # enough solutions: unwind

        # The recursion below failed, so undo the placement. `&= ~bit` clears
        # just this digit's bit and leaves the others untouched.
        grid[r][c] = 0
        rows[r] &= ~bit
        cols[c] &= ~bit
        boxes[b] &= ~bit

    # Every candidate digit failed (or there were none): this branch is a dead end.
    return False


def _run(grid: Grid, limit: int, randomize: bool) -> list[Grid]:
    """
    Shared entry point for the public functions.

    Validates the grid, makes a private copy to work on (so the caller's grid is
    never modified), runs the search and returns a list with up to `limit`
    complete solutions. The list is empty when there is no solution.
    """
    masks = _init_masks(grid)
    if masks is None:
        return []

    rows, cols, boxes = masks
    work = [row[:] for row in grid]
    found: list[Grid] = []
    _search(work, rows, cols, boxes, limit, randomize, found)
    return found


# --------------------------------------------------------------------------- #
# Public functions
# --------------------------------------------------------------------------- #

def backtrack_solve(grid: Grid, randomize: bool = False) -> Grid | None:
    """
    Solve the puzzle and return the completed grid, or None if it has no solution.

    The input grid is left unchanged; a new grid is returned.

    With randomize=True the candidate digits of each cell are tried in random
    order. Called on an empty grid, this produces a different valid, fully
    filled grid on every call.
    """
    solutions = _run(grid, limit=1, randomize=randomize)
    return solutions[0] if solutions else None


def is_solvable(grid: Grid) -> bool:
    """
    Return True if at least one complete solution exists.

    Returns False for puzzles that break the rules from the start (for example
    two 5s in one row) and for puzzles that look fine but lead to a dead end.
    """
    return len(_run(grid, limit=1, randomize=False)) == 1


def count_solutions(grid: Grid, limit: int = 2) -> int:
    """
    Count the solutions of the puzzle, but stop as soon as `limit` are found.

    Stopping early matters: an almost-empty grid has billions of solutions, and
    usually all that is needed is "none, exactly one, or more than one".

        count_solutions(grid, 2) == 0   no solution
        count_solutions(grid, 2) == 1   exactly one solution
        count_solutions(grid, 2) == 2   two or more solutions
    """
    return len(_run(grid, limit=limit, randomize=False))


def has_unique_solution(grid: Grid) -> bool:
    """Return True if the puzzle has exactly one solution."""
    return count_solutions(grid, limit=2) == 1


# --------------------------------------------------------------------------- #
# Demo
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import time

    # Example puzzle: 0 marks an empty cell.
    example = [
        [7, 9, 0, 0, 1, 3, 6, 0, 0],
        [4, 0, 0, 0, 7, 0, 3, 0, 0],
        [1, 0, 0, 2, 4, 0, 9, 7, 5],
        [5, 0, 0, 6, 0, 0, 2, 0, 7],
        [0, 7, 0, 0, 0, 1, 8, 0, 0],
        [8, 0, 6, 9, 2, 0, 5, 0, 0],
        [6, 0, 1, 0, 0, 2, 0, 5, 3],
        [3, 0, 0, 0, 0, 0, 4, 0, 9],
        [0, 2, 4, 0, 3, 5, 0, 0, 0],
    ]

    start = time.perf_counter()
    solution = backtrack_solve(example)
    elapsed = time.perf_counter() - start

    print(f"solvable: {is_solvable(example)}  |  "
          f"solutions found (limit 2): {count_solutions(example)}  |  "
          f"solved in {elapsed * 1000:.2f} ms")
    if solution:
        for row in solution:
            print(" ".join(str(v) for v in row))