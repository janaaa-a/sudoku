"""
board_view.py

A pygame widget that draws a 9x9 Sudoku board and handles mouse and keyboard
input for it.

Grid format: 9 rows of 9 ints, 0 = empty cell. Cells are (row, col), 0-indexed.
"""

from __future__ import annotations

import pygame

from .draw_utils import draw_aa_rounded_rect, draw_soft_shadow, get_font
from .theme import Theme
from .widgets import get_active_theme

Grid = list[list[int]]

SIZE = 9
BOX = 3

BG_COLOR = (255, 255, 255)
LINE_COLOR = (150, 150, 150)
BOX_LINE_COLOR = (30, 30, 30)
PEER_COLOR = (235, 240, 250)
SELECT_COLOR = (187, 222, 251)
CONFLICT_COLOR = (255, 205, 210)
GIVEN_COLOR = (20, 20, 20)
USER_COLOR = (25, 118, 210)
AGENT_COLOR = (46, 125, 50)
GUESS_COLOR = (230, 126, 34)
CANDIDATE_COLOR = (120, 120, 120)

_DIGIT_KEYS = {}
for _d in range(1, 10):
    _DIGIT_KEYS[getattr(pygame, f"K_{_d}")] = _d
    _DIGIT_KEYS[getattr(pygame, f"K_KP{_d}")] = _d
_CLEAR_KEYS = {pygame.K_0, pygame.K_KP0, pygame.K_BACKSPACE, pygame.K_DELETE}
_MOVE_KEYS = {
    pygame.K_UP: (-1, 0),
    pygame.K_DOWN: (1, 0),
    pygame.K_LEFT: (0, -1),
    pygame.K_RIGHT: (0, 1),
}


def given_mask_from(grid: Grid) -> list[list[bool]]:
    """Return a mask that is True for every filled cell of `grid`."""
    return [[v != 0 for v in row] for row in grid]


def _same_unit(r1: int, c1: int, r2: int, c2: int) -> bool:
    """True if two cells share a row, a column or a 3x3 box."""
    return (
        r1 == r2
        or c1 == c2
        or (r1 // BOX == r2 // BOX and c1 // BOX == c2 // BOX)
    )


class BoardView:
    """Draws the board inside `rect` and turns clicks and key presses into edits."""

    def __init__(self, rect: pygame.Rect, editable: bool = True, theme: Theme | None = None):
        pygame.font.init()
        self.editable = editable
        self.theme = theme

        self.grid: Grid = [[0] * SIZE for _ in range(SIZE)]
        self.given = [[False] * SIZE for _ in range(SIZE)]
        self.cell_colors: dict[tuple[int, int], tuple] = {}
        self.cell_roles: dict[tuple[int, int], str] = {}
        self.conflicts: set[tuple[int, int]] = set()
        self.candidates = None
        self.selected = None

        self.set_rect(rect)

    def set_rect(self, rect: pygame.Rect) -> None:
        """Update the bounding rectangle and recompute cell size and origin."""
        self.rect = pygame.Rect(rect)
        self.cell = max(18, min(self.rect.width, self.rect.height) // SIZE)
        side = self.cell * SIZE
        self.left = self.rect.x + (self.rect.width - side) // 2
        self.top = self.rect.y + (self.rect.height - side) // 2

    def set_grid(self, grid: Grid, given_mask=None) -> None:
        """
        Replace the board contents with a copy of `grid`.

        given_mask marks cells that are part of the puzzle: they are drawn in
        the given color and cannot be edited. Without a mask no cell is locked.
        """
        self.grid = [row[:] for row in grid]
        if given_mask is None:
            self.given = [[False] * SIZE for _ in range(SIZE)]
        else:
            self.given = [[bool(v) for v in row] for row in given_mask]
        self.cell_colors = {}
        self.cell_roles = {}
        self.conflicts = set()
        self.candidates = None

    def get_grid(self) -> Grid:
        """Return a copy of the grid as currently shown."""
        return [row[:] for row in self.grid]

    def set_cell(self, r: int, c: int, value: int, color=None) -> None:
        """
        Put `value` in cell (r, c); 0 empties it.

        `color` overrides the digit color (e.g. AGENT_COLOR or GUESS_COLOR).
        """
        self.grid[r][c] = value
        if value == 0:
            self.cell_colors.pop((r, c), None)
            self.cell_roles.pop((r, c), None)
            return

        if color is None:
            self.cell_colors.pop((r, c), None)
            self.cell_roles.pop((r, c), None)
        else:
            self.cell_colors[(r, c)] = color
            if color == GUESS_COLOR:
                self.cell_roles[(r, c)] = "guess"
            elif color == AGENT_COLOR:
                self.cell_roles[(r, c)] = "agent"
            else:
                self.cell_roles.pop((r, c), None)

    def highlight_conflicts(self, cells) -> None:
        """Mark these (r, c) cells as conflicts, replacing earlier marks."""
        self.conflicts = set(cells)

    def show_candidates(self, domains) -> None:
        """Show small pencil-mark digits in empty cells."""
        self.candidates = domains

    def cell_at(self, pos) -> tuple[int, int] | None:
        """Return the (row, col) under pixel position `pos`, or None if outside."""
        row = (pos[1] - self.top) // self.cell
        col = (pos[0] - self.left) // self.cell
        if 0 <= row < SIZE and 0 <= col < SIZE:
            return (row, col)
        return None

    def handle_event(self, event) -> tuple[int, int, int] | None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.selected = self.cell_at(event.pos)
            return None

        if event.type != pygame.KEYDOWN:
            return None

        if event.key in _MOVE_KEYS:
            if self.selected is None:
                self.selected = (0, 0)
            else:
                dr, dc = _MOVE_KEYS[event.key]
                r, c = self.selected
                self.selected = (
                    min(max(r + dr, 0), SIZE - 1),
                    min(max(c + dc, 0), SIZE - 1),
                )
            return None

        if self.selected is None or not self.editable:
            return None
        r, c = self.selected
        if self.given[r][c]:
            return None

        if event.key in _DIGIT_KEYS:
            value = _DIGIT_KEYS[event.key]
        elif event.key in _CLEAR_KEYS:
            value = 0
        else:
            return None

        if value == self.grid[r][c]:
            return None
        self.set_cell(r, c, value)
        return (r, c, value)

    def _cell_rect(self, r: int, c: int) -> pygame.Rect:
        return pygame.Rect(
            self.left + c * self.cell,
            self.top + r * self.cell,
            self.cell,
            self.cell,
        )

    def draw(self, surface: pygame.Surface) -> None:
        th = self.theme if self.theme is not None else get_active_theme()
        side = self.cell * SIZE
        board_rect = pygame.Rect(self.left, self.top, side, side)

        if th.panel_shadow:
            draw_soft_shadow(surface, board_rect, radius=4, offset=(0, 5), alpha=28)

        pygame.draw.rect(surface, th.board_bg, board_rect)

        if self.selected is not None:
            sr, sc = self.selected
            for r in range(SIZE):
                for c in range(SIZE):
                    if _same_unit(sr, sc, r, c):
                        pygame.draw.rect(surface, th.peer_bg, self._cell_rect(r, c))
            pygame.draw.rect(surface, th.select_bg, self._cell_rect(sr, sc))

        for r, c in self.conflicts:
            pygame.draw.rect(surface, th.conflict_bg, self._cell_rect(r, c))

        digit_font = get_font(th.digit_font, max(14, int(self.cell * 0.56)))
        small_font = get_font(th.ui_font, max(9, int(self.cell * 0.23)))

        for r in range(SIZE):
            for c in range(SIZE):
                self._draw_cell_content(surface, r, c, th, digit_font, small_font)

        for i in range(SIZE + 1):
            if i % BOX == 0:
                continue
            self._draw_line(surface, i, th.grid_thin, th.thin_line_w)
        for i in range(0, SIZE + 1, BOX):
            self._draw_line(surface, i, th.grid_thick, th.thick_line_w)

        if self.selected is not None:
            pygame.draw.rect(
                surface,
                th.select_border,
                self._cell_rect(*self.selected),
                width=2,
            )

        if th.conflict_outline:
            for r, c in self.conflicts:
                pygame.draw.rect(
                    surface,
                    th.conflict_border,
                    self._cell_rect(r, c).inflate(-2, -2),
                    width=2,
                )

    def _draw_line(self, surface, i: int, color, width: int) -> None:
        side = self.cell * SIZE
        x = self.left + i * self.cell
        y = self.top + i * self.cell
        pygame.draw.line(surface, color, (x, self.top), (x, self.top + side), width)
        pygame.draw.line(surface, color, (self.left, y), (self.left + side, y), width)

    def _draw_cell_content(self, surface, r: int, c: int, th: Theme, digit_font, small_font) -> None:
        rect = self._cell_rect(r, c)
        value = self.grid[r][c]

        if value:
            role = self.cell_roles.get((r, c))
            if role == "guess":
                color = th.guess_text
            elif role == "agent":
                color = th.agent_text
            elif (r, c) in self.cell_colors:
                color = self.cell_colors[(r, c)]
            else:
                color = th.given_text if self.given[r][c] else th.user_text

            text = digit_font.render(str(value), True, color)
            text_rect = text.get_rect(center=rect.center)
            surface.blit(text, text_rect)

            if role == "guess" and th.guess_underline:
                uy = min(rect.bottom - 5, text_rect.bottom + 1)
                uw = max(10, int(self.cell * 0.36))
                ux1 = rect.centerx - uw // 2
                ux2 = rect.centerx + uw // 2
                pygame.draw.line(surface, color, (ux1, uy), (ux2, uy), 2)

        elif self.candidates:
            sub = self.cell / 3
            for d in self.candidates.get((r, c), ()):
                mini_row, mini_col = divmod(d - 1, 3)
                center = (
                    rect.x + mini_col * sub + sub / 2,
                    rect.y + mini_row * sub + sub / 2,
                )
                text = small_font.render(str(d), True, th.candidate_text)
                surface.blit(text, text.get_rect(center=center))
