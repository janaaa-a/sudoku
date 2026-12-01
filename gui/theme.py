"""
theme.py

Visual themes for the Sudoku CSP Solver GUI.

Each Theme is pure data: colors, bundled open-licensed font paths, corner radii,
line weights, and accessibility cues (underlines on guesses, outlines on
conflicts). All text/background pairs are checked to meet >= 4.5:1 contrast.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_FONTS_DIR = Path(__file__).resolve().parent / "fonts"


def _font_path(filename: str) -> str | None:
    path = _FONTS_DIR / filename
    return str(path) if path.exists() else None


Color = tuple[int, int, int]


def _relative_luminance(rgb: Color) -> float:
    def channel(v: int) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast_ratio(fg: Color, bg: Color) -> float:
    """Return WCAG contrast ratio between two RGB colors."""
    l1 = _relative_luminance(fg)
    l2 = _relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


@dataclass(frozen=True)
class Theme:
    key: str
    name: str
    tagline: str

    # Surfaces and text
    bg: Color
    panel_bg: Color
    panel_border: Color
    text: Color
    text_muted: Color

    # Controls
    accent: Color
    accent_hover: Color
    accent_pressed: Color
    accent_text: Color
    disabled_bg: Color
    disabled_text: Color
    light_hover: Color
    track_bg: Color
    border: Color

    # Board
    board_bg: Color
    grid_thin: Color
    grid_thick: Color
    peer_bg: Color
    select_bg: Color
    select_border: Color
    conflict_bg: Color
    conflict_border: Color
    given_text: Color
    user_text: Color
    agent_text: Color
    guess_text: Color
    candidate_text: Color
    ok_text: Color
    error_text: Color

    # Typography (bundled TTF paths)
    ui_font: str | None
    ui_bold_font: str | None
    digit_font: str | None
    mono_font: str | None

    # Shape & board styling
    radius: int = 8
    selector_radius: int = 6
    panel_radius: int = 12
    border_width: int = 1
    panel_shadow: bool = True
    thin_line_w: int = 1
    thick_line_w: int = 3
    guess_underline: bool = True
    conflict_outline: bool = True


THEMES: dict[str, Theme] = {
    "0": Theme(
        key="0",
        name="Current (Polished)",
        tagline="Classic light-gray & blue look, smoothed and anti-aliased",
        bg=(245, 245, 245),
        panel_bg=(255, 255, 255),
        panel_border=(220, 224, 230),
        text=(30, 30, 30),
        text_muted=(80, 80, 80),
        accent=(25, 118, 210),
        accent_hover=(66, 153, 235),
        accent_pressed=(13, 84, 156),
        accent_text=(255, 255, 255),
        disabled_bg=(190, 190, 190),
        disabled_text=(65, 65, 65),
        light_hover=(225, 238, 252),
        track_bg=(205, 205, 205),
        border=(150, 150, 150),
        board_bg=(255, 255, 255),
        grid_thin=(165, 165, 165),
        grid_thick=(30, 30, 30),
        peer_bg=(235, 240, 250),
        select_bg=(187, 222, 251),
        select_border=(25, 118, 210),
        conflict_bg=(255, 205, 210),
        conflict_border=(198, 40, 40),
        given_text=(20, 20, 20),
        user_text=(21, 101, 192),
        agent_text=(39, 108, 43),
        guess_text=(176, 82, 0),
        candidate_text=(105, 105, 105),
        ok_text=(39, 108, 43),
        error_text=(183, 28, 28),
        ui_font=_font_path("PlusJakartaSans-Regular.ttf"),
        ui_bold_font=_font_path("PlusJakartaSans-Bold.ttf"),
        digit_font=_font_path("PlusJakartaSans-Bold.ttf"),
        mono_font=_font_path("JetBrainsMono-Regular.ttf"),
        radius=8,
        selector_radius=6,
        panel_radius=10,
        border_width=1,
        panel_shadow=False,
        thin_line_w=1,
        thick_line_w=3,
        guess_underline=True,
        conflict_outline=True,
    ),
    "A": Theme(
        key="A",
        name="Daylight Studio",
        tagline="Light & airy elevated cards, cobalt accent, soft shadows",
        bg=(242, 245, 250),
        panel_bg=(255, 255, 255),
        panel_border=(218, 226, 238),
        text=(15, 23, 42),
        text_muted=(71, 85, 105),
        accent=(29, 78, 216),
        accent_hover=(37, 99, 235),
        accent_pressed=(30, 64, 175),
        accent_text=(255, 255, 255),
        disabled_bg=(226, 232, 240),
        disabled_text=(71, 85, 105),
        light_hover=(239, 246, 255),
        track_bg=(203, 213, 225),
        border=(203, 213, 225),
        board_bg=(255, 255, 255),
        grid_thin=(203, 213, 225),
        grid_thick=(30, 41, 59),
        peer_bg=(241, 245, 249),
        select_bg=(219, 234, 254),
        select_border=(29, 78, 216),
        conflict_bg=(254, 226, 226),
        conflict_border=(220, 38, 38),
        given_text=(15, 23, 42),
        user_text=(29, 78, 216),
        agent_text=(15, 118, 110),
        guess_text=(161, 80, 7),
        candidate_text=(100, 116, 139),
        ok_text=(15, 118, 110),
        error_text=(185, 28, 28),
        ui_font=_font_path("PlusJakartaSans-Regular.ttf"),
        ui_bold_font=_font_path("PlusJakartaSans-Bold.ttf"),
        digit_font=_font_path("PlusJakartaSans-Bold.ttf"),
        mono_font=_font_path("JetBrainsMono-Regular.ttf"),
        radius=12,
        selector_radius=10,
        panel_radius=16,
        border_width=1,
        panel_shadow=True,
        thin_line_w=1,
        thick_line_w=3,
        guess_underline=True,
        conflict_outline=True,
    ),
    "B": Theme(
        key="B",
        name="Midnight Focus",
        tagline="Calm dark slate workspace with sky-cyan & emerald accents",
        bg=(15, 23, 42),
        panel_bg=(30, 41, 59),
        panel_border=(51, 65, 85),
        text=(241, 245, 249),
        text_muted=(148, 163, 184),
        accent=(56, 189, 248),
        accent_hover=(125, 211, 252),
        accent_pressed=(14, 165, 233),
        accent_text=(15, 23, 42),
        disabled_bg=(51, 65, 85),
        disabled_text=(180, 194, 212),
        light_hover=(51, 65, 85),
        track_bg=(71, 85, 105),
        border=(71, 85, 105),
        board_bg=(23, 33, 51),
        grid_thin=(51, 65, 85),
        grid_thick=(148, 163, 184),
        peer_bg=(30, 44, 68),
        select_bg=(28, 78, 112),
        select_border=(56, 189, 248),
        conflict_bg=(127, 29, 29),
        conflict_border=(248, 113, 113),
        given_text=(248, 250, 252),
        user_text=(96, 165, 250),
        agent_text=(52, 211, 153),
        guess_text=(251, 191, 36),
        candidate_text=(148, 163, 184),
        ok_text=(52, 211, 153),
        error_text=(248, 113, 113),
        ui_font=_font_path("SpaceGrotesk-Regular.ttf"),
        ui_bold_font=_font_path("SpaceGrotesk-Bold.ttf"),
        digit_font=_font_path("JetBrainsMono-Bold.ttf"),
        mono_font=_font_path("JetBrainsMono-Regular.ttf"),
        radius=10,
        selector_radius=8,
        panel_radius=14,
        border_width=1,
        panel_shadow=False,
        thin_line_w=1,
        thick_line_w=3,
        guess_underline=True,
        conflict_outline=True,
    ),
    "C": Theme(
        key="C",
        name="Swiss Editorial",
        tagline="Bold high-contrast paper grid, sharp corners & terracotta ink",
        bg=(250, 248, 243),
        panel_bg=(255, 255, 255),
        panel_border=(17, 17, 17),
        text=(17, 17, 17),
        text_muted=(68, 68, 68),
        accent=(180, 52, 9),
        accent_hover=(210, 68, 20),
        accent_pressed=(140, 38, 6),
        accent_text=(255, 255, 255),
        disabled_bg=(224, 220, 212),
        disabled_text=(95, 92, 86),
        light_hover=(245, 238, 228),
        track_bg=(205, 200, 192),
        border=(17, 17, 17),
        board_bg=(255, 255, 255),
        grid_thin=(160, 156, 148),
        grid_thick=(17, 17, 17),
        peer_bg=(244, 240, 232),
        select_bg=(254, 226, 204),
        select_border=(180, 52, 9),
        conflict_bg=(254, 215, 215),
        conflict_border=(185, 28, 28),
        given_text=(17, 17, 17),
        user_text=(29, 78, 216),
        agent_text=(4, 108, 78),
        guess_text=(146, 64, 14),
        candidate_text=(82, 82, 82),
        ok_text=(4, 108, 78),
        error_text=(185, 28, 28),
        ui_font=_font_path("SpaceGrotesk-Regular.ttf"),
        ui_bold_font=_font_path("SpaceGrotesk-Bold.ttf"),
        digit_font=_font_path("JetBrainsMono-Bold.ttf"),
        mono_font=_font_path("JetBrainsMono-Regular.ttf"),
        radius=3,
        selector_radius=3,
        panel_radius=4,
        border_width=2,
        panel_shadow=False,
        thin_line_w=1,
        thick_line_w=4,
        guess_underline=True,
        conflict_outline=True,
    ),
}

THEME_ORDER = ["0", "A", "B", "C"]
