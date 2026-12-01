"""
app.py

The pygame window, high-DPI setup, resizable main loop, fullscreen toggle,
dark-mode / theme switching, and screen switching.

Run with:  python main.py   (or  python gui/app.py  from the project root)
"""

from __future__ import annotations

if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from gui.app import main as _main

    _main()
    sys.exit()

import importlib
import sys

import pygame

from .draw_utils import clear_font_cache, draw_aa_rounded_rect, draw_soft_shadow
from .theme import THEMES, THEME_ORDER, Theme
from .widgets import Button, draw_text, set_active_theme

WINDOW_SIZE = (1040, 700)
MIN_WINDOW_SIZE = (640, 560)
WINDOW_TITLE = "Sudoku CSP Solver"
FPS = 60
BG_COLOR = (242, 245, 250)
SUBTITLE_COLOR = (71, 85, 105)


def _enable_high_dpi() -> None:
    """Ask Windows for crisp native pixels instead of blurry OS DPI scaling."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


class Screen:
    """Base class for screens; subclasses override the methods they need."""

    def __init__(self, app):
        self.app = app

    def on_resize(self, width: int, height: int) -> None:
        """Recompute widget rectangles for the new window size."""

    def handle_event(self, event) -> None:
        """React to one pygame event."""

    def update(self, dt: int) -> None:
        """Advance time-based state; dt is milliseconds since the last frame."""

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the screen."""


class MenuScreen(Screen):
    """Start screen with one button per mode, dark-mode & fullscreen toggles."""

    def __init__(self, app):
        super().__init__(app)
        self.mode1_btn = Button(pygame.Rect(0, 0, 10, 10), "Mode 1: watch the AI solve a puzzle",
                                lambda: app.go_to("mode1"))
        self.mode2_btn = Button(pygame.Rect(0, 0, 10, 10), "Mode 2: enter your own board",
                                lambda: app.go_to("mode2"))
        self.quit_btn = Button(pygame.Rect(0, 0, 10, 10), "Quit", app.quit)

        self.dark_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_dark_mode)
        self.fs_btn = Button(pygame.Rect(0, 0, 10, 10), "", app.toggle_fullscreen)

        self.buttons = [self.mode1_btn, self.mode2_btn, self.quit_btn,
                        self.dark_btn, self.fs_btn]
        self.card_rect = pygame.Rect(0, 0, 10, 10)
        self.title_y = 0
        self.subtitle_y = 0
        self.on_resize(app.width, app.height)

    def _sync_toggle_labels(self) -> None:
        self.dark_btn.label = "Light mode" if self.app.is_dark_mode else "Dark mode"
        self.fs_btn.label = "Windowed" if self.app.fullscreen else "Fullscreen"

    def on_resize(self, width: int, height: int) -> None:
        cx = width // 2
        cy = height // 2

        card_w = min(560, max(380, int(width * 0.56)))
        card_h = min(460, max(360, int(height * 0.68)))
        self.card_rect = pygame.Rect(cx - card_w // 2, cy - card_h // 2, card_w, card_h)

        btn_w = card_w - 84
        btn_h = max(44, min(58, int(card_h * 0.125)))
        gap = max(12, int(card_h * 0.032))

        self.title_y = self.card_rect.y + int(card_h * 0.16)
        self.subtitle_y = self.title_y + int(card_h * 0.11)

        y1 = self.card_rect.y + int(card_h * 0.39)
        y2 = y1 + btn_h + gap
        y3 = y2 + btn_h + gap + 8

        self.mode1_btn.set_rect(pygame.Rect(cx - btn_w // 2, y1, btn_w, btn_h))
        self.mode2_btn.set_rect(pygame.Rect(cx - btn_w // 2, y2, btn_w, btn_h))
        self.quit_btn.set_rect(pygame.Rect(cx - btn_w // 2, y3, btn_w, btn_h))

        util_w, util_h = 128, 34
        margin = 20
        self.fs_btn.set_rect(pygame.Rect(width - margin - util_w, margin, util_w, util_h))
        self.dark_btn.set_rect(pygame.Rect(width - margin - util_w * 2 - 10, margin, util_w, util_h))

    def handle_event(self, event) -> None:
        for button in self.buttons:
            button.handle_event(event)

    def draw(self, surface) -> None:
        self._sync_toggle_labels()
        th = self.app.theme
        cx = self.app.width // 2

        if th.panel_shadow:
            draw_soft_shadow(surface, self.card_rect, radius=th.panel_radius, offset=(0, 6), alpha=26)
        draw_aa_rounded_rect(
            surface,
            self.card_rect,
            fill_color=th.panel_bg,
            radius=th.panel_radius,
            border_color=th.panel_border,
            border_width=th.border_width,
        )

        title_size = max(32, min(50, int(self.card_rect.width * 0.088)))
        sub_size = max(15, min(21, int(self.card_rect.width * 0.036)))
        draw_text(
            surface,
            "Sudoku CSP Solver",
            (cx, self.title_y),
            size=title_size,
            color=th.text,
            anchor="center",
            bold=True,
            theme=th,
        )
        draw_text(
            surface,
            "AC-3 Arc Consistency & MAC Search",
            (cx, self.subtitle_y),
            size=sub_size,
            color=th.text_muted,
            anchor="center",
            theme=th,
        )
        for button in self.buttons:
            button.draw(surface)

        draw_text(
            surface,
            f"Theme: {th.name}  |  F11 Fullscreen  |  T Switch Theme",
            (cx, self.app.height - 24),
            size=14,
            color=th.text_muted,
            anchor="center",
            theme=th,
        )


class PlaceholderScreen(Screen):
    """Stand-in shown when a mode's screen class cannot be found."""

    def __init__(self, app, title: str):
        super().__init__(app)
        self.title = title
        self.back = Button(pygame.Rect(0, 0, 200, 50), "Back to menu", lambda: app.go_to("menu"))
        self.on_resize(app.width, app.height)

    def on_resize(self, width: int, height: int) -> None:
        self.back.set_rect(pygame.Rect(width // 2 - 100, height // 2 + 40, 200, 50))

    def handle_event(self, event) -> None:
        self.back.handle_event(event)

    def draw(self, surface) -> None:
        th = self.app.theme
        cx, cy = self.app.width // 2, self.app.height // 2
        draw_text(surface, self.title, (cx, cy - 80), size=44, color=th.text, anchor="center", bold=True, theme=th)
        draw_text(
            surface,
            "This screen is not available yet.",
            (cx, cy - 16),
            size=22,
            color=th.text_muted,
            anchor="center",
            theme=th,
        )
        self.back.draw(surface)


def _mode_screen_factory(module_name: str, class_name: str, title: str):
    full_name = f"{__package__}.{module_name}"

    def factory(app):
        try:
            module = importlib.import_module(full_name)
        except ModuleNotFoundError as error:
            if error.name != full_name:
                raise
            module = None

        screen_class = getattr(module, class_name, None)
        if screen_class is None:
            return PlaceholderScreen(app, title)
        return screen_class(app)

    return factory


class App:
    """Owns the window and the main loop, and switches between screens."""

    def __init__(self, size=WINDOW_SIZE, title=WINDOW_TITLE, theme_key: str = "A"):
        _enable_high_dpi()
        pygame.init()
        clear_font_cache()
        self.title = title
        self.fullscreen = False
        self._windowed_size = tuple(size)
        self.surface = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.width, self.height = self.surface.get_size()
        pygame.display.set_caption(title)
        self.clock = pygame.time.Clock()
        self.running = True

        self.theme: Theme = THEMES.get(theme_key, THEMES["A"])
        set_active_theme(self.theme)

        self.screens = {
            "menu": MenuScreen,
            "mode1": _mode_screen_factory("mode1_agent", "Mode1Screen", "Mode 1"),
            "mode2": _mode_screen_factory("mode2_input", "Mode2Screen", "Mode 2"),
        }
        self.current = MenuScreen(self)
        self._next = None

    @property
    def is_dark_mode(self) -> bool:
        return self.theme.key == "B"

    def set_theme(self, key: str) -> None:
        if key not in THEMES:
            raise KeyError(f"unknown theme {key!r}")
        self.theme = THEMES[key]
        set_active_theme(self.theme)

    def toggle_dark_mode(self) -> None:
        """Switch between Daylight Studio (A) and Midnight Focus (B)."""
        self.set_theme("A" if self.is_dark_mode else "B")

    def cycle_theme(self) -> None:
        idx = THEME_ORDER.index(self.theme.key)
        next_key = THEME_ORDER[(idx + 1) % len(THEME_ORDER)]
        self.set_theme(next_key)

    def _apply_resize(self, width: int, height: int) -> None:
        if not self.fullscreen:
            clamped_w = max(MIN_WINDOW_SIZE[0], width)
            clamped_h = max(MIN_WINDOW_SIZE[1], height)
            if (clamped_w, clamped_h) != self.surface.get_size():
                self.surface = pygame.display.set_mode((clamped_w, clamped_h), pygame.RESIZABLE)
            self.width, self.height = self.surface.get_size()
            self._windowed_size = (self.width, self.height)
        else:
            self.width, self.height = self.surface.get_size()
        self.current.on_resize(self.width, self.height)

    def toggle_fullscreen(self) -> None:
        """Toggle between fullscreen and resizable windowed mode."""
        if not self.fullscreen:
            self._windowed_size = (self.width, self.height)
            self.fullscreen = True
            self.surface = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            w, h = self.surface.get_size()
            if w < MIN_WINDOW_SIZE[0] or h < MIN_WINDOW_SIZE[1]:
                # Fallback for dummy video driver in headless tests
                self.surface = pygame.display.set_mode((1280, 800), pygame.FULLSCREEN)
        else:
            self.fullscreen = False
            self.surface = pygame.display.set_mode(self._windowed_size, pygame.RESIZABLE)
        self.width, self.height = self.surface.get_size()
        self.current.on_resize(self.width, self.height)

    def go_to(self, name: str) -> None:
        if name not in self.screens:
            raise KeyError(f"unknown screen {name!r}")
        self._next = name

    def quit(self) -> None:
        self.running = False

    def step(self, dt: int) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            elif event.type == pygame.VIDEORESIZE:
                self._apply_resize(event.w, event.h)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_t:
                self.cycle_theme()
            else:
                self.current.handle_event(event)

        if self._next is not None:
            name, self._next = self._next, None
            self.current = self.screens[name](self)
            self.current.on_resize(self.width, self.height)

        self.current.update(dt)
        self.surface.fill(self.theme.bg)
        self.current.draw(self.surface)
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            self.step(self.clock.tick(FPS))
        pygame.quit()


def main(theme_key: str = "A") -> None:
    """Create the app and run it."""
    App(theme_key=theme_key).run()
