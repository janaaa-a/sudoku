"""
run_benchmarks.py

Runs the CSP solver (AC-3 + MAC) on every board in boards.py and prints a table
for the report. Each board is solved RUNS times and the times are averaged.

Columns:
    clues      number of given digits
    ms         average solve time of AC-3 + MAC (milliseconds)
    revisions  arc revisions performed by AC-3 (all runs of one solve)
    guesses    values tried by the MAC search (0 = AC-3 alone was enough)
    backtracks guesses that led to a dead end
    AC-3 only  whether propagation alone solved the board
    plain ms   time of plain backtracking + MRV with NO arc consistency
               (core/backtracking.py), for comparison

Run from the project root:

    python -m benchmarks.run_benchmarks              # print the table
    python -m benchmarks.run_benchmarks --save       # also write benchmarks/results.md
"""

from __future__ import annotations

import sys
import time

from core.backtracking import backtrack_solve, count_solutions
from core.solver import solve_with_csp
from .boards import BOARDS

RUNS = 5


def _is_valid_solution(puzzle, solution) -> bool:
    """True if `solution` is a full valid grid that keeps every given of `puzzle`."""
    if solution is None:
        return False
    digits = list(range(1, 10))
    rows_ok = all(sorted(row) == digits for row in solution)
    cols_ok = all(sorted(solution[r][c] for r in range(9)) == digits for c in range(9))
    boxes_ok = all(
        sorted(solution[br + i][bc + j] for i in range(3) for j in range(3)) == digits
        for br in (0, 3, 6) for bc in (0, 3, 6))
    givens_ok = all(puzzle[r][c] in (0, solution[r][c]) for r in range(9) for c in range(9))
    return rows_ok and cols_ok and boxes_ok and givens_ok


def benchmark_board(puzzle) -> dict:
    """Solve one board RUNS times with each solver and return the averaged numbers."""
    times, plain_times = [], []
    result = None
    for _ in range(RUNS):
        result = solve_with_csp(puzzle)
        times.append(result.time_s)
        if not _is_valid_solution(puzzle, result.grid):
            raise AssertionError("solver returned an invalid solution")

        start = time.perf_counter()
        backtrack_solve(puzzle)
        plain_times.append(time.perf_counter() - start)

    return {
        "clues": sum(1 for row in puzzle for v in row if v),
        "ms": 1000 * sum(times) / RUNS,
        "plain_ms": 1000 * sum(plain_times) / RUNS,
        "revisions": result.arc_revisions,
        "guesses": result.guesses,
        "backtracks": result.backtracks,
        "ac3_only": result.solved_by_ac3,
        "unique": count_solutions(puzzle, 2) == 1,
    }


def build_table() -> str:
    """Run every board and return the results as a Markdown table."""
    lines = [
        f"Average of {RUNS} runs per board.",
        "",
        "| Difficulty | Board | Clues | AC-3+MAC (ms) | Arc revisions | Guesses | Backtracks "
        "| AC-3 only | Plain backtracking (ms) |",
        "|---|---|---:|---:|---:|---:|---:|:---:|---:|",
    ]
    totals = {}
    warnings = []
    for level, entries in BOARDS.items():
        for name, puzzle in entries:
            row = benchmark_board(puzzle)
            if not row["unique"]:
                warnings.append(f"WARNING: '{name}' does not have exactly one solution.")
            totals.setdefault(level, []).append(row["ms"])
            lines.append(
                f"| {level} | {name} | {row['clues']} | {row['ms']:.1f} | "
                f"{row['revisions']} | {row['guesses']} | {row['backtracks']} | "
                f"{'yes' if row['ac3_only'] else 'no'} | {row['plain_ms']:.1f} |")

    lines += ["", "Average solve time per difficulty (AC-3 + MAC):", ""]
    for level, values in totals.items():
        lines.append(f"- {level}: {sum(values) / len(values):.1f} ms")
    if warnings:
        lines += [""] + warnings
    return "\n".join(lines)


if __name__ == "__main__":
    table = build_table()
    print(table)
    if "--save" in sys.argv:
        with open("benchmarks/results.md", "w", encoding="utf-8") as f:
            f.write(table + "\n")
        print("\nSaved to benchmarks/results.md")
