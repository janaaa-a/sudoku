"""
boards.py

Fixed boards for the benchmarks, so every run (and the report) uses the same
puzzles. Each board is written as 9 strings of 9 characters, one per row:
a digit is a given and "." is an empty cell.

    easy          : 38-40 clues. AC-3 alone usually solves them.
    intermediate  : 32 clues. Most need a few guesses after AC-3.
    hard          : 26 clues from our generator, plus two well-known 17-clue
                    puzzles from Peter Norvig's essay "Solving Every Sudoku
                    Puzzle" (marked "Norvig"), which are much harder.

"PDF sample" is the board printed in the assignment. NOTE: as copied from the
project guide it has TWO solutions (they differ only in rows 1, 5, 9 of
columns 8-9), so a given in that area is probably missing. Compare it with the
PDF and fix it here; run_benchmarks.py prints a warning until it is unique. The other boards were produced by
core.generator.generate_puzzle(level, seed=n); every board here has exactly one
solution (checked with core.backtracking.count_solutions).
"""

from __future__ import annotations

Grid = list[list[int]]


def parse_board(rows) -> Grid:
    """Convert 9 row strings (or one 81-character string) to a 9x9 grid. '.' or '0' = empty."""
    text = "".join(rows if isinstance(rows, str) else "".join(rows))
    text = "".join(ch for ch in text if not ch.isspace())
    if len(text) != 81:
        raise ValueError(f"a board needs 81 cells, got {len(text)}")
    return [[0 if ch in ".0" else int(ch) for ch in text[r * 9:(r + 1) * 9]]
            for r in range(9)]


# difficulty -> list of (name, 9 row strings)
BOARD_TEXT = {
    "easy": [
        ("PDF sample", (
            "79..136..",
            "4...7.3..",
            "1..24.975",
            "5..6..2.7",
            ".7...18..",
            "8.692.5..",
            "6.1..2.53",
            "3.....4.9",
            ".24.35...",
        )),
        ("easy seed 1", (
            ".3925..4.",
            "458...912",
            "1...49..5",
            "..3..62..",
            "...7.81..",
            "...5924..",
            "...12.8.9",
            ".2.9.463.",
            "91..835.4",
        )),
        ("easy seed 2", (
            "4918.7.63",
            "72...9.8.",
            "586134.7.",
            ".5..41..7",
            "..728....",
            "..4.76...",
            "..5....98",
            "1..75..2.",
            "638....15",
        )),
    ],
    "intermediate": [
        ("intermediate seed 1", (
            ".3925..4.",
            "458...9.2",
            "....49..5",
            "..3..6...",
            "...7..1..",
            "...59.4..",
            "...12.8.9",
            ".2...463.",
            "91...35..",
        )),
        ("intermediate seed 4", (
            ".9.6.17..",
            "5...3...6",
            "4167.92.8",
            ".3..92.6.",
            "95....4..",
            ".8.4.735.",
            "..5.7....",
            "3...4....",
            ".....59..",
        )),
        ("intermediate seed 6", (
            "...4.....",
            ".7......2",
            "132...6..",
            "..1.39.2.",
            "....2.9..",
            ".2....813",
            "...5..148",
            ".652.1.7.",
            "4..9832.5",
        )),
    ],
    "hard": [
        ("hard seed 2", (
            "4.18.7.63",
            "72...9.8.",
            "..6.3....",
            ".5..41..7",
            "...2.....",
            "..4.76...",
            ".......98",
            "...75....",
            ".3.....1.",
        )),
        ("hard seed 3", (
            ".1.8.....",
            "....2..4.",
            "..9..62.1",
            ".......6.",
            ".9.24..8.",
            "...681...",
            "46..5.8..",
            "83.9....5",
            ".2......7",
        )),
        ("hard seed 1", (
            ".3.25..4.",
            "4.8......",
            "....49..5",
            "..3..6...",
            "...7..1..",
            "...59....",
            "...12.8.9",
            ".2...463.",
            ".1...35..",
        )),
        ("Norvig hard 1", (
            "4.....8.5",
            ".3.......",
            "...7.....",
            ".2.....6.",
            "....8.4..",
            "....1....",
            "...6.3.7.",
            "5..2.....",
            "1.4......",
        )),
        ("Norvig hard 2", (
            "52...6...",
            "......7.1",
            "3........",
            "...4..8..",
            "6......5.",
            ".........",
            ".418.....",
            "....3..2.",
            "..87.....",
        )),
    ],
}

# difficulty -> list of (name, grid)
BOARDS: dict[str, list[tuple[str, Grid]]] = {
    level: [(name, parse_board(rows)) for name, rows in entries]
    for level, entries in BOARD_TEXT.items()
}

# The sample board from the assignment PDF.
SAMPLE: Grid = BOARDS["easy"][0][1]
