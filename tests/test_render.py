"""Headless rendering: full-frame draws and the animated background."""

import random

import pygame

from py_tetris.background import Background
from py_tetris.constants import CLEAR_FLASH_DURATION, HEIGHT, WIDTH
from py_tetris.game import Game
from py_tetris.render import draw


def test_render_frames_headless() -> None:
    pygame.init()
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        fonts = {
            "tiny": pygame.font.Font(None, 16),
            "small": pygame.font.Font(None, 20),
            "med": pygame.font.Font(None, 30),
            "big": pygame.font.Font(None, 40),
            "huge": pygame.font.Font(None, 64),
        }
        g = Game(mode="demo", highscore=0)
        bg = Background(WIDTH, HEIGHT)
        draw(screen, g, fonts, bg)
        g.mode = "human"
        draw(screen, g, fonts, bg)
        g.last_cleared = 2
        g.clear_flash = CLEAR_FLASH_DURATION
        draw(screen, g, fonts, bg)  # with the line-clear flash
        g.paused = True
        draw(screen, g, fonts, bg)
        g.over = True
        draw(screen, g, fonts, bg)
        pygame.display.flip()
    finally:
        pygame.quit()


def test_render_mode_displays_and_overlays() -> None:
    """The sidebar mode displays and overlay branches not hit by the basic
    frame test: sprint/ultra info rows, TIME UP, YOU WIN, T-SPIN/COMBO flash."""
    pygame.init()
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        fonts = {
            "tiny": pygame.font.Font(None, 16),
            "small": pygame.font.Font(None, 20),
            "med": pygame.font.Font(None, 30),
            "big": pygame.font.Font(None, 40),
            "huge": pygame.font.Font(None, 64),
        }
        # sprint: LINES n/20 display, drawn without a background
        g = Game(game_mode="sprint", highscore=0)
        g.lines = 7
        draw(screen, g, fonts)
        # ultra: TIME display, then the TIME UP overlay
        u = Game(game_mode="ultra", highscore=0)
        u.time_left = 75.0
        draw(screen, u, fonts)
        u.over = True
        draw(screen, u, fonts)
        # the win overlay
        w = Game(highscore=0)
        w.won = True
        w.over = True
        draw(screen, w, fonts)
        # line-clear flash with the T-SPIN and COMBO labels
        f = Game(highscore=0)
        f.last_cleared = 2
        f.clear_flash = CLEAR_FLASH_DURATION
        f.last_tspin = "full"
        f.combo = 3
        draw(screen, f, fonts)
        # hold panel: preview + the locked-out dim overlay
        h = Game(highscore=0)
        h.held_kind = "T"
        h.can_hold = False
        draw(screen, h, fonts)
        pygame.display.flip()
    finally:
        pygame.quit()


def test_background_animates() -> None:
    pygame.init()
    try:
        bg = Background(WIDTH, HEIGHT, rng=random.Random(42))
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        screen.fill((0, 0, 0))
        bg.draw(screen)
        first = screen.copy()
        for _ in range(120):  # ~2 s of frames
            bg.update(16.7)
            screen.fill((0, 0, 0))
            bg.draw(screen)
        diff = sum(
            1
            for x in range(0, WIDTH, 5)
            for y in range(0, HEIGHT, 5)
            if screen.get_at((x, y))[:3] != first.get_at((x, y))[:3]
        )
        assert diff > 40  # the backdrop visibly moves
    finally:
        pygame.quit()


def test_background_deterministic_with_seed() -> None:
    def frame() -> bytes:
        bg = Background(WIDTH, HEIGHT, rng=random.Random(7))
        for _ in range(30):
            bg.update(16.7)
        s = pygame.display.set_mode((WIDTH, HEIGHT))
        s.fill((0, 0, 0))
        bg.draw(s)
        return pygame.image.tostring(s, "RGB")

    pygame.init()
    try:
        assert frame() == frame()
    finally:
        pygame.quit()


def test_background_wraps_offscreen_drifters() -> None:
    pygame.init()
    try:
        bg = Background(WIDTH, HEIGHT, rng=random.Random(1))
        for _ in range(3600):  # ~60 s at 60 fps
            bg.update(16.7)
        for d in bg._drifters:
            assert -60 <= d.y < HEIGHT + 60
    finally:
        pygame.quit()
