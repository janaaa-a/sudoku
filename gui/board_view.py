"""
board_view.py

A pygame widget that draws a 9x9 Sudoku board and handles mouse and keyboard
input for it.

The widget keeps its own copy of the grid. Typical use inside a pygame loop:

    view = BoardView(pygame.Rect(20, 20, 540, 540))
    view.set_grid(puzzle, given_mask=given_mask_from(puzzle))

    for event in pygame.event.get():
        changed = view.handle_event(event)    # (row, col, value) or None
    view.draw(screen)

Grid format: 9 rows of 9 ints, 0 = empty cell. Cells are (row, col), 0-indexed.
"""

from __future__ import annotations

import pygame

Grid = list[list[int]]

SIZE = 9
BOX = 3

BG_COLOR = (255, 255, 255)
LINE_COLOR = (150, 150, 150)         # thin lines between cells
BOX_LINE_COLOR = (30, 30, 30)        # thick lines around the 3x3 boxes
PEER_COLOR = (235, 240, 250)         # row, column and box of the selected cell
SELECT_COLOR = (187, 222, 251)       # the selected cell
CONFLICT_COLOR = (255, 205, 210)     # cells that break a rule
GIVEN_COLOR = (20, 20, 20)           # digits locked as part of the puzzle
USER_COLOR = (25, 118, 210)          # digits typed by the user
AGENT_COLOR = (46, 125, 50)          # digits placed by a solver
CANDIDATE_COLOR = (120, 120, 120)    # small pencil-mark digits

# Keyboard maps: top-row and keypad digits, keys that clear a cell, arrow keys.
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
    return (r1 == r2 or c1 == c2
            or (r1 // BOX == r2 // BOX and c1 // BOX == c2 // BOX))


class BoardView:
    """Draws the board inside `rect` and turns clicks and key presses into edits."""

    def __init__(self, rect: pygame.Rect, editable: bool = True):
        """
        rect     : area of the screen the board is drawn in. The board is a
                   square centered in it, sized to fit.
        editable : if False, clicks still select cells but typing is ignored
                   (useful when only a solver changes the board).
        """
        pygame.font.init()
        self.rect = pygame.Rect(rect)
        self.editable = editable

        self.grid: Grid = [[0] * SIZE for _ in range(SIZE)]
        self.given = [[False] * SIZE for _ in range(SIZE)]   # locked cells
        self.cell_colors: dict[tuple[int, int], tuple] = {}  # per-cell digit color
        self.conflicts: set[tuple[int, int]] = set()         # cells drawn in red
        self.candidates = None        # {(r, c): set of digits} or None
        self.selected = None          # (r, c) of the selected cell or None

        # Cell size is the largest whole number of pixels that fits 9 cells.
        self.cell = min(self.rect.width, self.rect.height) // SIZE
        side = self.cell * SIZE
        self.left = self.rect.x + (self.rect.width - side) // 2
        self.top = self.rect.y + (self.rect.height - side) // 2

        self.digit_font = pygame.font.Font(None, int(self.cell * 0.8))
        self.small_font = pygame.font.Font(None, max(10, int(self.cell * 0.3)))

    def set_grid(self, grid: Grid, given_mask=None) -> None:
        """
        Replace the board contents with a copy of `grid`.

        given_mask marks cells that are part of the puzzle: they are drawn in
        the given color and cannot be edited. Without a mask no cell is locked.
        Colors, conflict marks and candidate marks are reset.
        """
        self.grid = [row[:] for row in grid]
        if given_mask is None:
            self.given = [[False] * SIZE for _ in range(SIZE)]
        else:
            self.given = [[bool(v) for v in row] for row in given_mask]
        self.cell_colors = {}
        self.conflicts = set()
        self.candidates = None

    def get_grid(self) -> Grid:
        """Return a copy of the grid as currently shown."""
        return [row[:] for row in self.grid]

    def set_cell(self, r: int, c: int, value: int, color=None) -> None:
        """
        Put `value` in cell (r, c); 0 empties it.

        `color` overrides the digit color (e.g. AGENT_COLOR for solver moves).
        Without it the digit uses the given or user color.
        """
        self.grid[r][c] = value
        if color is None or value == 0:
            self.cell_colors.pop((r, c), None)
        else:
            self.cell_colors[(r, c)] = color

    def highlight_conflicts(self, cells) -> None:
        """Mark these (r, c) cells in red, replacing earlier marks. Pass [] to clear."""
        self.conflicts = set(cells)

    def show_candidates(self, domains) -> None:
        """
        Show small pencil-mark digits in empty cells.

        `domains` maps (r, c) to a set of digits. Pass None to hide them.
        """
        self.candidates = domains

    def cell_at(self, pos) -> tuple[int, int] | None:
        """Return the (row, col) under pixel position `pos`, or None if outside the board."""
        row = (pos[1] - self.top) // self.cell
        col = (pos[0] - self.left) // self.cell
        if 0 <= row < SIZE and 0 <= col < SIZE:
            return (row, col)
        return None

    def handle_event(self, event) -> tuple[int, int, int] | None:
        """
        Process one pygame event.

        - Left click selects the cell under the mouse (outside the board deselects).
        - Arrow keys move the selection.
        - Digits 1-9 fill the selected cell; 0, Backspace or Delete clear it.

        Returns (row, col, new_value) when the user changed a cell, otherwise
        None. Locked (given) cells and a non-editable board are never changed.
        """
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
                self.selected = (min(max(r + dr, 0), SIZE - 1),
                                 min(max(c + dc, 0), SIZE - 1))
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
        """Pixel rectangle of cell (r, c)."""
        return pygame.Rect(self.left + c * self.cell, self.top + r * self.cell,
                           self.cell, self.cell)

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the whole board: background, highlights, digits, then grid lines."""
        side = self.cell * SIZE
        pygame.draw.rect(surface, BG_COLOR, (self.left, self.top, side, side))

        # Highlights are drawn first so digits and lines appear on top of them.
        if self.selected is not None:
            sr, sc = self.selected
            for r in range(SIZE):
                for c in range(SIZE):
                    if _same_unit(sr, sc, r, c):
                        pygame.draw.rect(surface, PEER_COLOR, self._cell_rect(r, c))
            pygame.draw.rect(surface, SELECT_COLOR, self._cell_rect(sr, sc))
        for r, c in self.conflicts:
            pygame.draw.rect(surface, CONFLICT_COLOR, self._cell_rect(r, c))

        for r in range(SIZE):
            for c in range(SIZE):
                self._draw_cell_content(surface, r, c)

        # Thin lines first, then thick box lines (and the outer border) over them.
        for i in range(SIZE + 1):
            if i % BOX == 0:
                continue
            self._draw_line(surface, i, LINE_COLOR, 1)
        for i in range(0, SIZE + 1, BOX):
            self._draw_line(surface, i, BOX_LINE_COLOR, 3)

    def _draw_line(self, surface, i: int, color, width: int) -> None:
        """Draw the i-th horizontal and the i-th vertical grid line."""
        side = self.cell * SIZE
        x = self.left + i * self.cell
        y = self.top + i * self.cell
        pygame.draw.line(surface, color, (x, self.top), (x, self.top + side), width)
        pygame.draw.line(surface, color, (self.left, y), (self.left + side, y), width)

    def _draw_cell_content(self, surface, r: int, c: int) -> None:
        """Draw the digit of a cell, or its pencil marks if it is empty."""
        rect = self._cell_rect(r, c)
        value = self.grid[r][c]

        if value:
            color = self.cell_colors.get((r, c))
            if color is None:
                color = GIVEN_COLOR if self.given[r][c] else USER_COLOR
            text = self.digit_font.render(str(value), True, color)
            surface.blit(text, text.get_rect(center=rect.center))
        elif self.candidates:
            # Digit d sits at position ((d-1)//3, (d-1)%3) of a 3x3 mini grid.
            sub = self.cell / 3
            for d in self.candidates.get((r, c), ()):
                mini_row, mini_col = divmod(d - 1, 3)
                center = (rect.x + mini_col * sub + sub / 2,
                          rect.y + mini_row * sub + sub / 2)
                text = self.small_font.render(str(d), True, CANDIDATE_COLOR)
                surface.blit(text, text.get_rect(center=center))