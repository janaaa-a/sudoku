"""Headless integration tests for the pygame GUI and main entry point."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

from benchmarks.boards import BOARDS
from gui.app import App, MenuScreen
from gui.board_view import BoardView
from gui.mode1_agent import Mode1Screen
from gui.mode2_input import Mode2Screen
from gui.widgets import Button, Selector, Slider


@pytest.fixture
def app():
    instance = App()
    yield instance
    pygame.quit()


def test_menu_and_screen_navigation(app):
    assert isinstance(app.current, MenuScreen)
    app.step(16)

    app.go_to("mode1")
    app.step(16)
    assert isinstance(app.current, Mode1Screen)

    app.go_to("mode2")
    app.step(16)
    assert isinstance(app.current, Mode2Screen)

    app.go_to("menu")
    app.step(16)
    assert isinstance(app.current, MenuScreen)

    with pytest.raises(KeyError):
        app.go_to("unknown")


def test_mode1_full_replay_and_controls(app):
    app.go_to("mode1")
    app.step(16)
    screen = app.current
    assert isinstance(screen, Mode1Screen)
    assert screen.state == "idle"

    # Toggle candidate display
    screen.toggle_candidates()
    assert screen.show_cands is True
    assert screen.board.candidates is not None

    # Solve, pause, step once, resume, skip
    screen.solve()
    assert screen.state == "playing"

    screen.toggle_pause()
    assert screen.state == "paused"
    before_idx = screen.step_index
    screen.step_once()
    assert screen.step_index >= before_idx

    screen.toggle_pause()
    assert screen.state == "playing"
    app.step(500)

    screen.skip()
    assert screen.state == "idle"
    assert screen.solve_btn.enabled is False
    assert all(v != 0 for row in screen.board.get_grid() for v in row)

    # New puzzle resets state
    screen.difficulty.index = 1
    screen.new_puzzle()
    assert screen.state == "idle"
    assert screen.solve_btn.enabled is True


def test_mode2_input_validation_conflicts_and_solve(app):
    app.go_to("mode2")
    app.step(16)
    screen = app.current
    assert isinstance(screen, Mode2Screen)

    # Empty board is valid with multiple solutions
    screen.validate()
    assert "more than one solution" in screen.status[0]

    # Introduce a conflict and verify detection
    screen.board.set_cell(0, 0, 5)
    screen.board.set_cell(0, 5, 5)
    screen._on_cell_changed()
    assert (0, 0) in screen.board.conflicts
    assert (0, 5) in screen.board.conflicts
    screen.validate()
    assert "Fix the highlighted conflicts" in screen.status[0]

    # Clear board
    screen.clear()
    assert screen.board.conflicts == set()
    assert screen.state == "input"

    # Load a real puzzle, test hint, candidates, pause/step, and solve it
    puzzle = BOARDS["easy"][1][1]
    screen.board.set_grid(puzzle)
    screen.toggle_candidates()
    assert screen.show_cands is True
    assert screen.board.candidates is not None

    screen.board.selected = (0, 0)
    if puzzle[0][0] == 0:
        screen.hint()
        assert screen.board.get_grid()[0][0] != 0
        screen.board.set_grid(puzzle)

    screen.validate()
    assert "exactly one solution" in screen.status[0]

    screen.solve()
    assert screen.state == "replay"
    screen.toggle_pause()
    assert screen.state == "paused"
    before_idx = screen.step_index
    screen.step_once()
    assert screen.step_index == before_idx + 1
    assert len(screen.log) >= 1

    screen.toggle_pause()
    assert screen.state == "replay"
    app.step(200)
    screen._show_solution()
    assert screen.state == "solved"
    assert all(v != 0 for row in screen.board.get_grid() for v in row)

    # Edit board restores the user's input
    screen.edit_board()
    assert screen.state == "input"
    assert screen.board.get_grid() == puzzle


def test_board_view_and_widgets_events():
    pygame.init()
    try:
        view = BoardView(pygame.Rect(0, 0, 450, 450), editable=True)
        # Click cell (0, 0)
        pos = (view.left + 10, view.top + 10)
        view.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        assert view.selected == (0, 0)

        # Type digit 7
        changed = view.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_7))
        assert changed == (0, 0, 7)
        assert view.get_grid()[0][0] == 7

        # Arrow right -> (0, 1)
        view.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
        assert view.selected == (0, 1)

        # Clear (0, 0)
        view.selected = (0, 0)
        cleared = view.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE))
        assert cleared == (0, 0, 0)

        # Widgets
        clicked = []
        btn = Button(pygame.Rect(10, 10, 100, 40), "Go", on_click=lambda: clicked.append(True))
        btn.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(20, 20)))
        assert btn.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(20, 20)))
        assert clicked == [True]

        sel = Selector(pygame.Rect(10, 60, 300, 30), ["A", "B", "C"], index=0)
        assert sel.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(250, 75)))
        assert sel.value == "C"

        sld = Slider(pygame.Rect(10, 100, 200, 20), 0, 100, value=50, step=10)
        sld.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(190, 110)))
        assert sld.value >= 80
    finally:
        pygame.quit()


def test_main_module_imports():
    import main

    assert callable(main.main)


def test_responsive_resize_dark_mode_and_fullscreen(app):
    assert app.theme.key == "A"
    assert not app.is_dark_mode
    app.toggle_dark_mode()
    assert app.theme.key == "B"
    assert app.is_dark_mode
    app.toggle_dark_mode()
    assert app.theme.key == "A"

    # Narrow / portrait resize across all screens
    for screen_name in ("menu", "mode1", "mode2"):
        app.go_to(screen_name)
        app.step(16)
        pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=700, h=820, size=(700, 820)))
        app.step(16)
        assert app.width == 700 and app.height == 820

        # Wide resize
        pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=1360, h=860, size=(1360, 860)))
        app.step(16)
        assert app.width == 1360 and app.height == 860

    # Fullscreen toggle and restore
    app.toggle_fullscreen()
    assert app.fullscreen is True
    app.step(16)
    app.toggle_fullscreen()
    assert app.fullscreen is False
    assert (app.width, app.height) == (1360, 860)

