"""
csp.py

Sudoku written as a Constraint Satisfaction Problem (CSP).

    Variables   : the 81 cells, each named by its (row, col) pair (0-indexed).
    Domains     : {1..9} for an empty cell, {v} for a cell given as v.
    Constraints : all-different on every row, column and 3x3 box. Each
                  all-different is split into binary "Xi != Xj" constraints,
                  one for every pair of cells that share a row, column or box.
    Arcs        : every DIRECTED pair (Xi, Xj) where Xj is a peer of Xi.
                  Each of the 81 cells has 20 peers, so there are
                  81 * 20 = 1620 directed arcs (810 undirected pairs).

Domains are stored as a dict {(r, c): set of digits}.
"""

from __future__ import annotations

from .board import Grid, SIZE, peers

Cell = tuple[int, int]
Arc = tuple[Cell, Cell]                 # (Xi, Xj): "is Xi consistent with Xj?"
Domains = dict[Cell, set[int]]

# All 81 variables in reading order.
CELLS: list[Cell] = [(r, c) for r in range(SIZE) for c in range(SIZE)]

# All 1620 directed arcs, built once when the module is imported.
ALL_ARCS: list[Arc] = [(xi, xj) for xi in CELLS for xj in sorted(peers(*xi))]


def cell_name(cell: Cell) -> str:
    """Report-style 1-indexed name of a cell: (0, 0) -> 'R1C1'."""
    return f"R{cell[0] + 1}C{cell[1] + 1}"


def arc_name(arc: Arc) -> str:
    """Readable text for an arc: '(R1C3, R1C1)'."""
    return f"({cell_name(arc[0])}, {cell_name(arc[1])})"


def build_domains(grid: Grid) -> Domains:
    """
    Make the initial domains for a puzzle.

    A given cell gets the single-value domain {v}; an empty cell gets {1..9}.
    (Propagating the givens to their peers is left to AC-3.)
    """
    return {
        (r, c): ({grid[r][c]} if grid[r][c] else set(range(1, 10)))
        for r in range(SIZE)
        for c in range(SIZE)
    }


def copy_domains(domains: Domains) -> Domains:
    """Independent copy of the domains (the sets are copied too)."""
    return {cell: set(values) for cell, values in domains.items()}


def arcs_into(cell: Cell, skip: Cell | None = None) -> list[Arc]:
    """
    All arcs (Xk, cell) where Xk is a peer of `cell`.

    These are the arcs that must be re-checked after D(cell) shrinks. `skip`
    leaves out one neighbour (AC-3 skips the Xj that caused the change).
    """
    return [(xk, cell) for xk in sorted(peers(*cell)) if xk != skip]


def is_solved(domains: Domains) -> bool:
    """True when every variable has exactly one value left."""
    return all(len(values) == 1 for values in domains.values())


def domains_to_grid(domains: Domains) -> Grid:
    """Grid made from the domains; a cell with more than one value shows 0."""
    grid = [[0] * SIZE for _ in range(SIZE)]
    for (r, c), values in domains.items():
        if len(values) == 1:
            grid[r][c] = next(iter(values))
    return grid
