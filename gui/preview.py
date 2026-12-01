"""
preview.py

Live theme preview and design-options screenshot generator.

Usage:
    python -m gui.preview --theme A          # live app starting in theme A (T cycles)
    python -m gui.preview --render-options   # render all 4 options + contact_sheet.png
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pygame

from benchmarks.boards import BOARDS
from .app import App
from .board_view import given_mask_from
from .draw_utils import get_font
from .theme import THEMES, THEME_ORDER, contrast_ratio


def check_theme_contrasts() -> list[str]:
    """Return any text/background pairs below 4.5:1 contrast."""
    issues = []
    for key, th in THEMES.items():
        pairs = [
            ("text on bg", th.text, th.bg),
            ("text_muted on bg", th.text_muted, th.bg),
            ("text on panel_bg", th.text, th.panel_bg),
            ("text_muted on panel_bg", th.text_muted, th.panel_bg),
            ("accent_text on accent", th.accent_text, th.accent),
            ("disabled_text on disabled_bg", th.disabled_text, th.disabled_bg),
            ("given_text on board_bg", th.given_text, th.board_bg),
            ("user_text on board_bg", th.user_text, th.board_bg),
            ("agent_text on board_bg", th.agent_text, th.board_bg),
            ("guess_text on board_bg", th.guess_text, th.board_bg),
            ("ok_text on panel_bg", th.ok_text, th.panel_bg),
            ("error_text on panel_bg", th.error_text, th.panel_bg),
        ]
        for label, fg, bg in pairs:
            ratio = contrast_ratio(fg, bg)
            if ratio < 4.5:
                issues.append(f"Theme {key} ({th.name}): {label} contrast={ratio:.2f} < 4.5")
    return issues


def render_all_options(out_dir: str = "design_options") -> Path:
    """Render menu, Mode 1 mid-solve, Mode 2 conflict, and a contact sheet."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    root = Path(out_dir)
    root.mkdir(parents=True, exist_ok=True)

    app = App()
    rendered: dict[str, list[pygame.Surface]] = {}

    for key in THEME_ORDER:
        app.set_theme(key)
        th = THEMES[key]
        opt_dir = root / f"option_{key}"
        opt_dir.mkdir(parents=True, exist_ok=True)

        # 1. Menu
        app.go_to("menu")
        app.step(16)
        menu_surf = app.surface.copy()
        pygame.image.save(menu_surf, str(opt_dir / "menu.png"))

        # 2. Mode 1 mid-solve (candidates on, at least one guess visible)
        app.go_to("mode1")
        app.step(16)
        m1 = app.current
        m1.puzzle = BOARDS["hard"][0][1]
        m1.board.set_grid(m1.puzzle, given_mask=given_mask_from(m1.puzzle))
        if not m1.show_cands:
            m1.toggle_candidates()
        m1.solve()
        for _ in range(len(m1.steps)):
            m1._advance()
            if m1.count_guesses >= 1:
                break
        app.step(16)
        m1_surf = app.surface.copy()
        pygame.image.save(m1_surf, str(opt_dir / "mode1_mid_solve.png"))

        # 3. Mode 2 with a conflict
        app.go_to("mode2")
        app.step(16)
        m2 = app.current
        m2.board.set_cell(0, 0, 5)
        m2.board.set_cell(0, 4, 5)
        m2.board.selected = (0, 4)
        m2._on_cell_changed()
        app.step(16)
        m2_surf = app.surface.copy()
        pygame.image.save(m2_surf, str(opt_dir / "mode2_conflict.png"))

        rendered[key] = [menu_surf, m1_surf, m2_surf]

    # Build contact sheet: 4 columns (options 0, A, B, C) x 3 rows (menu, mode1, mode2)
    thumb_w, thumb_h = 400, 272
    pad = 24
    header_h = 64
    cols = len(THEME_ORDER)
    rows = 3
    sheet_w = pad + cols * (thumb_w + pad)
    sheet_h = header_h + rows * (thumb_h + pad) + pad

    sheet = pygame.Surface((sheet_w, sheet_h))
    sheet.fill((236, 240, 245))
    title_font = get_font(THEMES["0"].ui_bold_font, 22)
    sub_font = get_font(THEMES["0"].ui_font, 14)

    for col_idx, key in enumerate(THEME_ORDER):
        th = THEMES[key]
        x = pad + col_idx * (thumb_w + pad)
        label_surf = title_font.render(f"Option {key}: {th.name}", True, (20, 25, 35))
        sheet.blit(label_surf, (x, 14))
        tag_surf = sub_font.render(th.tagline[:48], True, (80, 90, 105))
        sheet.blit(tag_surf, (x, 40))

        for row_idx, surf in enumerate(rendered[key]):
            y = header_h + row_idx * (thumb_h + pad)
            thumb = pygame.transform.smoothscale(surf, (thumb_w, thumb_h))
            sheet.blit(thumb, (x, y))
            pygame.draw.rect(sheet, (180, 190, 205), (x, y, thumb_w, thumb_h), width=1)

    contact_path = root / "contact_sheet.png"
    pygame.image.save(sheet, str(contact_path))
    pygame.quit()
    return contact_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview Sudoku GUI themes.")
    parser.add_argument("--theme", choices=THEME_ORDER, default="0", help="Starting theme")
    parser.add_argument("--render-options", action="store_true", help="Render PNG options & contact sheet")
    args = parser.parse_args()

    issues = check_theme_contrasts()
    if issues:
        for issue in issues:
            print("CONTRAST WARNING:", issue)
    else:
        print("All theme text contrast ratios >= 4.5:1.")

    if args.render_options:
        path = render_all_options()
        print(f"Rendered all options and contact sheet to {path}")
    else:
        App(theme_key=args.theme).run()


if __name__ == "__main__":
    main()
