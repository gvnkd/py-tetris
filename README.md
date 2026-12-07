# Py Tetris

[![CI](https://github.com/gvnkd/py-tetris/actions/workflows/ci.yml/badge.svg)](https://github.com/gvnkd/py-tetris/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Tetris in Python (pygame), run and developed via a Nix flake.

The game starts in **demo mode** (an autoplay bot plays at a human-like
pace). Pick a mode to take over: **MARATHON** (endless), **SPRINT**
(first to 20 lines) or **ULTRA** (2 minutes, level 5) — the sidebar
buttons start/restart in human mode.

## Features

- Full SRS rotation with wall kicks, 7-bag randomizer, ghost piece
- Hold, lock delay with move/rotate resets, DAS/ARR key repeat
- Guideline scoring: T-spins (full/mini), back-to-back, combos
- Game modes: marathon / sprint / ultra
- Persistent high score (`~/.config/py-tetris/highscore`)
- Procedural sound effects and the Korobeiniki ("The Peddlers") theme
  with a bass line — no audio assets, everything is generated at startup
- Depth-2 lookahead demo bot with hold usage
- Installed as a desktop app (`py-tetris.desktop` + icon)

## Run

```sh
nix run .#
```

Or, with any Python ≥ 3.10 (pygame is the only dependency):

```sh
pip install .
py-tetris
```

## Controls

| Key | Action |
| --- | --- |
| Left / Right | move |
| Down | soft drop |
| Up / X | rotate clockwise |
| Z | rotate counter-clockwise |
| Space | hard drop |
| C | hold piece |
| M | mute / unmute sounds and music |
| P | pause |
| R | restart (after game over) / start a human marathon in demo mode |
| Q | quit |

Held keys auto-repeat with DAS/ARR timing (170 ms delay, 50 ms rate).

## Develop

```sh
nix develop .#          # python3, pygame, pytest, mypy, ruff, pre-commit; PYTHONPATH=src set
python3 -m py_tetris    # run the game (live editing)
python3 -m pytest tests -v
python3 -m mypy         # strict type check, src + tests (config in pyproject.toml)
ruff check . && ruff format .   # lint + format (or: nix fmt)
pre-commit install      # optional: run the ruff hooks on commit
```

Hermetic test run (what CI does):

```sh
nix flake check .#
```

## Layout

- `src/py_tetris/` — the package: `constants` (pure board/timing values),
  `pieces` (shapes + SRS), `layout` (the pygame mode-button rects), `audio`
  (SFX + Korobeiniki music), `highscore`, `game` (logic + bot, no pygame),
  `input` (DAS/ARR), `render`, `app` (entry point)
- `src/py_tetris/py.typed` — PEP 561 marker; the package is fully typed
- `tests/` — headless pytest suite (102 cases) split by area; `conftest.py`
  forces the dummy SDL drivers, `helpers.py` holds the shared builders
- `pyproject.toml` — PEP 621 metadata, entry point, mypy / ruff / pytest /
  coverage config; the version is read dynamically from `py_tetris.__version__`
- `flake.nix` — packages/app/devShell/checks (pytest+cov, mypy, ruff),
  pinned to nixos-26.05 (see `flake.lock`)
- `py-tetris.desktop` + `icons/` — desktop entry and hicolor icons
- `tmp/` — reference material for the music transcription (gitignored)

## License

MIT — see [LICENSE](LICENSE).