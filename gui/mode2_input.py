"""
mode2_input.py

Screen where the user types a Sudoku board by hand. Every digit is checked
against the row, column and box rules as it is entered, and the finished board
can be validated and then solved by the CSP solver.

Used through gui.app: this module provides Mode2Screen, which the App builds
when the "Mode 2" menu button is pressed.
"""

from __future__ import annotations

import pygame

from core.backtracking import count_solutions
from core.board import conflicts
from core.solver import solve_with_csp
from .app import Screen
from .board_view import AGENT_COLOR, BoardView, given_mask_from
from .draw_utils import draw_aa_rounded_rect, draw_soft_shadow, get_font
from .widgets import Button, Slider, draw_text

SIZE = 9

OK_COLOR = (46, 125, 50)
ERROR_COLOR = (198, 40, 40)
INFO_COLOR = (80, 80, 80)


def _empty_grid() -> list[list[int]]:
    return [[0] * SIZE for _ in range(SIZE)]


class Mode2Screen(Screen):
    """Manual board entry with live rule checking, validation and solving."""

    def __init__(self, app):
        super().__init__(app)
        self.board = BoardView(pygame.Rect(40, 80, 540, 540))
        self.board.set_grid(_empty_grid())

        self.state = "input"
        self.input_grid = _empty_grid()
        self.given = [[False] * SIZE for _ in range(SIZE)]

        self.steps = []
        self.step_index = 0
        self.accum = 0.0
        self.solution = None

        self.status = ("Click a cell and type a digit.", INFO_COLOR)
        self.stats = ""
        self.font = get_font(app.theme.ui_font, 15)

        self.validate_btn = Button(pygame.Rect(0, 0, 10, 10), "Validate board", self.validate)
        self.solve_btn = Button(pygame.Rect(0, 0, 10, 10), "Solve", self.solve)
        self.skip_btn = Button(pygame.Rect(0, 0, 10, 10), "Skip animation", self._show_solution)
        self.edit_btn = Button(pygame.Rect(0, 0, 10, 10), "Edit board", self.edit_board)
        self.clear_btn = Button(pygame.Rect(0, 0, 10, 10), "Clear board", self.clear)
        self.back_btn = Button(pygame.Rect(0, 0, 10, 10), "Back to menu", lambda: app.go_to("menu"))
        self.speed = Slider(pygame.Rect(0, 0, 10, 10), 5, 200, value=40, step=5)

        self.dark_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_dark_mode)
        self.fs_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_fullscreen)

        self.controls = [
            self.validate_btn, self.solve_btn, self.skip_btn,
            self.edit_btn, self.clear_btn, self.back_btn, self.speed,
            self.dark_btn, self.fs_btn,
        ]

        self.panel_rect = pygame.Rect(0, 0, 10, 10)
        self.title_pos = (28, 16)
        self.hint_pos = (0, 0)
        self.speed_label_pos = (0, 0)
        self.status_y = 0
        self.text_w = 300
        self.narrow = False

        self.on_resize(app.width, app.height)
        self._set_state("input")

    def on_resize(self, width: int, height: int) -> None:
        margin = max(20, min(36, int(width * 0.03)))
        header_h = 58
        self.title_pos = (margin, 16)

        util_w, util_h = 114, 32
        self.fs_btn.set_rect(pygame.Rect(width - margin - util_w, 16, util_w, util_h))
        self.dark_btn.set_rect(pygame.Rect(width - margin - util_w * 2 - 8, 16, util_w, util_h))

        self.narrow = width < 860 or width < height * 1.05

        if not self.narrow:
            panel_w = min(380, max(290, int(width * 0.34)))
            avail_w = width - margin * 3 - panel_w
            avail_h = height - header_h - margin
            board_side = max(270, min(avail_w, avail_h))

            total_w = board_side + margin + panel_w
            left_x = max(margin, (width - total_w) // 2)
            board_y = header_h + max(0, (avail_h - board_side) // 2)
            self.board.set_rect(pygame.Rect(left_x, board_y, board_side, board_side))

            px = left_x + board_side + margin
            py = header_h
            ph = max(540, height - header_h - margin)
            self.panel_rect = pygame.Rect(px, py, panel_w, ph)

            inner_x = px + 16
            inner_w = panel_w - 32
            self.text_w = inner_w

            y = py + 14
            self.hint_pos = (inner_x, y)
            y += 46

            btn_h = max(38, min(46, int(ph * 0.075)))
            gap = 8
            self.validate_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + gap
            self.solve_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + gap
            self.skip_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + gap
            self.edit_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + gap
            self.clear_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + 14

            self.speed_label_pos = (inner_x, y)
            y += 22
            self.speed.set_rect(pygame.Rect(inner_x, y, inner_w, 24))
            y += 34

            self.status_y = y
            self.back_btn.set_rect(pygame.Rect(inner_x, py + ph - 50, inner_w, 40))
        else:
            avail_h = height - header_h - margin
            board_side = max(230, min(width - margin * 2, int(avail_h * 0.54)))
            board_x = (width - board_side) // 2
            self.board.set_rect(pygame.Rect(board_x, header_h, board_side, board_side))

            py = header_h + board_side + 12
            ph = max(180, height - py - 12)
            px = margin
            panel_w = width - margin * 2
            self.panel_rect = pygame.Rect(px, py, panel_w, ph)

            inner_x = px + 14
            inner_w = panel_w - 28
            self.text_w = inner_w

            col_w = (inner_w - 10) // 2
            y = py + 10
            self.hint_pos = (inner_x, y)
            self.speed_label_pos = (inner_x + col_w + 10, y)
            self.speed.set_rect(pygame.Rect(inner_x + col_w + 10, y + 20, col_w, 24))
            y += 46

            btn_h = 34
            self.validate_btn.set_rect(pygame.Rect(inner_x, y, col_w, btn_h))
            self.solve_btn.set_rect(pygame.Rect(inner_x + col_w + 10, y, col_w, btn_h))
            y += btn_h + 6

            t_w = (inner_w - 12) // 3
            self.skip_btn.set_rect(pygame.Rect(inner_x, y, t_w, btn_h))
            self.edit_btn.set_rect(pygame.Rect(inner_x + t_w + 6, y, t_w, btn_h))
            self.clear_btn.set_rect(pygame.Rect(inner_x + (t_w + 6) * 2, y, inner_w - (t_w + 6) * 2, btn_h))
            y += btn_h + 8

            self.status_y = y
            self.back_btn.set_rect(pygame.Rect(inner_x, py + ph - 40, inner_w, 32))

    def _set_state(self, state: str) -> None:
        self.state = state
        busy = state != "input"
        self.board.editable = not busy
        self.validate_btn.enabled = not busy
        self.solve_btn.enabled = not busy
        self.skip_btn.enabled = state == "replay"
        self.edit_btn.enabled = busy

    def _say(self, text: str, color=INFO_COLOR) -> None:
        self.status = (text, color)

    def _find_conflicts(self, grid) -> set:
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
        bad = self._find_conflicts(self.board.get_grid())
        self.board.highlight_conflicts(bad)
        return bad

    def _on_cell_changed(self) -> None:
        self.stats = ""
        bad = self._refresh_conflicts()
        if bad:
            self._say(f"{len(bad)} cells break the rules (shown in red).", ERROR_COLOR)
        else:
            self._say("No rule violations so far.", INFO_COLOR)

    def _check_ready(self):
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
        ready = self._check_ready()
        if ready is None:
            return
        _, n = ready
        if n == 1:
            self._say("Valid: the board has exactly one solution.", OK_COLOR)
        else:
            self._say("Valid and solvable (it has more than one solution).", OK_COLOR)

    def solve(self) -> None:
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
        for r in range(SIZE):
            for c in range(SIZE):
                if not self.given[r][c]:
                    self.board.set_cell(r, c, self.solution[r][c], color=AGENT_COLOR)
        self._set_state("solved")
        self._say("Solved.", OK_COLOR)

    def edit_board(self) -> None:
        self.board.set_grid(self.input_grid)
        self._set_state("input")
        self._on_cell_changed()
        self._say("You can edit the board again.", INFO_COLOR)

    def clear(self) -> None:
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
        if self.state != "replay":
            return
        self.accum += dt / 1000 * self.speed.value
        while self.accum >= 1 and self.state == "replay":
            self.accum -= 1
            self._advance()

    def _wrap(self, text: str, width: int) -> list[str]:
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
        self.dark_btn.label = "Light mode" if self.app.is_dark_mode else "Dark mode"
        self.fs_btn.label = "Windowed" if self.app.fullscreen else "Fullscreen"

        th = self.app.theme
        title_size = 24 if self.narrow else 30
        draw_text(surface, "Mode 2: enter your own board", self.title_pos,
                  size=title_size, color=th.text, bold=True, theme=th)
        self.board.draw(surface)

        if th.panel_shadow:
            draw_soft_shadow(surface, self.panel_rect, radius=th.panel_radius, offset=(0, 4), alpha=20)
        draw_aa_rounded_rect(
            surface, self.panel_rect, fill_color=th.panel_bg,
            radius=th.panel_radius, border_color=th.panel_border,
            border_width=th.border_width,
        )

        hx, hy = self.hint_pos
        draw_text(surface, "Click a cell, then type 1-9.", (hx, hy),
                  size=14, color=th.text_muted, theme=th)
        if not self.narrow:
            draw_text(surface, "Backspace clears, arrow keys move.", (hx, hy + 19),
                      size=14, color=th.text_muted, theme=th)

        for control in self.controls:
            control.draw(surface)
        draw_text(surface, f"Speed: {self.speed.value} moves/s",
                  self.speed_label_pos, size=15, color=th.text_muted, theme=th)

        self.font = get_font(th.ui_font, 15)
        text, color = self.status
        if color == OK_COLOR:
            status_color = th.ok_text
        elif color == ERROR_COLOR:
            status_color = th.error_text
        else:
            status_color = th.text_muted

        y = self.status_y
        for line in self._wrap(text, self.text_w):
            draw_text(surface, line, (self.panel_rect.x + 16, y), size=15,
                      color=status_color, bold=True, theme=th)
            y += 19
        if self.stats:
            for line in self._wrap(self.stats, self.text_w):
                draw_text(surface, line, (self.panel_rect.x + 16, y + 2), size=13,
                          color=th.text_muted, theme=th)
                y += 17
