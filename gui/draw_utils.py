"""
draw_utils.py

Anti-aliased drawing primitives and font caching for pygame-ce.

Rounded rectangles, circles, and soft shadows are rendered at 2x resolution
and downsampled with pygame.transform.smoothscale so edges stay crisp at any
window size.
"""

from __future__ import annotations

import pygame

_font_cache: dict[tuple[str | None, int], pygame.font.Font] = {}


def get_font(font_path: str | None, size: int) -> pygame.font.Font:
    """Return a cached Font for (font_path, size), rebuilding if pygame quit."""
    size = max(8, int(size))
    if not pygame.font.get_init():
        _font_cache.clear()
        pygame.font.init()
    key = (font_path, size)
    if key not in _font_cache:
        _font_cache[key] = pygame.font.Font(font_path, size)
    return _font_cache[key]


def clear_font_cache() -> None:
    _font_cache.clear()


def draw_aa_rounded_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill_color,
    radius: int = 8,
    border_color=None,
    border_width: int = 0,
) -> None:
    """Draw an anti-aliased rounded rectangle using 2x supersampling."""
    if rect.width <= 0 or rect.height <= 0:
        return
    scale = 2
    w, h = rect.width * scale, rect.height * scale
    tmp = pygame.Surface((w, h), pygame.SRCALPHA)
    r = min(radius * scale, w // 2, h // 2)

    if fill_color is not None:
        pygame.draw.rect(tmp, fill_color, (0, 0, w, h), border_radius=r)
    if border_color is not None and border_width > 0:
        pygame.draw.rect(
            tmp,
            border_color,
            (0, 0, w, h),
            width=max(1, border_width * scale),
            border_radius=r,
        )

    smooth = pygame.transform.smoothscale(tmp, (rect.width, rect.height))
    surface.blit(smooth, rect.topleft)


def draw_aa_circle(
    surface: pygame.Surface,
    center: tuple[int, int],
    radius: int,
    color,
) -> None:
    """Draw an anti-aliased filled circle using 2x supersampling."""
    if radius <= 0:
        return
    d = radius * 2
    scale = 2
    tmp = pygame.Surface((d * scale, d * scale), pygame.SRCALPHA)
    pygame.draw.circle(tmp, color, (radius * scale, radius * scale), radius * scale)
    smooth = pygame.transform.smoothscale(tmp, (d, d))
    surface.blit(smooth, (center[0] - radius, center[1] - radius))


def draw_soft_shadow(
    surface: pygame.Surface,
    rect: pygame.Rect,
    radius: int = 12,
    offset: tuple[int, int] = (0, 4),
    alpha: int = 24,
) -> None:
    """Draw a subtle soft drop shadow behind a card/panel."""
    if rect.width <= 0 or rect.height <= 0:
        return
    pad = 6
    shadow_rect = pygame.Rect(
        rect.x + offset[0] - pad // 2,
        rect.y + offset[1] - pad // 2,
        rect.width + pad,
        rect.height + pad,
    )
    draw_aa_rounded_rect(
        surface,
        shadow_rect,
        fill_color=(15, 23, 42, alpha),
        radius=radius + 2,
    )
