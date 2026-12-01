# Sudoku CSP Solver

A Sudoku solver and interactive desktop application built with Python and `pygame-ce`, modeling Sudoku as a Constraint Satisfaction Problem (CSP) solved with **AC-3 arc consistency** and **Maintaining Arc Consistency (MAC)** search, alongside **backtracking** for puzzle validation and generation.

---

## Features

- **Mode 1 — Watch the AI Solve:**
  - Generates guaranteed-solvable puzzles (`Easy`, `Intermediate`, `Hard`) with unique solutions.
  - Replays the CSP solver step-by-step (`revise`, `assign`, `guess`, `backtrack`) with pause, single-step, skip, speed slider, and live arc-revision log.
  - Optional **Show candidates** toggle displays live cell domains as pencil marks.
- **Mode 2 — Enter Your Own Board (Interactive):**
  - Click cells or navigate with arrow keys, type `1–9`, and clear with `0` / `Backspace` / `Delete`.
  - **Live conflict highlighting** immediately flags row, column, and 3×3 box rule violations.
  - **Validate board** checks solvability and solution uniqueness using backtracking before solving with the CSP solver.
- **Responsive & Accessible GUI:**
  - Resizable window (`640×560` minimum) that adapts between wide side-by-side and narrow stacked layouts.
  - **Fullscreen toggle** (`F11` or the **Fullscreen** button).
  - **Light / Dark mode toggle** (Daylight Studio & Midnight Focus themes) with anti-aliased rendering, High-DPI support, and secondary visual cues for guesses and conflicts.

---

## Installation

Requires **Python 3.10+**.

```bash
pip install -r requirements.txt
```

(`requirements.txt` installs `pygame-ce`.)

---

## Running

Start the GUI application from the project root:

```bash
python main.py
```

### Other Commands

- **Run the test suite:**
  ```bash
  python -m pytest -v
  ```
- **Run benchmarks** (and optionally update `benchmarks/results.md`):
  ```bash
  python -m benchmarks.run_benchmarks
  python -m benchmarks.run_benchmarks --save
  ```
- **Print an AC-3 arc consistency tree in the terminal:**
  ```bash
  python -m core.trace
  ```

---

## Project Structure

```text
sudoku/
├── main.py                  # Application entry point
├── requirements.txt         # Runtime dependencies (pygame-ce)
├── core/
│   ├── board.py             # Peers, conflict checks, partial grid validation
│   ├── csp.py               # Variables, domains, and 1620 directed arcs
│   ├── ac3.py               # AC-3 arc consistency + trace recording
│   ├── solver.py            # AC-3 + MAC search solver
│   ├── trace.py             # Formats AC-3 traces as arc consistency trees
│   ├── backtracking.py      # Bitmask + MRV backtracking solver & solution counter
│   └── generator.py         # Random unique-solution puzzle generator
├── gui/
│   ├── app.py               # Window, high-DPI setup, screen switching, fullscreen
│   ├── theme.py             # Daylight Studio (light) & Midnight Focus (dark) themes
│   ├── draw_utils.py        # Anti-aliased primitives and font caching
│   ├── widgets.py           # Button, Selector, Slider, and text helpers
│   ├── board_view.py        # 9×9 board widget with input, highlights & pencil marks
│   ├── mode1_agent.py       # Mode 1 screen (AI solver replay & arc log)
│   ├── mode2_input.py       # Mode 2 screen (manual entry, validation & solve)
│   ├── preview.py           # Theme preview & option screenshot helper
│   └── fonts/               # Bundled open-licensed fonts
├── benchmarks/
│   ├── boards.py            # Easy, intermediate, and hard benchmark boards
│   ├── run_benchmarks.py    # Benchmark runner
│   └── results.md           # Recorded benchmark table
├── tests/
│   ├── test_core.py         # CSP, AC-3, solver, trace, and benchmark tests
│   ├── test_backtracking.py # Board, backtracking, and generator tests
│   └── test_gui.py          # Headless GUI, resize, dark-mode, and fullscreen tests
└── report/
    ├── arc_trees/           # Generated AC-3 tree outputs
    └── screenshots/         # Mode 1 screenshots
```
