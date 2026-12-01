"""
widgets.py

Smooth, theme-aware pygame UI controls: Button, Selector and Slider, plus a
draw_text helper.

Every control has the same two methods:

    handle_event(event) -> bool    feed it every pygame event; returns True when
                                   the control fired or its value changed
    draw(surface)                  draw the control in its current state
"""

from __future__ import annotations

import pygame

from .draw_utils import (
    clear_font_cache,
    draw_aa_circle,
    draw_aa_rounded_rect,
    get_font,
)
from .theme import THEMES, Theme

TEXT_COLOR = (30, 30, 30)
ACCENT_COLOR = (25, 118, 210)
HOVER_COLOR = (66, 153, 235)
PRESSED_COLOR = (13, 84, 156)
DISABLED_COLOR = (190, 190, 190)
LIGHT_HOVER_COLOR = (225, 238, 252)
BORDER_COLOR = (150, 150, 150)
TRACK_COLOR = (205, 205, 205)

_active_theme: Theme = THEMES["0"]


def set_active_theme(theme: Theme) -> None:
    global _active_theme
    _active_theme = theme


def get_active_theme() -> Theme:
    return _active_theme


def _resolve_theme(theme: Theme | None) -> Theme:
    return theme if theme is not None else _active_theme


def _get_font(size: int, font_path: str | None = None) -> pygame.font.Font:
    """Return a font of the given size, creating it only the first time."""
    return get_font(font_path, size)


def draw_text(
    surface,
    text,
    pos,
    size=24,
    color=None,
    anchor="topleft",
    font_path: str | None = None,
    bold: bool = False,
    theme: Theme | None = None,
):
    """
    Draw `text` on `surface` and return the rectangle it occupies.

    `anchor` says which point of the text sits at `pos`: "topleft", "center",
    "midtop", "midleft", "topright", and so on (any pygame.Rect attribute).
    """
    th = _resolve_theme(theme)
    if color is None:
        color = th.text
    if font_path is None:
        font_path = th.ui_bold_font if bold else th.ui_font
    try:
        image = _get_font(size, font_path).render(str(text), True, color)
    except pygame.error:
        clear_font_cache()
        image = _get_font(size, font_path).render(str(text), True, color)
    rect = image.get_rect(**{anchor: pos})
    surface.blit(image, rect)
    return rect


class Button:
    """A clickable rounded rectangle with a text label."""

    def __init__(self, rect, label, on_click=None, enabled=True, theme: Theme | None = None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = enabled
        self.theme = theme
        self.hover = False
        self.pressed = False

    def set_rect(self, rect: pygame.Rect) -> None:
        self.rect = pygame.Rect(rect)

    def handle_event(self, event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.enabled and self.rect.collidepoint(event.pos):
                self.pressed = True

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            fired = (
                self.pressed
                and self.enabled
                and self.rect.collidepoint(event.pos)
            )
            self.pressed = False
            if fired and self.on_click is not None:
                self.on_click()
            return fired

        return False

    def draw(self, surface) -> None:
        th = _resolve_theme(self.theme)
        if not self.enabled:
            color = th.disabled_bg
            text_color = th.disabled_text
        elif self.pressed:
            color = th.accent_pressed
            text_color = th.accent_text
        elif self.hover:
            color = th.accent_hover
            text_color = th.accent_text
        else:
            color = th.accent
            text_color = th.accent_text

        border_color = th.border if th.border_width > 1 and self.enabled else None
        draw_aa_rounded_rect(
            surface,
            self.rect,
            fill_color=color,
            radius=th.radius,
            border_color=border_color,
            border_width=th.border_width if border_color else 0,
        )

        font_size = max(12, min(24, int(self.rect.height * 0.44)))
        font_path = th.ui_bold_font
        try:
            while font_size > 11 and _get_font(font_size, font_path).size(self.label)[0] > self.rect.width - 14:
                font_size -= 1
        except pygame.error:
            clear_font_cache()
            while font_size > 11 and _get_font(font_size, font_path).size(self.label)[0] > self.rect.width - 14:
                font_size -= 1
        draw_text(
            surface,
            self.label,
            self.rect.center,
            size=font_size,
            color=text_color,
            anchor="center",
            bold=True,
            theme=th,
        )


class Selector:
    """A row of options of which exactly one is selected (like radio buttons)."""

    def __init__(self, rect, options, index=0, on_change=None, theme: Theme | None = None):
        self.rect = pygame.Rect(rect)
        self.options = list(options)
        self.index = index
        self.on_change = on_change
        self.theme = theme
        self.hover_index = None

    def set_rect(self, rect: pygame.Rect) -> None:
        self.rect = pygame.Rect(rect)

    @property
    def value(self):
        return self.options[self.index]

    def _segment_at(self, pos):
        if not self.rect.collidepoint(pos):
            return None
        i = (pos[0] - self.rect.x) * len(self.options) // self.rect.width
        return min(i, len(self.options) - 1)

    def _segment_rect(self, i: int) -> pygame.Rect:
        n = len(self.options)
        left = self.rect.x + round(i * self.rect.width / n)
        right = self.rect.x + round((i + 1) * self.rect.width / n)
        return pygame.Rect(left, self.rect.y, right - left, self.rect.height)

    def handle_event(self, event) -> bool:
        if event.type == pygame.MOUSEMOTION:
            self.hover_index = self._segment_at(event.pos)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self._segment_at(event.pos)
            if i is not None and i != self.index:
                self.index = i
                if self.on_change is not None:
                    self.on_change(i, self.value)
                return True

        return False

    def draw(self, surface) -> None:
        th = _resolve_theme(self.theme)
        draw_aa_rounded_rect(
            surface,
            self.rect,
            fill_color=th.panel_bg,
            radius=th.selector_radius,
        )
        for i, option in enumerate(self.options):
            seg = self._segment_rect(i)
            if i == self.index:
                fill, text_color = th.accent, th.accent_text
            elif i == self.hover_index:
                fill, text_color = th.light_hover, th.text
            else:
                fill, text_color = None, th.text

            if fill is not None:
                inner = seg.inflate(-4, -4)
                draw_aa_rounded_rect(
                    surface,
                    inner,
                    fill_color=fill,
                    radius=max(2, th.selector_radius - 2),
                )
            font_size = max(14, min(20, int(self.rect.height * 0.48)))
            draw_text(
                surface,
                option,
                seg.center,
                size=font_size,
                color=text_color,
                anchor="center",
                bold=(i == self.index),
                theme=th,
            )
            if i > 0 and i != self.index and (i - 1) != self.index:
                pygame.draw.line(
                    surface,
                    th.border,
                    (seg.left, seg.top + 6),
                    (seg.left, seg.bottom - 6),
                )

        draw_aa_rounded_rect(
            surface,
            self.rect,
            fill_color=None,
            radius=th.selector_radius,
            border_color=th.border,
            border_width=th.border_width,
        )


class Slider:
    """A horizontal slider the user drags to pick a number in a range."""

    def __init__(
        self,
        rect,
        min_value,
        max_value,
        value=None,
        step=None,
        on_change=None,
        theme: Theme | None = None,
    ):
        self.rect = pygame.Rect(rect)
        self.min_value = min_value
        self.max_value = max_value
        self.step = step
        self.on_change = on_change
        self.theme = theme
        self.dragging = False

        self.value = min_value
        self.set_value(min_value if value is None else value)
        self._sync_geometry()

    def _sync_geometry(self) -> None:
        self.radius = max(6, self.rect.height // 2)
        self.track_left = self.rect.x + self.radius
        self.track_right = self.rect.right - self.radius

    def set_rect(self, rect: pygame.Rect) -> None:
        self.rect = pygame.Rect(rect)
        self._sync_geometry()

    def set_value(self, value) -> bool:
        value = max(self.min_value, min(self.max_value, value))
        if self.step:
            value = self.min_value + round((value - self.min_value) / self.step) * self.step
            value = min(value, self.max_value)
        changed = value != self.value
        self.value = value
        return changed

    def _update_from_x(self, x: int) -> bool:
        self._sync_geometry()
        span = self.track_right - self.track_left
        ratio = (x - self.track_left) / span if span > 0 else 0
        raw = self.min_value + ratio * (self.max_value - self.min_value)
        changed = self.set_value(raw)
        if changed and self.on_change is not None:
            self.on_change(self.value)
        return changed

    def handle_event(self, event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.dragging = True
                return self._update_from_x(event.pos[0])

        elif event.type == pygame.MOUSEMOTION and self.dragging:
            return self._update_from_x(event.pos[0])

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False

        return False

    def draw(self, surface) -> None:
        th = _resolve_theme(self.theme)
        self._sync_geometry()
        span = self.track_right - self.track_left
        value_range = self.max_value - self.min_value
        ratio = (self.value - self.min_value) / value_range if value_range else 0
        handle_x = round(self.track_left + ratio * span)
        cy = self.rect.centery

        track = pygame.Rect(self.track_left, cy - 3, span, 6)
        filled = pygame.Rect(self.track_left, cy - 3, max(0, handle_x - self.track_left), 6)
        draw_aa_rounded_rect(surface, track, fill_color=th.track_bg, radius=3)
        if filled.width > 0:
            draw_aa_rounded_rect(surface, filled, fill_color=th.accent, radius=3)

        draw_aa_circle(surface, (handle_x, cy), max(4, self.radius - 2), th.accent)
        draw_aa_circle(surface, (handle_x, cy), max(2, self.radius - 6), th.panel_bg)
