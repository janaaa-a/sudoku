"""Tests for core.board, core.backtracking, and core.generator."""

import pytest

from benchmarks.boards import BOARDS
from core.backtracking import (
    backtrack_solve,
    count_solutions,
    has_unique_solution,
    is_solvable,
)
from core.board import conflicts, copy_grid, is_valid_partial, peers
from core.generator import (
    DIFFICULTY_CLUES,
    count_clues,
    generate_full_grid,
    generate_puzzle,
    generate_puzzle_and_solution,
)

EMPTY = [[0] * 9 for _ in range(9)]


def _is_complete_valid(grid):
    digits = list(range(1, 10))
    return (
        grid is not None
        and len(grid) == 9
        and all(sorted(row) == digits for row in grid)
        and all(sorted(grid[r][c] for r in range(9)) == digits for c in range(9))
        and all(
            sorted(grid[br + i][bc + j] for i in range(3) for j in range(3)) == digits
            for br in (0, 3, 6)
            for bc in (0, 3, 6)
        )
    )


# ------------------------------------------------------------------ core.board


def test_board_peers_and_conflicts():
    assert len(peers(0, 0)) == 20
    assert (0, 0) not in peers(0, 0)

    grid = copy_grid(EMPTY)
    grid[0][4] = 5
    grid[2][2] = 5
    grid[8][0] = 5
    assert conflicts(grid, 0, 0, 0) == []
    assert conflicts(grid, 0, 0, 5) == [(0, 4), (2, 2), (8, 0)]


def test_is_valid_partial_rejects_bad_grids():
    assert is_valid_partial(EMPTY)
    assert not is_valid_partial([[0] * 8 for _ in range(9)])
    assert not is_valid_partial([[0] * 9 for _ in range(8)])

    bad_val = copy_grid(EMPTY)
    bad_val[0][0] = 10
    assert not is_valid_partial(bad_val)

    dup = copy_grid(EMPTY)
    dup[0][0] = 3
    dup[0][8] = 3
    assert not is_valid_partial(dup)


# ----------------------------------------------------------- core.backtracking


def test_backtrack_solve_does_not_mutate_input():
    puzzle = BOARDS["hard"][0][1]
    before = copy_grid(puzzle)
    sol = backtrack_solve(puzzle)
    assert puzzle == before
    assert _is_complete_valid(sol)
    assert all(puzzle[r][c] in (0, sol[r][c]) for r in range(9) for c in range(9))


def test_backtrack_solve_empty_and_randomized():
    sol1 = backtrack_solve(EMPTY, randomize=False)
    sol2 = backtrack_solve(EMPTY, randomize=True)
    assert _is_complete_valid(sol1)
    assert _is_complete_valid(sol2)


def test_backtrack_unsolvable_and_invalid():
    # Rule violation: two 4s in the same box
    dup = copy_grid(EMPTY)
    dup[0][0] = 4
    dup[1][1] = 4
    assert backtrack_solve(dup) is None
    assert not is_solvable(dup)
    assert count_solutions(dup, 2) == 0

    # Valid partial grid with no solution: (0,0) has no legal digits
    dead = copy_grid(EMPTY)
    for c in range(1, 9):
        dead[0][c] = c
    dead[1][0] = 9
    assert is_valid_partial(dead)
    assert backtrack_solve(dead) is None
    assert not is_solvable(dead)
    assert count_solutions(dead, 2) == 0


def test_count_solutions_and_uniqueness():
    assert count_solutions(EMPTY, limit=2) == 2
    assert not has_unique_solution(EMPTY)

    unique_puzzle = BOARDS["easy"][1][1]
    assert is_solvable(unique_puzzle)
    assert count_solutions(unique_puzzle, limit=2) == 1
    assert has_unique_solution(unique_puzzle)


# -------------------------------------------------------------- core.generator


def test_generate_full_grid():
    grid = generate_full_grid()
    assert _is_complete_valid(grid)
    assert count_clues(grid) == 81


@pytest.mark.parametrize("difficulty", ["easy", "intermediate", "medium", "hard"])
def test_generate_puzzle_and_solution(difficulty):
    puzzle, solution = generate_puzzle_and_solution(difficulty, seed=42)
    assert _is_complete_valid(solution)
    assert has_unique_solution(puzzle)
    assert backtrack_solve(puzzle) == solution
    key = "intermediate" if difficulty == "medium" else difficulty
    assert count_clues(puzzle) <= DIFFICULTY_CLUES[key] + 5


def test_generate_puzzle_seed_reproducible_and_invalid_difficulty():
    p1 = generate_puzzle("easy", seed=123)
    p2 = generate_puzzle("easy", seed=123)
    assert p1 == p2

    with pytest.raises(ValueError):
        generate_puzzle("impossible")
