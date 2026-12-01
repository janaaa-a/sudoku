"""Tests for the CSP model, AC-3, the solver, the trace output and the benchmark boards."""

import pytest

from benchmarks.boards import BOARDS, SAMPLE
from core.ac3 import ac3, revise
from core.backtracking import count_solutions
from core.board import peers
from core.csp import (ALL_ARCS, CELLS, arcs_into, build_domains, cell_name,
                      copy_domains, domains_to_grid, is_solved)
from core.generator import generate_puzzle
from core.solver import solve_with_csp
from core.trace import format_assignments, format_rounds, format_tree

EMPTY = [[0] * 9 for _ in range(9)]


def is_complete_valid(grid):
    digits = list(range(1, 10))
    return (all(sorted(row) == digits for row in grid)
            and all(sorted(grid[r][c] for r in range(9)) == digits for c in range(9))
            and all(sorted(grid[br + i][bc + j] for i in range(3) for j in range(3)) == digits
                    for br in (0, 3, 6) for bc in (0, 3, 6)))


def keeps_givens(puzzle, solution):
    return all(puzzle[r][c] in (0, solution[r][c]) for r in range(9) for c in range(9))


# ----------------------------------------------------------------- CSP model

def test_csp_has_81_variables_and_1620_arcs():
    assert len(CELLS) == 81
    assert len(ALL_ARCS) == 81 * 20 == 1620
    assert len(set(ALL_ARCS)) == 1620


def test_every_cell_has_20_peers_and_arcs_are_symmetric():
    assert all(len(peers(*cell)) == 20 for cell in CELLS)
    arcs = set(ALL_ARCS)
    assert all((xj, xi) in arcs for xi, xj in arcs)


def test_build_domains_givens_and_empties():
    domains = build_domains(SAMPLE)
    assert domains[(0, 0)] == {7}
    assert domains[(0, 2)] == set(range(1, 10))


def test_arcs_into_and_cell_name():
    arcs = arcs_into((4, 4))
    assert len(arcs) == 20 and all(xj == (4, 4) for _, xj in arcs)
    assert len(arcs_into((4, 4), skip=(4, 5))) == 19
    assert cell_name((0, 0)) == "R1C1" and cell_name((8, 8)) == "R9C9"


# ----------------------------------------------------------------------- AC-3

def test_revise_removes_value_only_when_peer_is_fixed():
    domains = {(0, 0): {1, 2, 3}, (0, 1): {2}, (0, 2): {1, 2}}
    assert revise(domains, (0, 0), (0, 1)) == [2]
    assert domains[(0, 0)] == {1, 3}
    assert revise(domains, (0, 0), (0, 2)) == []        # (0,2) has two values: no support lost
    assert domains[(0, 0)] == {1, 3}


def test_ac3_does_not_modify_its_input():
    domains = build_domains(SAMPLE)
    before = copy_domains(domains)
    ac3(domains)
    assert domains == before


def test_ac3_reduces_domains_and_records_trace():
    result = ac3(build_domains(SAMPLE))
    assert result.consistent
    assert result.revisions >= len(ALL_ARCS)            # every arc is revised at least once
    assert result.trace and all(t.removed is not None for t in result.trace)
    assert all(t.round_no >= 1 for t in result.trace)
    # The last recorded domain of a cell is its final domain.
    for t in result.trace:
        assert t.removed not in result.domains[t.arc[0]]


def test_ac3_detects_inconsistency():
    # Two cells of one row are both forced to 5: a domain becomes empty.
    grid = [row[:] for row in EMPTY]
    grid[0][0] = 5
    domains = build_domains(grid)
    domains[(0, 1)] = {5}
    result = ac3(domains)
    assert not result.consistent


def test_ac3_alone_solves_an_easy_board_but_not_the_sample():
    easy = BOARDS["easy"][1][1]
    easy_result = ac3(build_domains(easy))
    assert easy_result.consistent and is_solved(easy_result.domains)
    assert is_complete_valid(domains_to_grid(easy_result.domains))

    sample_result = ac3(build_domains(SAMPLE))
    assert sample_result.consistent and not is_solved(sample_result.domains)


def test_incremental_ac3_starts_only_from_given_arcs():
    domains = build_domains(EMPTY)
    domains[(0, 0)] = {3}
    result = ac3(domains, arcs_into((0, 0)))
    assert result.consistent
    assert all(3 not in result.domains[p] for p in peers(0, 0))
    assert result.revisions < len(ALL_ARCS)


# --------------------------------------------------------------------- solver

@pytest.mark.parametrize("level", ["easy", "intermediate", "hard"])
def test_solver_solves_every_benchmark_board(level):
    for name, puzzle in BOARDS[level]:
        result = solve_with_csp(puzzle)
        assert result.solved, name
        assert is_complete_valid(result.grid), name
        assert keeps_givens(puzzle, result.grid), name


def test_solver_does_not_modify_input():
    puzzle = [row[:] for row in SAMPLE]
    solve_with_csp(puzzle)
    assert puzzle == SAMPLE


def test_solver_on_generated_puzzles():
    for level in ("easy", "intermediate", "hard"):
        for seed in range(10):
            puzzle = generate_puzzle(level, seed=seed)
            result = solve_with_csp(puzzle)
            assert result.solved and is_complete_valid(result.grid)
            assert keeps_givens(puzzle, result.grid)


def test_solver_empty_board():
    result = solve_with_csp(EMPTY)
    assert result.solved and is_complete_valid(result.grid)


def test_solver_rejects_rule_violations():
    grid = [row[:] for row in EMPTY]
    grid[0][0] = grid[0][1] = 5                          # same digit twice in a row
    result = solve_with_csp(grid)
    assert not result.solved and result.grid is None


def test_solver_rejects_unsolvable_board():
    grid = [row[:] for row in EMPTY]
    grid[0] = [1, 2, 3, 4, 5, 6, 7, 8, 0]
    grid[1][8] = 9                                       # cell (0,8) needs 9, but column 9 has it
    result = solve_with_csp(grid)
    assert not result.solved and result.grid is None


def test_solver_counters_are_consistent():
    easy = solve_with_csp(BOARDS["easy"][1][1])
    assert easy.solved_by_ac3 and easy.guesses == 0 and easy.backtracks == 0
    assert easy.arc_revisions >= len(ALL_ARCS)

    hard = solve_with_csp(BOARDS["hard"][1][1])
    assert not hard.solved_by_ac3
    assert hard.guesses > 0 and hard.backtracks <= hard.guesses
    assert sum(1 for s in hard.steps if s.kind == "guess") == hard.guesses


def test_steps_replay_to_the_solution():
    """Replaying assign / guess / backtrack steps on the puzzle must give the solution.

    This is exactly what the GUI does, so it protects the animation logic.
    """
    for level in ("easy", "intermediate", "hard"):
        for name, puzzle in BOARDS[level]:
            result = solve_with_csp(puzzle)
            grid = [row[:] for row in puzzle]
            for step in result.steps:
                if step.kind in ("assign", "guess"):
                    r, c = step.cell
                    assert puzzle[r][c] == 0, f"{name}: step changes a given"
                    grid[r][c] = step.value
                elif step.kind == "backtrack":
                    r, c = step.cell
                    grid[r][c] = 0
                else:
                    assert step.kind == "revise" and step.arc is not None
            assert grid == result.grid, name


# ---------------------------------------------------------------------- trace

def test_trace_text_output():
    result = solve_with_csp(SAMPLE)
    tree = format_tree(SAMPLE, result.ac3_trace)
    assert "R1C1 = 7  (given)" in tree
    assert "loses" in tree and "(assigned)" in tree
    assert tree.count("loses") == len(result.ac3_trace)   # every removal appears exactly once

    rounds = format_rounds(result.ac3_trace)
    assert rounds.startswith("Round 1:")
    assert len(format_assignments(result.ac3_trace).splitlines()) > 0

    short = format_tree(SAMPLE, result.ac3_trace, max_lines=10)
    assert len(short.splitlines()) == 11 and "more lines not shown" in short


# --------------------------------------------------------------------- boards

def test_benchmark_boards_have_a_solution():
    for entries in BOARDS.values():
        for name, puzzle in entries:
            assert count_solutions(puzzle, 2) >= 1, name


def test_generated_benchmark_boards_are_unique():
    for entries in BOARDS.values():
        for name, puzzle in entries:
            if name == "PDF sample":
                continue
            assert count_solutions(puzzle, 2) == 1, name


@pytest.mark.xfail(reason="The sample copied from the guide has 2 solutions; "
                          "compare it with the PDF and fix benchmarks/boards.py")
def test_pdf_sample_is_unique():
    assert count_solutions(SAMPLE, 2) == 1
