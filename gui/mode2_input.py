"""
mode2_input.py

Screen where the user types a Sudoku board by hand. Every digit is checked
against the row, column and box rules as it is entered, and the finished board
can be validated, hinted, and solved by the CSP solver with full replay
controls (pause, step, skip, speed slider, candidate pencil marks, and arc log).

Used through gui.app: this module provides Mode2Screen, which the App builds
when the "Mode 2" menu button is pressed.
"""

from __future__ import annotations

from collections import deque

import pygame

from core.backtracking import backtrack_solve, count_solutions
from core.board import conflicts, is_valid_partial, peers
from core.csp import arc_name, build_domains, cell_name, copy_domains
from core.solver import solve_with_csp
from .app import Screen
from .board_view import AGENT_COLOR, BoardView, GUESS_COLOR, given_mask_from
from .draw_utils import draw_aa_rounded_rect, draw_soft_shadow, get_font
from .widgets import Button, Slider, draw_text

SIZE = 9
LOG_LINES = 4

OK_COLOR = (46, 125, 50)
ERROR_COLOR = (198, 40, 40)
INFO_COLOR = (80, 80, 80)


def _empty_grid() -> list[list[int]]:
    return [[0] * SIZE for _ in range(SIZE)]


class Mode2Screen(Screen):
    """Manual board entry with live rule checking, validation, hints, and CSP solving."""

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

        self.domains = build_domains(_empty_grid())
        self.guess_stack = []
        self.log = deque(maxlen=LOG_LINES)
        self.count_removed = 0
        self.count_guesses = 0
        self.count_backtracks = 0
        self.show_cands = False

        self.status = ("Click a cell and type a digit.", INFO_COLOR)
        self.stats = ""
        self.font = get_font(app.theme.ui_font, 15)

        self.validate_btn = Button(pygame.Rect(0, 0, 10, 10), "Validate", self.validate)
        self.hint_btn = Button(pygame.Rect(0, 0, 10, 10), "Hint", self.hint)
        self.solve_btn = Button(pygame.Rect(0, 0, 10, 10), "Solve", self.solve)
        self.edit_btn = Button(pygame.Rect(0, 0, 10, 10), "Edit board", self.edit_board)
        self.pause_btn = Button(pygame.Rect(0, 0, 10, 10), "Pause", self.toggle_pause)
        self.step_btn = Button(pygame.Rect(0, 0, 10, 10), "Step", self.step_once)
        self.skip_btn = Button(pygame.Rect(0, 0, 10, 10), "Skip", self._show_solution)
        self.clear_btn = Button(pygame.Rect(0, 0, 10, 10), "Clear", self.clear)
        self.cand_btn = Button(pygame.Rect(0, 0, 10, 10), "Show candidates: off", self.toggle_candidates)
        self.back_btn = Button(pygame.Rect(0, 0, 10, 10), "Back to menu", lambda: app.go_to("menu"))
        self.speed = Slider(pygame.Rect(0, 0, 10, 10), 5, 1000, value=60, step=5)

        self.dark_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_dark_mode)
        self.fs_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_fullscreen)

        self.controls = [
            self.validate_btn, self.hint_btn, self.solve_btn, self.edit_btn,
            self.pause_btn, self.step_btn, self.skip_btn, self.clear_btn,
            self.cand_btn, self.back_btn, self.speed,
            self.dark_btn, self.fs_btn,
        ]

        self.panel_rect = pygame.Rect(0, 0, 10, 10)
        self.title_pos = (28, 16)
        self.hint_pos = (0, 0)
        self.speed_label_pos = (0, 0)
        self.status_y = 0
        self.log_y = 0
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

            y = py + 12
            self.hint_pos = (inner_x, y)
            y += 42

            btn_h = max(34, min(42, int(ph * 0.066)))
            gap = 7
            half_w = (inner_w - 8) // 2
            right_x = inner_x + half_w + 8
            right_w = inner_w - half_w - 8

            self.validate_btn.set_rect(pygame.Rect(inner_x, y, half_w, btn_h))
            self.hint_btn.set_rect(pygame.Rect(right_x, y, right_w, btn_h))
            y += btn_h + gap

            self.solve_btn.set_rect(pygame.Rect(inner_x, y, half_w, btn_h))
            self.edit_btn.set_rect(pygame.Rect(right_x, y, right_w, btn_h))
            y += btn_h + gap

            self.pause_btn.set_rect(pygame.Rect(inner_x, y, half_w, btn_h))
            self.step_btn.set_rect(pygame.Rect(right_x, y, right_w, btn_h))
            y += btn_h + gap

            self.skip_btn.set_rect(pygame.Rect(inner_x, y, half_w, btn_h))
            self.clear_btn.set_rect(pygame.Rect(right_x, y, right_w, btn_h))
            y += btn_h + gap

            self.cand_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + 12

            self.speed_label_pos = (inner_x, y)
            y += 21
            self.speed.set_rect(pygame.Rect(inner_x, y, inner_w, 24))
            y += 30

            self.status_y = y
            self.log_y = y + 54
            self.back_btn.set_rect(pygame.Rect(inner_x, py + ph - 48, inner_w, 38))
        else:
            avail_h = height - header_h - margin
            board_side = max(230, min(width - margin * 2, int(avail_h * 0.52)))
            board_x = (width - board_side) // 2
            self.board.set_rect(pygame.Rect(board_x, header_h, board_side, board_side))

            py = header_h + board_side + 12
            ph = max(210, height - py - 12)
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
            self.speed.set_rect(pygame.Rect(inner_x + col_w + 10, y + 19, col_w, 24))
            y += 44

            btn_h = 32
            t_w = (inner_w - 12) // 3
            self.validate_btn.set_rect(pygame.Rect(inner_x, y, t_w, btn_h))
            self.hint_btn.set_rect(pygame.Rect(inner_x + t_w + 6, y, t_w, btn_h))
            self.solve_btn.set_rect(pygame.Rect(inner_x + (t_w + 6) * 2, y, inner_w - (t_w + 6) * 2, btn_h))
            y += btn_h + 6

            q_w = (inner_w - 18) // 4
            self.pause_btn.set_rect(pygame.Rect(inner_x, y, q_w, btn_h))
            self.step_btn.set_rect(pygame.Rect(inner_x + q_w + 6, y, q_w, btn_h))
            self.skip_btn.set_rect(pygame.Rect(inner_x + (q_w + 6) * 2, y, q_w, btn_h))
            self.edit_btn.set_rect(pygame.Rect(inner_x + (q_w + 6) * 3, y, inner_w - (q_w + 6) * 3, btn_h))
            y += btn_h + 6

            self.cand_btn.set_rect(pygame.Rect(inner_x, y, col_w, btn_h))
            self.clear_btn.set_rect(pygame.Rect(inner_x + col_w + 10, y, inner_w - col_w - 10, btn_h))
            y += btn_h + 8

            self.status_y = y
            self.log_y = y + 36
            self.back_btn.set_rect(pygame.Rect(inner_x, py + ph - 40, inner_w, 32))

    def _set_state(self, state: str) -> None:
        self.state = state
        busy = state != "input"
        playing = state in ("replay", "paused")
        self.board.editable = not busy
        self.validate_btn.enabled = not busy
        self.hint_btn.enabled = not busy
        self.solve_btn.enabled = not busy
        self.edit_btn.enabled = busy
        self.pause_btn.enabled = playing
        self.pause_btn.label = "Resume" if state == "paused" else "Pause"
        self.step_btn.enabled = state == "paused"
        self.skip_btn.enabled = playing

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

    def _sync_candidates(self) -> None:
        if not self.show_cands:
            self.board.show_candidates(None)
            return
        if self.state == "input":
            grid = self.board.get_grid()
            if is_valid_partial(grid):
                doms = build_domains(grid)
                for r in range(SIZE):
                    for c in range(SIZE):
                        if grid[r][c] == 0:
                            used = {grid[pr][pc] for pr, pc in peers(r, c) if grid[pr][pc]}
                            doms[(r, c)] -= used
                self.domains = doms
            else:
                self.domains = build_domains(grid)
        self.board.show_candidates(self.domains)

    def _on_cell_changed(self) -> None:
        self.stats = ""
        self.log.clear()
        bad = self._refresh_conflicts()
        self._sync_candidates()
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

    def hint(self) -> None:
        """Fill one empty cell (preferring the selected cell) using backtracking."""
        ready = self._check_ready()
        if ready is None:
            return
        grid, _ = ready

        if all(v != 0 for row in grid for v in row):
            self._say("The board is already complete and valid.", OK_COLOR)
            return

        sol = backtrack_solve(grid)
        if sol is None:
            self._say("No solution exists for this board.", ERROR_COLOR)
            return

        target = None
        if self.board.selected is not None:
            sr, sc = self.board.selected
            if grid[sr][sc] == 0:
                target = (sr, sc)
        if target is None:
            for r in range(SIZE):
                for c in range(SIZE):
                    if grid[r][c] == 0:
                        target = (r, c)
                        break
                if target is not None:
                    break

        r, c = target
        self.board.set_cell(r, c, sol[r][c])
        self.board.selected = (r, c)
        self._on_cell_changed()
        self._say(f"Hint: {cell_name((r, c))} = {sol[r][c]}.", OK_COLOR)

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
        self.domains = build_domains(grid)
        self.guess_stack = []
        self.log.clear()
        self.count_removed = self.count_guesses = self.count_backtracks = 0
        self.stats = (f"Solved in {result.time_s * 1000:.1f} ms | "
                      f"{result.arc_revisions} arc revisions | "
                      f"{result.backtracks} backtracks")
        self._sync_candidates()
        self._say("The solver is placing digits...", INFO_COLOR)
        self._set_state("replay")

    def toggle_pause(self) -> None:
        if self.state == "replay":
            self._set_state("paused")
        elif self.state == "paused":
            self._set_state("replay")

    def step_once(self) -> None:
        if self.state == "paused":
            self._advance()

    def toggle_candidates(self) -> None:
        self.show_cands = not self.show_cands
        self.cand_btn.label = f"Show candidates: {'on' if self.show_cands else 'off'}"
        self._sync_candidates()

    def _advance(self) -> None:
        if self.step_index >= len(self.steps):
            self._show_solution()
            return
        step = self.steps[self.step_index]
        self.step_index += 1
        cell = step.cell

        if step.kind == "revise" and cell is not None:
            self.domains[cell].discard(step.value)
            self.count_removed += 1
            self.board.selected = cell
            self.log.append(f"{cell_name(cell)} loses {step.value}  via {arc_name(step.arc)}")
        elif step.kind == "assign" and cell is not None:
            if not self.given[cell[0]][cell[1]]:
                self.board.set_cell(*cell, step.value, color=AGENT_COLOR)
            self.board.selected = cell
            self.log.append(f"{cell_name(cell)} = {step.value}  (only value left)")
        elif step.kind == "guess" and cell is not None:
            self.guess_stack.append((cell, copy_domains(self.domains)))
            self.domains[cell] = {step.value}
            self.count_guesses += 1
            if not self.given[cell[0]][cell[1]]:
                self.board.set_cell(*cell, step.value, color=GUESS_COLOR)
            self.board.selected = cell
            self.log.append(f"GUESS {cell_name(cell)} = {step.value}")
        elif step.kind == "backtrack" and cell is not None:
            if not self.given[cell[0]][cell[1]]:
                self.board.set_cell(*cell, 0)
            if self.guess_stack and self.guess_stack[-1][0] == cell:
                self.domains = self.guess_stack.pop()[1]
                self.count_backtracks += 1
                self.log.append(f"BACKTRACK {cell_name(cell)}: guess failed")
        self._sync_candidates()

        if self.step_index >= len(self.steps):
            self._show_solution()

    def _show_solution(self) -> None:
        if self.solution is None:
            return
        for r in range(SIZE):
            for c in range(SIZE):
                if not self.given[r][c]:
                    self.board.set_cell(r, c, self.solution[r][c], color=AGENT_COLOR)
        self.board.selected = None
        self.domains = {cell: {self.solution[cell[0]][cell[1]]} for cell in self.domains}
        self._sync_candidates()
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
        self.log.clear()
        self._sync_candidates()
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
            draw_text(surface, "Backspace clears, arrow keys move.", (hx, hy + 18),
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
                draw_text(surface, line, (self.panel_rect.x + 16, y), size=13,
                          color=th.text_muted, theme=th)
                y += 17

        if not self.narrow:
            y = max(y + 6, self.log_y)
            max_y = self.back_btn.rect.top - 18
            for line in self.log:
                if y > max_y:
                    break
                draw_text(surface, line, (self.panel_rect.x + 16, y), size=12,
                          color=th.text_muted, font_path=th.mono_font, theme=th)
                y += 18
