# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.0] - 2026-12-07

### Added

- High score is persisted on quit too: a record made mid-game is no longer
  lost when the player exits before game over
- `nix fmt` support (flake `formatter` output = `ruff format`)
- Optional `.pre-commit-config.yaml` (local hooks running the devShell's
  ruff, so hooks and CI never drift in version)
- Coverage floor: `fail_under = 84` in the coverage config (CI now fails on
  coverage regressions)
- Tests: fake-mixer paths (Sounds build/play/mute, Music start/play/stop,
  mixer-error swallowing), XDG home fallback, save OSError swallowing,
  non-positive score no-op, render overlays (TIME UP / YOU WIN / T-SPIN /
  COMBO / hold dim / no-background), bot failure paths (re-plan when the
  planned piece locks mid-animation, blocked animated move, failed
  rotation/move in `play`), and the game's no-piece safety contract

### Changed

- `Sounds` keeps its tones in a `dict[SoundName, Sound]` keyed by a new
  `SoundName` Literal — replaces the `getattr`-based string lookup
- Music rendering is deferred until after the first frame is shown: startup
  no longer blocks ~0.5 s before the window appears (and a first-iteration
  mute is respected)
- High-score writes are atomic (temp file + `os.replace`)

## [1.1.0] - 2026-12-07

### Added

- MIT `LICENSE` and complete PEP 621 metadata (authors, license, readme,
  keywords, classifiers, project URLs)
- `ruff` for linting and formatting, enforced by a new hermetic
  `checks.ruff` in the flake (config in `pyproject.toml`)
- `src/py_tetris/py.typed` (PEP 561 marker) and `__version__` as the single
  source of truth for the version (`pyproject.toml` reads it dynamically)
- `CHANGELOG.md`
- Injectable RNG on `Game` (`rng=`), so bag draws are deterministic per
  instance; tests no longer seed the global RNG
- Test coverage reporting in CI (`pytest-cov`)

### Changed

- `Literal` types replace the stringly-typed game states (`mode`,
  `game_mode`, `last_tspin`, `last_action`, bot `phase`)
- pygame-dependent layout constants moved to `py_tetris/layout.py`;
  `constants`, `pieces`, `game`, `input` and `highscore` no longer import
  pygame at all
- mypy `--strict` now covers `tests/` as well as `src/`
- Test suite split from a single `test_tetris.py` into per-area modules with
  a shared `conftest.py` (headless SDL drivers) and `helpers.py`; test games
  are built with `highscore=0` so they never touch the real config
- Audio and high-score failures are logged (debug level) instead of being
  silently swallowed; `main()` guarantees `pygame.quit()` via try/finally and
  dropped the redundant `sys.exit()` / `random.seed()`
- Whole codebase formatted with `ruff format`

### Fixed

- `test_bot_uses_hold_when_beneficial` no longer depends on RNG state left
  over by earlier tests in the same run (it pins the lookahead piece)

## [1.0.0] - 2026-08-22

### Added

- Initial release: full SRS rotation with wall kicks, 7-bag randomizer,
  ghost piece, hold, lock delay with move/rotate resets, DAS/ARR input,
  guideline scoring (T-spins, back-to-back, combos), marathon/sprint/ultra
  modes, persistent high score, procedural sound effects and the
  Korobeiniki theme with a polyphonic bass line, animated background,
  depth-2 lookahead demo bot with hold usage and human-like pacing,
  desktop entry + icons, Nix flake (packages/app/devShell/hermetic checks)
  and GitHub Actions CI