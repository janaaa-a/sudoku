"""
widgets.py

Small pygame UI controls (pygame has none built in): Button, Selector and
Slider, plus a draw_text helper.

Every control has the same two methods:

    handle_event(event) -> bool    feed it every pygame event; returns True when
                                   the control fired or its value changed
    draw(surface)                  draw the control in its current state

Example:

    start = Button(pygame.Rect(20, 20, 120, 40), "Start", on_click=do_start)
    level = Selector(pygame.Rect(20, 80, 300, 36), ["Easy", "Medium", "Hard"])
    speed = Slider(pygame.Rect(20, 130, 300, 24), 1, 10, value=5, step=1)

    for event in pygame.event.get():
        for control in (start, level, speed):
            control.handle_event(event)
"""

from __future__ import annotations

import pygame

TEXT_COLOR = (30, 30, 30)
ACCENT_COLOR = (25, 118, 210)         # main color of buttons and selections
HOVER_COLOR = (66, 153, 235)          # button under the mouse
PRESSED_COLOR = (13, 84, 156)         # button being held down
DISABLED_COLOR = (190, 190, 190)
LIGHT_HOVER_COLOR = (225, 238, 252)   # selector segment under the mouse
BORDER_COLOR = (150, 150, 150)
TRACK_COLOR = (205, 205, 205)

_font_cache: dict[int, pygame.font.Font] = {}


def _get_font(size: int) -> pygame.font.Font:
    """Return a font of the given size, creating it only the first time."""
    if size not in _font_cache:
        pygame.font.init()
        _font_cache[size] = pygame.font.Font(None, size)
    return _font_cache[size]


def draw_text(surface, text, pos, size=24, color=TEXT_COLOR, anchor="topleft"):
    """
    Draw `text` on `surface` and return the rectangle it occupies.

    `anchor` says which point of the text sits at `pos`: "topleft", "center",
    "midtop", "midleft", "topright", and so on (any pygame.Rect attribute).
    """
    image = _get_font(size).render(str(text), True, color)
    rect = image.get_rect(**{anchor: pos})
    surface.blit(image, rect)
    return rect


class Button:
    """A clickable rectangle with a text label."""

    def __init__(self, rect, label, on_click=None, enabled=True):
        """
        on_click : function called with no arguments when the button is clicked.
        enabled  : a disabled button is greyed out and ignores clicks.
        """
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = enabled
        self.hover = False       # mouse is over the button
        self.pressed = False     # mouse button went down on it and is still held

    def handle_event(self, event) -> bool:
        """
        Track hover and press state. A click counts when the mouse button is
        pressed AND released over the button; releasing elsewhere cancels it.
        Returns True when the click fired.
        """
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.enabled and self.rect.collidepoint(event.pos):
                self.pressed = True

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            fired = (self.pressed and self.enabled
                     and self.rect.collidepoint(event.pos))
            self.pressed = False
            if fired and self.on_click is not None:
                self.on_click()
            return fired

        return False

    def draw(self, surface) -> None:
        """Draw the button, colored by its state (disabled, pressed, hover, normal)."""
        if not self.enabled:
            color = DISABLED_COLOR
        elif self.pressed:
            color = PRESSED_COLOR
        elif self.hover:
            color = HOVER_COLOR
        else:
            color = ACCENT_COLOR
        pygame.draw.rect(surface, color, self.rect, border_radius=6)

        text_color = (240, 240, 240) if not self.enabled else (255, 255, 255)
        draw_text(surface, self.label, self.rect.center, size=26,
                  color=text_color, anchor="center")


class Selector:
    """A row of options of which exactly one is selected (like radio buttons)."""

    def __init__(self, rect, options, index=0, on_change=None):
        """
        options   : list of label strings, shown as equal-width segments.
        index     : which option starts selected.
        on_change : function called as on_change(index, option) when the user
                    picks a different option.
        """
        self.rect = pygame.Rect(rect)
        self.options = list(options)
        self.index = index
        self.on_change = on_change
        self.hover_index = None   # segment under the mouse, if any

    @property
    def value(self):
        """The currently selected option."""
        return self.options[self.index]

    def _segment_at(self, pos):
        """Return the index of the segment under `pos`, or None if outside."""
        if not self.rect.collidepoint(pos):
            return None
        i = (pos[0] - self.rect.x) * len(self.options) // self.rect.width
        return min(i, len(self.options) - 1)

    def _segment_rect(self, i: int) -> pygame.Rect:
        """Pixel rectangle of segment i. Edges are rounded so segments tile exactly."""
        n = len(self.options)
        left = self.rect.x + round(i * self.rect.width / n)
        right = self.rect.x + round((i + 1) * self.rect.width / n)
        return pygame.Rect(left, self.rect.y, right - left, self.rect.height)

    def handle_event(self, event) -> bool:
        """Select the clicked segment. Returns True if the selection changed."""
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
        """Draw each segment (selected = filled, hovered = tinted) and an outline."""
        for i, option in enumerate(self.options):
            seg = self._segment_rect(i)
            if i == self.index:
                fill, text_color = ACCENT_COLOR, (255, 255, 255)
            elif i == self.hover_index:
                fill, text_color = LIGHT_HOVER_COLOR, TEXT_COLOR
            else:
                fill, text_color = (255, 255, 255), TEXT_COLOR
            pygame.draw.rect(surface, fill, seg)
            draw_text(surface, option, seg.center, size=24,
                      color=text_color, anchor="center")
            if i > 0:
                pygame.draw.line(surface, BORDER_COLOR, seg.topleft, seg.bottomleft)
        pygame.draw.rect(surface, BORDER_COLOR, self.rect, width=1, border_radius=4)


class Slider:
    """A horizontal slider the user drags to pick a number in a range."""

    def __init__(self, rect, min_value, max_value, value=None, step=None,
                 on_change=None):
        """
        min_value, max_value : ends of the range.
        value                : starting value (defaults to min_value).
        step                 : if given, the value snaps to min_value + k * step.
        on_change            : function called as on_change(value) when the
                               user changes the value.
        """
        self.rect = pygame.Rect(rect)
        self.min_value = min_value
        self.max_value = max_value
        self.step = step
        self.on_change = on_change
        self.dragging = False

        # The handle is a circle as tall as the slider. The track is inset by its
        # radius so the handle never sticks out of the rectangle at either end.
        self.radius = self.rect.height // 2
        self.track_left = self.rect.x + self.radius
        self.track_right = self.rect.right - self.radius

        self.value = min_value
        self.set_value(min_value if value is None else value)

    def set_value(self, value) -> bool:
        """
        Set the value from code: clamp it to the range and snap it to the step.
        Does not call on_change. Returns True if the stored value changed.
        """
        value = max(self.min_value, min(self.max_value, value))
        if self.step:
            value = self.min_value + round((value - self.min_value) / self.step) * self.step
            value = min(value, self.max_value)
        changed = value != self.value
        self.value = value
        return changed

    def _update_from_x(self, x: int) -> bool:
        """Convert a mouse x position into a value and apply it."""
        span = self.track_right - self.track_left
        ratio = (x - self.track_left) / span if span > 0 else 0
        raw = self.min_value + ratio * (self.max_value - self.min_value)
        changed = self.set_value(raw)
        if changed and self.on_change is not None:
            self.on_change(self.value)
        return changed

    def handle_event(self, event) -> bool:
        """
        Start dragging on a click inside the slider, follow the mouse while
        dragging (even if it leaves the rectangle), stop on release.
        Returns True if the value changed.
        """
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
        """Draw the track, the filled part up to the handle, and the handle."""
        span = self.track_right - self.track_left
        value_range = self.max_value - self.min_value
        ratio = (self.value - self.min_value) / value_range if value_range else 0
        handle_x = round(self.track_left + ratio * span)
        cy = self.rect.centery

        track = pygame.Rect(self.track_left, cy - 2, span, 4)
        filled = pygame.Rect(self.track_left, cy - 2, handle_x - self.track_left, 4)
        pygame.draw.rect(surface, TRACK_COLOR, track, border_radius=2)
        pygame.draw.rect(surface, ACCENT_COLOR, filled, border_radius=2)

        pygame.draw.circle(surface, ACCENT_COLOR, (handle_x, cy), self.radius - 2)
        pygame.draw.circle(surface, (255, 255, 255), (handle_x, cy), self.radius - 6)