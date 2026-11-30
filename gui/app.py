"""
app.py

The pygame window, the main loop, and screen switching.

A "screen" is an object with three methods, and a constructor taking the App:

    handle_event(event)   react to one pygame event
    update(dt)            advance animations; dt = milliseconds since last frame
    draw(surface)         draw the whole screen

The App always shows exactly one screen. A screen switches to another one by
calling app.go_to("name"). The names are "menu", "mode1" and "mode2".

The two mode screens are looked up by name when they are first needed:
    module gui.mode1_agent  -> class Mode1Screen
    module gui.mode2_input  -> class Mode2Screen
If a module or class does not exist, a placeholder screen is shown instead, so
the app always starts. Errors inside a module that does exist are not hidden.

Run with:  python main.py   (or  python gui/app.py  from the project root)
"""

from __future__ import annotations

if __name__ == "__main__":
    # This file was run directly (python gui/app.py). The relative imports
    # below only work inside a package, so put the project root on the import
    # path, start the packaged copy of this module instead, and exit.
    import os
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from gui.app import main as _main

    _main()
    sys.exit()

import importlib

import pygame

from .widgets import Button, draw_text, TEXT_COLOR

WINDOW_SIZE = (1000, 680)
WINDOW_TITLE = "Sudoku CSP Solver"
FPS = 60
BG_COLOR = (245, 245, 245)
SUBTITLE_COLOR = (100, 100, 100)


class Screen:
    """Base class for screens; subclasses override the methods they need."""

    def __init__(self, app):
        self.app = app

    def handle_event(self, event) -> None:
        """React to one pygame event."""

    def update(self, dt: int) -> None:
        """Advance time-based state; dt is milliseconds since the last frame."""

    def draw(self, surface: pygame.Surface) -> None:
        """Draw the screen."""


class MenuScreen(Screen):
    """Start screen with one button per mode and a quit button."""

    def __init__(self, app):
        super().__init__(app)
        cx = app.width // 2
        button_w, button_h = 440, 58

        def make(y, label, on_click):
            return Button(pygame.Rect(cx - button_w // 2, y, button_w, button_h),
                          label, on_click)

        self.buttons = [
            make(270, "Mode 1: watch the AI solve a puzzle",
                 lambda: app.go_to("mode1")),
            make(350, "Mode 2: enter your own board",
                 lambda: app.go_to("mode2")),
            make(450, "Quit", app.quit),
        ]

    def handle_event(self, event) -> None:
        for button in self.buttons:
            button.handle_event(event)

    def draw(self, surface) -> None:
        cx = self.app.width // 2
        draw_text(surface, "Sudoku CSP Solver", (cx, 130), size=72,
                  color=TEXT_COLOR, anchor="center")
        draw_text(surface, "Choose a mode", (cx, 200), size=30,
                  color=SUBTITLE_COLOR, anchor="center")
        for button in self.buttons:
            button.draw(surface)


class PlaceholderScreen(Screen):
    """Stand-in shown when a mode's screen class cannot be found."""

    def __init__(self, app, title: str):
        super().__init__(app)
        self.title = title
        cx = app.width // 2
        self.back = Button(pygame.Rect(cx - 100, 360, 200, 50), "Back to menu",
                           lambda: app.go_to("menu"))

    def handle_event(self, event) -> None:
        self.back.handle_event(event)

    def draw(self, surface) -> None:
        cx = self.app.width // 2
        draw_text(surface, self.title, (cx, 220), size=54, anchor="center")
        draw_text(surface, "This screen is not available yet.", (cx, 290),
                  size=28, color=SUBTITLE_COLOR, anchor="center")
        self.back.draw(surface)


def _mode_screen_factory(module_name: str, class_name: str, title: str):
    """
    Return a function app -> screen that builds the screen class `class_name`
    from module `module_name` (inside this package), or a PlaceholderScreen if
    the module or the class does not exist.
    """
    full_name = f"{__package__}.{module_name}"

    def factory(app):
        try:
            module = importlib.import_module(full_name)
        except ModuleNotFoundError as error:
            # Only "this module is missing" means placeholder. If the module
            # exists but one of ITS imports is missing, that is a real bug and
            # the error is re-raised so it is visible.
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

    def __init__(self, size=WINDOW_SIZE, title=WINDOW_TITLE):
        pygame.init()
        self.width, self.height = size
        self.surface = pygame.display.set_mode(size)
        pygame.display.set_caption(title)
        self.clock = pygame.time.Clock()
        self.running = True

        # Screen name -> function that builds that screen when it is opened.
        self.screens = {
            "menu": MenuScreen,
            "mode1": _mode_screen_factory("mode1_agent", "Mode1Screen", "Mode 1"),
            "mode2": _mode_screen_factory("mode2_input", "Mode2Screen", "Mode 2"),
        }
        self.current = MenuScreen(self)
        self._next = None

    def go_to(self, name: str) -> None:
        """
        Ask to switch to the screen called `name`. The switch happens after the
        current frame's events are processed, so the new screen never receives
        events that were meant for the old one.
        """
        if name not in self.screens:
            raise KeyError(f"unknown screen {name!r}")
        self._next = name

    def quit(self) -> None:
        """Stop the main loop after the current frame."""
        self.running = False

    def step(self, dt: int) -> None:
        """Run one frame: events, pending screen switch, update, draw."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
            else:
                self.current.handle_event(event)

        if self._next is not None:
            name, self._next = self._next, None
            self.current = self.screens[name](self)

        self.current.update(dt)
        self.surface.fill(BG_COLOR)
        self.current.draw(self.surface)
        pygame.display.flip()

    def run(self) -> None:
        """Run frames at FPS frames per second until quit, then close pygame."""
        while self.running:
            self.step(self.clock.tick(FPS))
        pygame.quit()


def main() -> None:
    """Create the app and run it."""
    App().run()