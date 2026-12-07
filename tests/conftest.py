"""Shared pytest setup.

Forces the headless SDL drivers *before* any test module can import pygame
(pytest imports conftest.py first), so the whole suite runs without a
display or audio device.
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
