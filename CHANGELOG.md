# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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