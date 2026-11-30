"""
mode2_input.py

Screen where the user types a Sudoku board by hand. Every digit is checked
against the row, column and box rules as it is entered, and the finished board
can be validated and then solved by the CSP solver.

States:
    input   the user edits the board freely
    replay  the solver's moves are played back one by one (speed slider)
    solved  the full solution is shown; "Edit board" goes back to input

Used through gui.app: this module provides Mode2Screen, which the App builds
when the "Mode 2" menu button is pressed.
"""

from __future__ import annotations

import pygame

from core.backtracking import count_solutions
from core.board import conflicts
from core.solver import solve_with_csp
from .app import Screen
from .board_view import BoardView, AGENT_COLOR, given_mask_from
from .widgets import Button, Slider, draw_text

SIZE = 9

BOARD_RECT = pygame.Rect(40, 80, 540, 540)
PANEL_X = 620
PANEL_W = 340

OK_COLOR = (46, 125, 50)
ERROR_COLOR = (198, 40, 40)
INFO_COLOR = (80, 80, 80)


def _empty_grid() -> list[list[int]]:
    """Return a 9 x 9 grid of zeros."""
    return [[0] * SIZE for _ in range(SIZE)]


class Mode2Screen(Screen):
    """Manual board entry with live rule checking, validation and solving."""

    def __init__(self, app):
        super().__init__(app)
        self.board = BoardView(BOARD_RECT)
        self.board.set_grid(_empty_grid())

        self.state = "input"
        self.input_grid = _empty_grid()    # the user's digits, restored by "Edit board"
        self.given = [[False] * SIZE for _ in range(SIZE)]

        # Replay of the solver's moves.
        self.steps = []
        self.step_index = 0
        self.accum = 0.0                   # fractional moves carried between frames
        self.solution = None

        self.status = ("Click a cell and type a digit.", INFO_COLOR)
        self.stats = ""
        self.font = pygame.font.Font(None, 24)   # used only to measure text for wrapping

        def button(y, label, on_click, height=48):
            return Button(pygame.Rect(PANEL_X, y, PANEL_W, height), label, on_click)

        self.validate_btn = button(150, "Validate board", self.validate)
        self.solve_btn = button(206, "Solve", self.solve)
        self.skip_btn = button(262, "Skip animation", self._show_solution)
        self.edit_btn = button(318, "Edit board", self.edit_board)
        self.clear_btn = button(374, "Clear board", self.clear)
        self.back_btn = button(620, "Back to menu", lambda: app.go_to("menu"), height=44)
        self.speed = Slider(pygame.Rect(PANEL_X, 480, PANEL_W, 24), 5, 200,
                            value=40, step=5)

        self.controls = [self.validate_btn, self.solve_btn, self.skip_btn,
                         self.edit_btn, self.clear_btn, self.back_btn, self.speed]
        self._set_state("input")

    def _set_state(self, state: str) -> None:
        """Switch state and enable only the controls that make sense in it."""
        self.state = state
        busy = state != "input"
        self.board.editable = not busy
        self.validate_btn.enabled = not busy
        self.solve_btn.enabled = not busy
        self.skip_btn.enabled = state == "replay"
        self.edit_btn.enabled = busy

    def _say(self, text: str, color=INFO_COLOR) -> None:
        """Set the status message shown under the controls."""
        self.status = (text, color)

    def _find_conflicts(self, grid) -> set:
        """
        Return every cell involved in a rule violation.

        For each filled cell, ask which other cells clash with its digit.
        Both the cell and the cells it clashes with are collected.
        """
        bad = set()
        for r in range(SIZE):
            for c in range(SIZE):
                v = grid[r][c]
                if v == 0:
                    continue
                others = [cell for cell in conflicts(grid, r, c, v) if cell != (r, c)]
                if others:
                    bad.add((r, c))
                    bad.update(others)
        return bad

    def _refresh_conflicts(self) -> set:
        """Recompute the conflicts, show them in red, and return them."""
        bad = self._find_conflicts(self.board.get_grid())
        self.board.highlight_conflicts(bad)
        return bad

    def _on_cell_changed(self) -> None:
        """Called after the user edits a cell: re-check the rules and report."""
        self.stats = ""
        bad = self._refresh_conflicts()
        if bad:
            self._say(f"{len(bad)} cells break the rules (shown in red).", ERROR_COLOR)
        else:
            self._say("No rule violations so far.", INFO_COLOR)

    def _check_ready(self):
        """
        Check the board before validating or solving.

        Returns (grid, number_of_solutions up to 2), or None after showing an
        error when the board has rule violations or no solution at all.
        """
        grid = self.board.get_grid()
        if self._refresh_conflicts():
            self._say("Fix the highlighted conflicts first.", ERROR_COLOR)
            return None
        n = count_solutions(grid, 2)
        if n == 0:
            self._say("No solution exists for this board.", ERROR_COLOR)
            return None
        return grid, n

    def validate(self) -> None:
        """Report whether the board is valid, and whether its solution is unique."""
        ready = self._check_ready()
        if ready is None:
            return
        _, n = ready
        if n == 1:
            self._say("Valid: the board has exactly one solution.", OK_COLOR)
        else:
            self._say("Valid and solvable (it has more than one solution).", OK_COLOR)

    def solve(self) -> None:
        """Validate the board, run the solver, and start replaying its moves."""
        ready = self._check_ready()
        if ready is None:
            return
        grid, _ = ready

        if all(v != 0 for row in grid for v in row):
            self._say("The board is already complete and valid.", OK_COLOR)
            return

        result = solve_with_csp(grid)
        if not result.solved or result.grid is None:
            self._say("The solver could not find a solution.", ERROR_COLOR)
            return

        # Lock the user's digits so they are drawn as givens; the solver's
        # digits will be drawn in a different color on top of them.
        self.input_grid = grid
        self.given = given_mask_from(grid)
        self.board.set_grid(grid, given_mask=self.given)

        self.solution = result.grid
        self.steps = list(result.steps)
        self.step_index = 0
        self.accum = 0.0
        self.stats = (f"Solved in {result.time_s * 1000:.1f} ms | "
                      f"{result.arc_revisions} arc revisions | "
                      f"{result.backtracks} backtracks")
        self._say("The solver is placing digits...", INFO_COLOR)
        self._set_state("replay")

    def _advance(self) -> None:
        """
        Apply the next visible solver move and stop.

        Moves that change nothing on screen (arc revisions) are skipped
        immediately. "assign" and "guess" place a digit, "backtrack" removes
        one. Moves aimed at the user's own cells are ignored. When the moves
        run out, the final solution is shown.
        """
        while self.step_index < len(self.steps):
            step = self.steps[self.step_index]
            self.step_index += 1

            if step.cell is None:
                continue
            r, c = step.cell
            if self.given[r][c]:
                continue

            if step.kind in ("assign", "guess") and step.value:
                self.board.set_cell(r, c, step.value, color=AGENT_COLOR)
                return
            if step.kind == "backtrack":
                self.board.set_cell(r, c, 0)
                return

        self._show_solution()

    def _show_solution(self) -> None:
        """Fill every non-given cell from the solution and enter the solved state."""
        for r in range(SIZE):
            for c in range(SIZE):
                if not self.given[r][c]:
                    self.board.set_cell(r, c, self.solution[r][c], color=AGENT_COLOR)
        self._set_state("solved")
        self._say("Solved.", OK_COLOR)

    def edit_board(self) -> None:
        """Leave the solved/replay state and restore the user's own digits."""
        self.board.set_grid(self.input_grid)
        self._set_state("input")
        self._on_cell_changed()
        self._say("You can edit the board again.", INFO_COLOR)

    def clear(self) -> None:
        """Empty the whole board and return to the input state."""
        self.input_grid = _empty_grid()
        self.board.set_grid(self.input_grid)
        self._set_state("input")
        self.stats = ""
        self._say("Board cleared.", INFO_COLOR)

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.go_to("menu")
            return

        if self.board.handle_event(event) is not None:
            self._on_cell_changed()
        for control in self.controls:
            control.handle_event(event)

    def update(self, dt: int) -> None:
        """During replay, apply moves at the speed chosen on the slider."""
        if self.state != "replay":
            return
        self.accum += dt / 1000 * self.speed.value
        while self.accum >= 1 and self.state == "replay":
            self.accum -= 1
            self._advance()

    def _wrap(self, text: str, width: int) -> list[str]:
        """Split text into lines that fit in `width` pixels."""
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if self.font.size(trial)[0] <= width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
        return lines

    def draw(self, surface) -> None:
        draw_text(surface, "Mode 2: enter your own board", (40, 26), size=40)
        self.board.draw(surface)

        draw_text(surface, "Click a cell, then type 1-9.", (PANEL_X, 84),
                  size=24, color=INFO_COLOR)
        draw_text(surface, "Backspace clears, arrow keys move.", (PANEL_X, 110),
                  size=24, color=INFO_COLOR)

        for control in self.controls:
            control.draw(surface)
        draw_text(surface, f"Animation speed: {self.speed.value} moves/s",
                  (PANEL_X, 452), size=24, color=INFO_COLOR)

        text, color = self.status
        y = 516
        for line in self._wrap(text, PANEL_W):
            draw_text(surface, line, (PANEL_X, y), size=24, color=color)
            y += 26
        if self.stats:
            for line in self._wrap(self.stats, PANEL_W):
                draw_text(surface, line, (PANEL_X, y + 4), size=22, color=INFO_COLOR)
                y += 24