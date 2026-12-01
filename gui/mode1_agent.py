"""
mode1_agent.py

Mode 1: the AI solves a generated puzzle while you watch.

Used through gui.app: this module provides Mode1Screen, which the App builds
when the "Mode 1" menu button is pressed.
"""

from __future__ import annotations

from collections import deque

import pygame

from core.csp import arc_name, build_domains, cell_name, copy_domains
from core.generator import generate_puzzle
from core.solver import solve_with_csp
from .app import Screen
from .board_view import AGENT_COLOR, BoardView, GUESS_COLOR, given_mask_from
from .draw_utils import draw_aa_rounded_rect, draw_soft_shadow, get_font
from .widgets import Button, Selector, Slider, draw_text

SIZE = 9

OK_COLOR = (46, 125, 50)
ERROR_COLOR = (198, 40, 40)
INFO_COLOR = (80, 80, 80)

DIFFICULTIES = ["easy", "intermediate", "hard"]
LOG_LINES = 4


class Mode1Screen(Screen):
    """Generate a puzzle, solve it with AC-3 + MAC and replay every move."""

    def __init__(self, app):
        super().__init__(app)
        self.board = BoardView(pygame.Rect(40, 80, 540, 540), editable=False)

        self.puzzle = None
        self.result = None
        self.steps = []
        self.step_index = 0
        self.accum = 0.0

        self.domains = None
        self.guess_stack = []
        self.log = deque(maxlen=LOG_LINES)
        self.count_removed = 0
        self.count_guesses = 0
        self.count_backtracks = 0

        self.state = "idle"
        self.show_cands = False
        self.status = ("Press New puzzle.", INFO_COLOR)
        self.stats = ""

        self.difficulty = Selector(pygame.Rect(0, 0, 10, 10),
                                   [d.capitalize() for d in DIFFICULTIES], index=0)
        self.new_btn = Button(pygame.Rect(0, 0, 10, 10), "New puzzle", self.new_puzzle)
        self.solve_btn = Button(pygame.Rect(0, 0, 10, 10), "Solve", self.solve)
        self.pause_btn = Button(pygame.Rect(0, 0, 10, 10), "Pause", self.toggle_pause)
        self.step_btn = Button(pygame.Rect(0, 0, 10, 10), "Step", self.step_once)
        self.skip_btn = Button(pygame.Rect(0, 0, 10, 10), "Skip animation", self.skip)
        self.cand_btn = Button(pygame.Rect(0, 0, 10, 10), "Show candidates: off", self.toggle_candidates)
        self.speed = Slider(pygame.Rect(0, 0, 10, 10), 5, 1000, value=60, step=5)
        self.back_btn = Button(pygame.Rect(0, 0, 10, 10), "Back to menu", lambda: app.go_to("menu"))

        self.dark_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_dark_mode)
        self.fs_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_fullscreen)

        self.controls = [
            self.difficulty, self.new_btn, self.solve_btn,
            self.pause_btn, self.step_btn, self.skip_btn,
            self.cand_btn, self.speed, self.back_btn,
            self.dark_btn, self.fs_btn,
        ]

        # Responsive layout positions computed by on_resize()
        self.panel_rect = pygame.Rect(0, 0, 10, 10)
        self.title_pos = (28, 18)
        self.diff_label_pos = (0, 0)
        self.speed_label_pos = (0, 0)
        self.status_y = 0
        self.log_y = 0
        self.text_w = 300
        self.narrow = False

        self.on_resize(app.width, app.height)
        self.new_puzzle()

    # ----------------------------------------------------------------- layout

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
            self.diff_label_pos = (inner_x, y)
            y += 22
            self.difficulty.set_rect(pygame.Rect(inner_x, y, inner_w, 36))
            y += 44

            btn_h = max(36, min(46, int(ph * 0.072)))
            gap = 8
            self.new_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + gap
            self.solve_btn.set_rect(pygame.Rect(inner_x, y, inner_w, btn_h))
            y += btn_h + gap

            half_w = (inner_w - 8) // 2
            self.pause_btn.set_rect(pygame.Rect(inner_x, y, half_w, btn_h))
            self.step_btn.set_rect(pygame.Rect(inner_x + half_w + 8, y, inner_w - half_w - 8, btn_h))
            y += btn_h + gap

            small_h = max(34, min(42, int(ph * 0.065)))
            self.skip_btn.set_rect(pygame.Rect(inner_x, y, inner_w, small_h))
            y += small_h + gap
            self.cand_btn.set_rect(pygame.Rect(inner_x, y, inner_w, small_h))
            y += small_h + 12

            self.speed_label_pos = (inner_x, y)
            y += 22
            self.speed.set_rect(pygame.Rect(inner_x, y, inner_w, 24))
            y += 32

            self.status_y = y
            self.log_y = y + 58
            self.back_btn.set_rect(pygame.Rect(inner_x, py + ph - 48, inner_w, 38))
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
            self.diff_label_pos = (inner_x, y)
            self.speed_label_pos = (inner_x + col_w + 10, y)
            y += 20
            self.difficulty.set_rect(pygame.Rect(inner_x, y, col_w, 32))
            self.speed.set_rect(pygame.Rect(inner_x + col_w + 10, y + 4, col_w, 24))
            y += 40

            btn_h = 34
            self.new_btn.set_rect(pygame.Rect(inner_x, y, col_w, btn_h))
            self.solve_btn.set_rect(pygame.Rect(inner_x + col_w + 10, y, col_w, btn_h))
            y += btn_h + 6

            q_w = (inner_w - 18) // 4
            self.pause_btn.set_rect(pygame.Rect(inner_x, y, q_w, btn_h))
            self.step_btn.set_rect(pygame.Rect(inner_x + q_w + 6, y, q_w, btn_h))
            self.skip_btn.set_rect(pygame.Rect(inner_x + (q_w + 6) * 2, y, q_w, btn_h))
            self.cand_btn.set_rect(pygame.Rect(inner_x + (q_w + 6) * 3, y, inner_w - (q_w + 6) * 3, btn_h))
            y += btn_h + 8

            self.status_y = y
            self.log_y = y + 36
            self.back_btn.set_rect(pygame.Rect(inner_x, py + ph - 40, inner_w, 32))

    # ------------------------------------------------------------------ state

    def _set_state(self, state: str) -> None:
        self.state = state
        playing = state in ("playing", "paused")
        self.new_btn.enabled = state != "playing"
        self.difficulty.enabled = True
        self.solve_btn.enabled = state == "idle"
        self.pause_btn.enabled = playing
        self.pause_btn.label = "Resume" if state == "paused" else "Pause"
        self.step_btn.enabled = state == "paused"
        self.skip_btn.enabled = playing

    def _say(self, text: str, color=INFO_COLOR) -> None:
        self.status = (text, color)

    # ---------------------------------------------------------------- actions

    def new_puzzle(self) -> None:
        level = DIFFICULTIES[self.difficulty.index]
        self.puzzle = generate_puzzle(level)
        self.board.set_grid(self.puzzle, given_mask=given_mask_from(self.puzzle))
        self.board.selected = None
        self.result = None
        self.steps = []
        self.step_index = 0
        self.log.clear()
        self.count_removed = self.count_guesses = self.count_backtracks = 0
        self.domains = build_domains(self.puzzle)
        self.guess_stack = []
        self.stats = ""
        self._sync_candidates()
        clues = sum(1 for row in self.puzzle for v in row if v)
        self._say(f"{level.capitalize()} puzzle with {clues} clues. Press Solve.")
        self._set_state("idle")

    def solve(self) -> None:
        self.result = solve_with_csp(self.puzzle)
        if not self.result.solved:
            self._say("The solver found no solution.", ERROR_COLOR)
            return
        self.steps = list(self.result.steps)
        self.step_index = 0
        self.accum = 0.0
        self.domains = build_domains(self.puzzle)
        self.guess_stack = []
        self._say("The solver is working...")
        self._set_state("playing")

    def toggle_pause(self) -> None:
        if self.state == "playing":
            self._set_state("paused")
        elif self.state == "paused":
            self._set_state("playing")

    def step_once(self) -> None:
        if self.state == "paused":
            self._advance()

    def skip(self) -> None:
        self._finish()

    def toggle_candidates(self) -> None:
        self.show_cands = not self.show_cands
        self.cand_btn.label = f"Show candidates: {'on' if self.show_cands else 'off'}"
        self._sync_candidates()

    def _sync_candidates(self) -> None:
        self.board.show_candidates(self.domains if self.show_cands else None)

    # --------------------------------------------------------------- playback

    def _advance(self) -> None:
        if self.step_index >= len(self.steps):
            self._finish()
            return
        step = self.steps[self.step_index]
        self.step_index += 1
        cell = step.cell

        if step.kind == "revise":
            self.domains[cell].discard(step.value)
            self.count_removed += 1
            self.board.selected = cell
            self.log.append(f"{cell_name(cell)} loses {step.value}  via {arc_name(step.arc)}")
        elif step.kind == "assign":
            self.board.set_cell(*cell, step.value, color=AGENT_COLOR)
            self.board.selected = cell
            self.log.append(f"{cell_name(cell)} = {step.value}  (only value left)")
        elif step.kind == "guess":
            self.guess_stack.append((cell, copy_domains(self.domains)))
            self.domains[cell] = {step.value}
            self.count_guesses += 1
            self.board.set_cell(*cell, step.value, color=GUESS_COLOR)
            self.board.selected = cell
            self.log.append(f"GUESS {cell_name(cell)} = {step.value}")
        elif step.kind == "backtrack":
            self.board.set_cell(*cell, 0)
            if self.guess_stack and self.guess_stack[-1][0] == cell:
                self.domains = self.guess_stack.pop()[1]
                self.count_backtracks += 1
                self.log.append(f"BACKTRACK {cell_name(cell)}: guess failed")
        self._sync_candidates()

        if self.step_index >= len(self.steps):
            self._finish()

    def _finish(self) -> None:
        if self.result is None or not self.result.solved:
            return
        grid = self.result.grid
        for r in range(SIZE):
            for c in range(SIZE):
                if not self.board.given[r][c]:
                    self.board.set_cell(r, c, grid[r][c], color=AGENT_COLOR)
        self.board.selected = None
        self.domains = {cell: {grid[cell[0]][cell[1]]} for cell in self.domains}
        self._sync_candidates()
        res = self.result
        how = "by AC-3 alone" if res.solved_by_ac3 else "with AC-3 + search"
        self.stats = (f"{res.time_s * 1000:.1f} ms | {res.arc_revisions} arc revisions | "
                      f"{res.guesses} guesses | {res.backtracks} backtracks")
        self._say(f"Solved {how}.", OK_COLOR)
        self._set_state("idle")
        self.solve_btn.enabled = False

    # ----------------------------------------------------------- pygame hooks

    def handle_event(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.go_to("menu")
            return
        self.board.handle_event(event)
        for control in self.controls:
            control.handle_event(event)

    def update(self, dt: int) -> None:
        if self.state != "playing":
            return
        self.accum += dt / 1000 * self.speed.value
        while self.accum >= 1 and self.state == "playing":
            self.accum -= 1
            self._advance()

    def _wrap(self, text: str, width: int, font) -> list[str]:
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if font.size(trial)[0] <= width:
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
        draw_text(surface, "Mode 1: watch the AI solve", self.title_pos,
                  size=title_size, color=th.text, bold=True, theme=th)
        self.board.draw(surface)

        if th.panel_shadow:
            draw_soft_shadow(surface, self.panel_rect, radius=th.panel_radius, offset=(0, 4), alpha=20)
        draw_aa_rounded_rect(
            surface, self.panel_rect, fill_color=th.panel_bg,
            radius=th.panel_radius, border_color=th.panel_border,
            border_width=th.border_width,
        )

        draw_text(surface, "Difficulty", self.diff_label_pos, size=15, color=th.text_muted, theme=th)
        for control in self.controls:
            control.draw(surface)
        draw_text(surface, f"Speed: {self.speed.value} moves/s",
                  self.speed_label_pos, size=15, color=th.text_muted, theme=th)

        font = get_font(th.ui_font, 15)
        text, color = self.status
        if color == OK_COLOR:
            status_color = th.ok_text
        elif color == ERROR_COLOR:
            status_color = th.error_text
        else:
            status_color = th.text_muted

        y = self.status_y
        for line in self._wrap(text, self.text_w, font):
            draw_text(surface, line, (self.panel_rect.x + 16, y), size=15,
                      color=status_color, bold=True, theme=th)
            y += 19
        if self.stats:
            for line in self._wrap(self.stats, self.text_w, font):
                draw_text(surface, line, (self.panel_rect.x + 16, y), size=13,
                          color=th.text_muted, theme=th)
                y += 17
        elif self.state in ("playing", "paused"):
            draw_text(
                surface,
                f"removed {self.count_removed} | guesses {self.count_guesses} | backtracks {self.count_backtracks}",
                (self.panel_rect.x + 16, y),
                size=13,
                color=th.text_muted,
                theme=th,
            )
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
