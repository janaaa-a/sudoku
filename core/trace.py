"""
trace.py

Turns an AC-3 trace into readable text for the report and the terminal.

The main output is the ARC CONSISTENCY TREE:

    root     = the given cells
    child    = a value removed from some cell's domain because of an arc
               (Xi, Xj) whose Xj is that parent (Xj is fixed to one value)
    deeper   = a cell whose domain shrank to a single value is "assigned" and
               becomes a parent itself, since it now removes its value from
               its own peers

Example (excerpt):

    R1C1 = 7  (given)
    |-- R1C3 loses 7   [round 1, arc (R1C3, R1C1)]
    |-- R1C4 loses 7   [round 1, arc (R1C4, R1C1)]
    `-- R5C2 loses 7   [round 1, arc (R5C2, R1C1)]
        ...
    R4C5 = 8  (assigned)
    `-- ...

Run it from the project root to print the tree of a board:

    python -m core.trace                 # the sample board from the PDF
"""

from __future__ import annotations

from .ac3 import TraceStep
from .csp import Cell, arc_name, cell_name


def _children_by_parent(trace: list[TraceStep]) -> dict[Cell, list[TraceStep]]:
    """Group the removals by the cell Xj that forced them (the arc's second cell)."""
    children: dict[Cell, list[TraceStep]] = {}
    for step in trace:
        children.setdefault(step.arc[1], []).append(step)
    return children


def format_tree(grid, trace: list[TraceStep], max_lines: int | None = None) -> str:
    """
    Build the arc consistency tree as indented text.

    grid      : the puzzle (givens become the roots)
    trace     : the TraceSteps of an AC-3 run on that puzzle
    max_lines : stop after this many lines and say how many were left out
                (the full tree of a 40-clue puzzle has hundreds of lines)
    """
    children = _children_by_parent(trace)
    lines: list[str] = []
    expanded: set[Cell] = set()         # a cell is expanded once, at its first appearance

    def walk(parent: Cell, prefix: str) -> None:
        kids = children.get(parent, [])
        for i, step in enumerate(kids):
            last = i == len(kids) - 1
            branch = "`-- " if last else "|-- "
            child = step.arc[0]
            text = (f"{cell_name(child)} loses {step.removed}   "
                    f"[round {step.round_no}, arc {arc_name(step.arc)}]")
            became_fixed = len(step.domain_after) == 1
            if len(step.domain_after) == 0:
                text += "   -> domain EMPTY (inconsistent)"
            elif became_fixed:
                (value,) = step.domain_after
                text += f"   -> domain {{{value}}}: {cell_name(child)} = {value} (assigned)"
            lines.append(prefix + branch + text)
            if became_fixed and child not in expanded:
                expanded.add(child)
                walk(child, prefix + ("    " if last else "|   "))

    for r in range(9):
        for c in range(9):
            if grid[r][c]:
                lines.append(f"{cell_name((r, c))} = {grid[r][c]}  (given)")
                walk((r, c), "")

    if max_lines is not None and len(lines) > max_lines:
        left = len(lines) - max_lines
        lines = lines[:max_lines] + [f"... ({left} more lines not shown)"]
    return "\n".join(lines)


def format_rounds(trace: list[TraceStep]) -> str:
    """One line per AC-3 round: how many values were removed and how many cells got fixed."""
    removed, fixed = {}, {}
    for step in trace:
        removed[step.round_no] = removed.get(step.round_no, 0) + 1
        if len(step.domain_after) == 1:
            fixed[step.round_no] = fixed.get(step.round_no, 0) + 1
    out = []
    for n in sorted(removed):
        out.append(f"Round {n}: {removed[n]} values removed, "
                   f"{fixed.get(n, 0)} cells reduced to a single value")
    return "\n".join(out)


def format_assignments(trace: list[TraceStep]) -> str:
    """
    Compact view: the cells AC-3 fixed, in order, and the arc that fixed each.

    Each line is the removal that left a cell with one value, e.g.
        R4C5 = 8   round 2, after arc (R4C5, R4C9) removed 3
    """
    out = []
    for step in trace:
        if len(step.domain_after) == 1:
            (value,) = step.domain_after
            out.append(f"{cell_name(step.arc[0])} = {value}   round {step.round_no}, "
                       f"after arc {arc_name(step.arc)} removed {step.removed}")
    return "\n".join(out)


def format_summary(grid, solver_result) -> str:
    """Short report block: what AC-3 did and what the search had to add."""
    before = sum(1 for row in grid for v in row if v)
    after_ac3 = before + sum(1 for t in solver_result.ac3_trace if len(t.domain_after) == 1)
    lines = [
        f"Givens: {before}",
        f"AC-3: {len(solver_result.ac3_trace)} values removed, "
        f"cells fixed by AC-3 alone: {after_ac3 - before} (total {after_ac3}/81)",
        f"Solved by AC-3 alone: {'yes' if solver_result.solved_by_ac3 else 'no'}",
        f"Search: {solver_result.guesses} guesses, {solver_result.backtracks} backtracks",
        f"Total arc revisions: {solver_result.arc_revisions}",
        f"Solve time: {solver_result.time_s * 1000:.1f} ms",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    from .solver import solve_with_csp

    SAMPLE = [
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
    result = solve_with_csp(SAMPLE)
    print(format_tree(SAMPLE, result.ac3_trace, max_lines=60))
    print()
    print(format_rounds(result.ac3_trace))
    print()
    print(format_summary(SAMPLE, result))
