"""
solver.py

Solves a Sudoku as a CSP and records every move, so the run can be replayed
step by step in the GUI and written out as an arc consistency trace.

Algorithm (see section 6 of the project guide):

    1. Build the CSP: domains {1..9} for empty cells, {v} for givens.
    2. Run AC-3 over all 1620 arcs. Every time a domain shrinks to a single
       value, that cell is ASSIGNED (a "assign" step).
    3. If every cell is assigned, the puzzle is solved by propagation alone.
    4. Otherwise search with MAC (Maintaining Arc Consistency):
         - pick the unassigned cell with the smallest domain (MRV); ties go to
           the cell with the most unassigned peers (degree heuristic),
         - try each of its values in turn ("guess" step),
         - after each guess re-run AC-3, starting only from the arcs that point
           at the guessed cell,
         - if some domain empties, undo the guess ("backtrack" steps) and try
           the next value.

Result of solve_with_csp(grid): a SolveResult holding the solved grid, a flag,
the list of moves (Step objects), the time taken and the counters.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .ac3 import ACResult, ac3
from .board import Grid, SIZE, is_valid_partial, peers
from .csp import (Cell, Domains, arcs_into, build_domains, copy_domains,
                  domains_to_grid, is_solved)


@dataclass
class Step:
    """
    One recorded move.

    kind  : "assign"    a cell's domain shrank to one value, so it is fixed
            "guess"     a value tried by the search in a cell with several
            "backtrack" the digit in `cell` is removed again (a dead end)
            "revise"    an arc revision that removed `value` from D(cell)
    cell  : (row, col) the move applies to, or None
    value : the digit placed or removed, or None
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
    arc_revisions: int = 0         # arc revisions performed by AC-3
    backtracks: int = 0            # guesses that led to a dead end
    # Extra information used by the report and the benchmarks:
    guesses: int = 0               # guesses tried by the MAC search
    solved_by_ac3: bool = False    # True if propagation alone finished the puzzle
    ac3_trace: list = field(default_factory=list)   # TraceSteps of the FIRST AC-3 run


class _Run:
    """State shared by one solve: the step log, the counters, the assigned cells."""

    def __init__(self):
        self.steps: list[Step] = []
        self.revisions = 0
        self.backtracks = 0
        self.guesses = 0

    def log_ac3(self, result: ACResult, assigned: set) -> list[Cell]:
        """
        Turn an AC-3 trace into Steps and return the cells newly assigned.

        Each removal becomes a "revise" step. Right after the removal that
        leaves a cell with a single value, an "assign" step is added for it.
        """
        self.revisions += result.revisions
        newly = []
        for t in result.trace:
            cell = t.arc[0]
            self.steps.append(Step("revise", cell, t.removed, t.arc))
            if len(t.domain_after) == 1 and cell not in assigned:
                assigned.add(cell)
                newly.append(cell)
                self.steps.append(Step("assign", cell, next(iter(t.domain_after))))
        return newly


def _choose_cell(domains: Domains, assigned: set) -> Cell | None:
    """
    MRV with the degree heuristic as tie-breaker.

    Among unassigned cells take the one with the fewest values left; if several
    tie, take the one with the most unassigned peers (it constrains the most
    other cells). Returns None when every cell is assigned.
    """
    best, best_key = None, None
    for cell, values in domains.items():
        if cell in assigned:
            continue
        degree = sum(1 for p in peers(*cell) if p not in assigned)
        key = (len(values), -degree)
        if best_key is None or key < best_key:
            best, best_key = cell, key
    return best


def _search(domains: Domains, assigned: set, run: _Run) -> Domains | None:
    """
    MAC search. `domains` are already arc consistent and not all assigned.

    Returns the solved domains, or None if this branch has no solution.
    """
    cell = _choose_cell(domains, assigned)
    if cell is None:
        return domains

    # Try the values in increasing order (the choice is arbitrary).
    for value in sorted(domains[cell]):
        run.guesses += 1
        run.steps.append(Step("guess", cell, value))

        trial = copy_domains(domains)
        trial[cell] = {value}
        branch_assigned = set(assigned)
        branch_assigned.add(cell)

        result = ac3(trial, arcs_into(cell))            # MAC: only arcs into `cell`
        newly = run.log_ac3(result, branch_assigned)

        if result.consistent:
            if len(branch_assigned) == SIZE * SIZE:
                return result.domains
            solution = _search(result.domains, branch_assigned, run)
            if solution is not None:
                return solution

        # Dead end: undo the propagated assignments, then the guess itself.
        run.backtracks += 1
        for undone in reversed(newly):
            run.steps.append(Step("backtrack", undone, None))
        run.steps.append(Step("backtrack", cell, None))

    return None


def solve_with_csp(grid: Grid) -> SolveResult:
    """
    Solve `grid` with AC-3 followed by MAC search.

    The input grid is not modified. If the puzzle breaks a rule or has no
    solution, the result has solved=False and grid=None.
    """
    start = time.perf_counter()
    run = _Run()

    def finish(solved_domains, by_ac3=False, trace=()):
        return SolveResult(
            grid=domains_to_grid(solved_domains) if solved_domains else None,
            solved=solved_domains is not None,
            steps=run.steps,
            time_s=time.perf_counter() - start,
            arc_revisions=run.revisions,
            backtracks=run.backtracks,
            guesses=run.guesses,
            solved_by_ac3=by_ac3,
            ac3_trace=list(trace),
        )

    if not is_valid_partial(grid):
        return finish(None)

    domains = build_domains(grid)
    # Givens count as assigned from the start (they are single-value domains).
    assigned = {(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c]}

    first = ac3(domains)                     # all 1620 arcs
    run.log_ac3(first, assigned)
    if not first.consistent:
        return finish(None, trace=first.trace)

    if is_solved(first.domains):
        return finish(first.domains, by_ac3=True, trace=first.trace)

    solution = _search(first.domains, assigned, run)
    return finish(solution, trace=first.trace)
