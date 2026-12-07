"""Window layout constants that need pygame (the sidebar mode-button rects).

Kept separate from `constants` so the pure-logic modules (game, pieces,
input, highscore) never import pygame.
"""

import pygame

from py_tetris.constants import SIDEBAR_INNER_W, SIDEBAR_X

MARATHON_RECT = pygame.Rect(SIDEBAR_X, 416, SIDEBAR_INNER_W, 28)
SPRINT_RECT = pygame.Rect(SIDEBAR_X, 450, SIDEBAR_INNER_W, 28)
ULTRA_RECT = pygame.Rect(SIDEBAR_X, 484, SIDEBAR_INNER_W, 28)
