"""
generator.py
------------
Random Sudoku puzzle generation.

Public functions
----------------
generate_puzzle(difficulty, seed=None)
    Return a new puzzle (a grid with some cells blanked out).
generate_puzzle_and_solution(difficulty, seed=None)
    Return (puzzle, solution) so the finished grid is available too.
generate_full_grid()
    Return a random, completely filled, valid grid.
count_clues(grid)
    Return how many cells of a grid are filled in.

How a puzzle is generated
-------------------------
    1. Build a random complete grid. Backtracking on an empty grid with the
       digit order shuffled produces a different valid grid every time.
    2. "Dig holes": visit the cells in random order and try blanking each one.
       After blanking a cell, count the puzzle's solutions. If the puzzle still
       has exactly one solution, the cell stays blank. If blanking it created a
       second solution, the digit is put back.
    3. Stop as soon as the number of remaining filled cells ("clues") reaches
       the target for the requested difficulty.

Because every blanked cell is checked, the finished puzzle always has exactly
one solution, and therefore is always solvable.

Difficulty is controlled by the number of clues. Fewer clues usually means a
harder puzzle, but clue count is only an approximation of difficulty: two
puzzles with the same number of clues can feel quite different to solve.

Grid format: a list of 9 rows, each a list of 9 ints. 0 means an empty cell.
"""

from __future__ import annotations

import random

# Works both when this file is imported as part of a package (relative import)
# and when it is run directly next to backtracking.py (plain import).
try:
    from .backtracking import backtrack_solve, count_solutions
except ImportError:
    from backtracking import backtrack_solve, count_solutions

Grid = list[list[int]]

SIZE = 9

# Target number of filled cells for each difficulty level.
DIFFICULTY_CLUES = {
    "easy": 40,
    "intermediate": 32,
    "hard": 26,
}

# Alternative spellings accepted for a difficulty name.
_ALIASES = {"medium": "intermediate"}

# Digging holes in a random order sometimes gets stuck above the target
# (every remaining clue is needed for uniqueness). In that case the whole
# process is repeated with a new random grid, up to this many times.
MAX_ATTEMPTS = 20


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #

def _empty_grid() -> Grid:
    """Return a 9 x 9 grid where every cell is 0 (empty)."""
    return [[0] * SIZE for _ in range(SIZE)]


def _clue_target(difficulty: str) -> int:
    """
    Convert a difficulty name into the target number of clues.

    The name is case-insensitive and surrounding spaces are ignored.
    Raises ValueError for an unknown name so a typo fails loudly instead of
    silently producing the wrong kind of puzzle.
    """
    key = str(difficulty).strip().lower()
    key = _ALIASES.get(key, key)
    if key not in DIFFICULTY_CLUES:
        valid = ", ".join(DIFFICULTY_CLUES)
        raise ValueError(f"unknown difficulty {difficulty!r}; choose one of: {valid}")
    return DIFFICULTY_CLUES[key]


def count_clues(grid: Grid) -> int:
    """Return the number of filled (non-zero) cells in the grid."""
    return sum(1 for row in grid for v in row if v != 0)


def generate_full_grid() -> Grid:
    """
    Return a random, completely filled, valid Sudoku grid.

    Solving an empty grid with randomize=True tries the digits of each cell in
    a random order, so the solver "invents" a different solution each call.
    An empty grid always has solutions, so the result is never None.
    """
    return backtrack_solve(_empty_grid(), randomize=True)


def _dig_holes(solution: Grid, target_clues: int) -> Grid:
    """
    Blank out cells of a full grid while keeping the solution unique.

    `solution` is not modified; a puzzle copy is returned.

    The cells are visited in a random order (so the blanks are spread randomly).
    For each cell:
        - remember its digit and blank it,
        - count the puzzle's solutions, stopping at 2 (we only need to know
          whether there is exactly one),
        - if the count is not exactly 1, blanking this cell made the puzzle
          ambiguous, so the digit is restored.

    Stops early once the number of clues drops to `target_clues`. If every cell
    has been tried and the target was not reached, the puzzle simply keeps the
    extra clues that were needed for uniqueness.
    """
    puzzle = [row[:] for row in solution]

    cells = [(r, c) for r in range(SIZE) for c in range(SIZE)]
    random.shuffle(cells)

    clues = SIZE * SIZE
    for r, c in cells:
        if clues <= target_clues:
            break

        digit = puzzle[r][c]
        puzzle[r][c] = 0

        if count_solutions(puzzle, limit=2) == 1:
            clues -= 1                   # still unique: keep the cell blank
        else:
            puzzle[r][c] = digit         # became ambiguous: put the digit back

    return puzzle


# --------------------------------------------------------------------------- #
# Public functions
# --------------------------------------------------------------------------- #

def generate_puzzle_and_solution(difficulty: str, seed: int | None = None):
    """
    Generate a puzzle of the given difficulty together with its solution.

    difficulty : "easy", "intermediate" or "hard" (case-insensitive;
                 "medium" is accepted as another name for "intermediate").
    seed       : optional integer. When given, Python's global random generator
                 is seeded with it, so the same seed gives the same puzzle.
                 Leave it as None for a different puzzle every time.

    Returns (puzzle, solution), both 9 x 9 grids. The puzzle has exactly one
    solution, and that solution is the returned `solution` grid.

    Raises ValueError if the difficulty name is not recognised.
    """
    target = _clue_target(difficulty)

    if seed is not None:
        random.seed(seed)

    best_puzzle = None
    best_solution = None

    for _ in range(MAX_ATTEMPTS):
        solution = generate_full_grid()
        puzzle = _dig_holes(solution, target)

        # Keep the attempt with the fewest clues seen so far.
        if best_puzzle is None or count_clues(puzzle) < count_clues(best_puzzle):
            best_puzzle, best_solution = puzzle, solution

        if count_clues(best_puzzle) <= target:
            break                        # target reached: no need to retry

    return best_puzzle, best_solution


def generate_puzzle(difficulty: str, seed: int | None = None) -> Grid:
    """
    Generate a puzzle of the given difficulty and return just the puzzle grid.

    See generate_puzzle_and_solution for the meaning of the arguments.
    """
    puzzle, _ = generate_puzzle_and_solution(difficulty, seed)
    return puzzle


# --------------------------------------------------------------------------- #
# Demo
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import time

    for level in DIFFICULTY_CLUES:
        start = time.perf_counter()
        grid = generate_puzzle(level)
        elapsed = time.perf_counter() - start

        print(f"{level}: {count_clues(grid)} clues, "
              f"unique solution: {count_solutions(grid) == 1}, "
              f"generated in {elapsed * 1000:.0f} ms")
        for row in grid:
            print(" ".join(str(v) if v else "." for v in row))
        print()