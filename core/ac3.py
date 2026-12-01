"""
ac3.py

The AC-3 arc consistency algorithm for the Sudoku CSP, with a step-by-step
trace so the run can be shown in the GUI and drawn as an "arc consistency tree"
in the report.

An arc (Xi, Xj) is consistent when every value x in D(Xi) has some value y in
D(Xj) with x != y. For Sudoku's "!=" constraint this fails only when
D(Xj) == {x}: Xj is forced to x, so x cannot also be Xi's value.

AC-3 keeps a queue of arcs. It takes one arc (Xi, Xj), revises D(Xi), and if
D(Xi) shrank it puts every arc (Xk, Xi) back in the queue (except Xk == Xj,
which cannot be affected). If some domain becomes empty the CSP has no
solution and AC-3 stops with consistent=False.

Rounds: the queue is processed in waves. The arcs queued at the start are
round 1; an arc added while handling a round-k arc belongs to round k + 1.
The round numbers are only used to lay out the trace; they do not change the
result.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from .csp import ALL_ARCS, Arc, Cell, Domains, arcs_into, copy_domains


@dataclass
class TraceStep:
    """One recorded arc revision."""
    arc: tuple                      # ((r1, c1), (r2, c2)), i.e. (Xi, Xj)
    removed: int | None             # value removed from D(Xi), None = no change
    domain_after: set[int]          # D(Xi) after the revision
    round_no: int                   # wave of the queue this arc belonged to


@dataclass
class ACResult:
    """Outcome of one AC-3 run."""
    domains: Domains                # the reduced domains (a new dict)
    consistent: bool                # False if some domain became empty
    trace: list[TraceStep] = field(default_factory=list)
    revisions: int = 0              # number of arcs revised (counter for the report)


def revise(domains: Domains, xi: Cell, xj: Cell) -> list[int]:
    """
    Make the arc (xi, xj) consistent, changing D(xi) in place.

    Returns the values that were removed from D(xi) (empty if none). With a
    "not equal" constraint a value x of D(xi) is unsupported only when
    D(xj) == {x}, so at most one value is ever removed.
    """
    dj = domains[xj]
    if len(dj) == 1:
        (y,) = dj
        if y in domains[xi]:
            domains[xi].discard(y)
            return [y]
    return []


def ac3(domains: Domains, arcs: list[Arc] | None = None,
        record_noops: bool = False) -> ACResult:
    """
    Run AC-3.

    domains      : starting domains. They are NOT modified; the reduced
                   domains come back in the result.
    arcs         : the arcs to start the queue with. None means all 1620 arcs
                   (used once at the start). After a value is assigned, pass
                   only arcs_into(that cell), which is what MAC does.
    record_noops : also record revisions that removed nothing (removed=None).
                   Off by default, since most revisions change nothing and
                   would bury the useful steps; they are still counted.
    """
    domains = copy_domains(domains)
    start = ALL_ARCS if arcs is None else arcs

    queue = deque((arc, 1) for arc in start)    # (arc, round number)
    queued = set(start)                         # arcs currently in the queue
    trace: list[TraceStep] = []
    revisions = 0

    while queue:
        (xi, xj), round_no = queue.popleft()
        queued.discard((xi, xj))
        revisions += 1

        removed = revise(domains, xi, xj)
        if removed:
            trace.append(TraceStep((xi, xj), removed[0], set(domains[xi]), round_no))
            if not domains[xi]:
                # Empty domain: no value is left for xi, so no solution.
                return ACResult(domains, False, trace, revisions)
            # D(xi) shrank: every arc (xk, xi) must be checked again.
            for arc in arcs_into(xi, skip=xj):
                if arc not in queued:
                    queued.add(arc)
                    queue.append((arc, round_no + 1))
        elif record_noops:
            trace.append(TraceStep((xi, xj), None, set(domains[xi]), round_no))

    return ACResult(domains, True, trace, revisions)
