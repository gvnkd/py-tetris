# Milestones

Baseline is M0 (done). Work top-down; each milestone should leave the game runnable via `nix run .#`.

## M0 — Baseline (done)

- [x] Single-file pygame Tetris: 7-bag randomizer, ghost piece, wall kicks, soft/hard drop, scoring + levels, pause, restart, game over
- [x] Nix flake: `packages`, `apps`, `devShells` (4 systems), nixpkgs pinned in `flake.lock`
- [x] Headless verification pattern established (`SDL_VIDEODRIVER=dummy`, see AGENTS.md)
- [x] Git repo, first commit, `.gitignore`, `.envrc`

## M1 — Core gameplay feel

- [x] Hold piece: `C`, one hold per piece, re-allowed after downward movement; HOLD panel in sidebar (dimmed while locked out)
- [x] Lock delay: 500ms while grounded, reset by move/rotate, capped at 15 resets (no infinite spin)
- [x] SRS wall kicks: full JLSTZ + I tables keyed by (from, to) rotation state, O never kicks
- [x] High score persistence: `~/.config/py-tetris/highscore` (XDG_CONFIG_HOME honored), BEST row in sidebar
- [x] Sound effects: procedural sine tones for move / rotate / soft+hard drop / line clear / tetris / game over; `M` mutes; BGM deliberately omitted (see M4)

## M2 — Engineering

- [x] Pytest suite for game logic (headless): bag fairness, wall kicks (incl. position fuzz), bounds, drops + scoring, line clears, score table, level-ups, gravity/pause, game over, full-game simulation, headless render — 35 tests in `tests/test_tetris.py`
- [x] Flake `checks` output: `checks.default` (pytest) and `checks.mypy` (`mypy --strict`), both green via `nix flake check`
- [x] CI: GitHub Actions (`.github/workflows/ci.yml`) — `nix build .#` + `nix flake check` on push/PR (active once the repo is pushed to GitHub)
- [x] Full type hints on `tetris.py`, mypy `--strict` clean
- [x] SRS-kick and lock-delay test cases (landed with M1)

## M3 — Nix polish (done)

- [x] Desktop entry + icon (`py-tetris.desktop`, hicolor 128/512 icons) installed into the package; `meta.desktopName` set
- [x] Pinned nixpkgs to **nixos-26.05 (stable)**: builds after `dontCheckRuntimeDeps = true` (pygame vs pygame-ce dist-name mismatch on stable); see AGENTS.md
- [x] README.md with run/develop instructions incl. the dead-local-cache workaround

## M5 — Refactor (done)

- [x] Split `tetris.py` into the `py_tetris` package (src layout): `constants`, `pieces`, `audio`, `highscore`, `game` (pure logic), `render`, `app` + `__main__`
- [x] PEP 621 `pyproject.toml` (setuptools backend, `py-tetris` console script, strict mypy + pytest config) replaces legacy `setup.py`; flake uses `pyproject = true`
- [x] Dev shell: `python3 -m py_tetris`, mypy available; all 68 tests + mypy green on the new layout

## M4 — Nice to have (done)

- [x] Autoplay demo bot on startup; click a mode button (or R/Enter) to take over; demo auto-restarts after game over
- [x] Background music: Korobeiniki / "The Peddlers" — full piece from the user's transcription (`tmp/korobeiniki_score_transcribed.txt`): phrase ×4, quarter-note bridge, held-G5 climax, run-throughs, walkdown ending; 380 beats ≈ 2min loop at ♩≈190; `M` mutes music too. (`35149.mid` turned out to be a different chromatic arrangement — not this melody.)
- [x] DAS/ARR: explicit key-hold timing via `AutoRepeat` (170 ms / 50 ms), replaces `pygame.key.set_repeat`
- [x] T-spin detection (3-corner rule, full/mini) + back-to-back ×1.5 + combo scoring, T-SPIN sound and on-board text
- [x] Line-clear flash (blinking white overlay on the cleared rows, 0.25s)
- [x] Smarter bot: depth-2 lookahead (top-8 placements × next piece) + hold usage; plays 1000+ line games
- [x] Game modes: MARATHON (endless, level-up) / SPRINT (20 lines, fixed level, "YOU WIN") / ULTRA (2 min countdown, level 5, "TIME UP")

## M6 — Cleanup (done)

- [x] Deduplicated line-clear logic into shared `stamp_cells` / `clear_lines` board helpers; `place_piece`, `Game.lock` and `Game._clear_lines` all build on them (was three drifting copies)
- [x] Dropped `dontCheckRuntimeDeps`: `pyproject` depends on `pygame` (the 26.05 dist name) so `pythonRuntimeDepsCheck` genuinely passes
- [x] Centered the PAUSED / GAME OVER overlay text (was drawn from its left edge)
- [x] Dedicated `hold` SFX instead of reusing the rotate tone
- [x] DevShell `shellHook` walks up to the `flake.nix` marker so `PYTHONPATH` resolves from any subdirectory (no longer `$(pwd)/src`)
- [x] Removed the dead-local-cache `--option substituters` workaround from README + memory (cache is reliable again)

## M7 — Music: bass line + polyphonic playback (done)

- [x] `THEME_BASS`: per-section bass tables (`_B1`/`_B2`/…) transcribed from the score's lower staff (the 4|/3| lines), dropped to octave 3, each matching its lead section's length (32/32/56/8/32/32/60 beats)
- [x] `render_melody(..., vol=, bass=, bass_vol=)`: independent per-voice amplitudes; square-wave lead mixed with a sine bass, clamped to 16-bit; lead-only output stays byte-identical to before
- [x] `render_voices(rate)`: renders lead + bass as **separate, length-aligned** mono buffers (padded to one common sample count so independent `play(-1)` loops never drift)
- [x] `Music` plays the voices **polyphonically** on separate mixer channels; levels via `LEAD_VOL`/`BASS_VOL`, tweakable at runtime with `Channel.set_volume`; `start`/`play`/`stop` interface unchanged
- [x] Walkdown bass rests (the lead is already the score's low voice there)
- [x] Tests: bass theme well-formedness (section sums, register under C4, statement structure), mix determinism, bass audible under lead rests, 16-bit clamping, polyphonic voice length-alignment

## M8 — Packaging & tooling polish (done)

- [x] MIT `LICENSE` + complete PEP 621 metadata (authors, license, readme, keywords, classifiers, `[project.urls]`); `license = "MIT"` SPDX string (setuptools ≥ 77)
- [x] Single-source version: `py_tetris.__version__` → `pyproject.toml` `dynamic` version; one `version` binding in `flake.nix` (kept in sync); git tags `v1.0.0`, `v1.1.0`
- [x] `py.typed` (PEP 561) + `[tool.setuptools.package-data]`
- [x] `ruff` lint + format (`pyproject.toml` config, devShell, hermetic `checks.ruff`, whole codebase formatted)
- [x] mypy `--strict` extended to `tests/` (`mypy_path = ["tests"]` for the shared helpers); test files that poke `game.piece` use a documented per-module `union-attr` disable
- [x] pygame-free logic layer: mode-button rects moved to `py_tetris/layout.py`; `constants`/`pieces`/`game`/`input`/`highscore` never import pygame
- [x] `Literal` types for `mode`/`game_mode`/`last_tspin`/`last_action`/bot `phase`; injectable `Game(rng=)` (tests seed instances, not the global RNG)
- [x] Tests split into per-area modules + `conftest.py` (SDL dummy drivers before any pygame import) + `helpers.py` (`pythonpath` pytest ini); games built with `highscore=0` (hermetic); fixed the latent RNG-order dependence in `test_bot_uses_hold_when_beneficial`
- [x] `pytest-cov` in the hermetic test check; `logging` (debug) for swallowed audio/high-score errors; `main()` try/finally `pygame.quit()`, no `sys.exit()`/`random.seed()`
- [x] `CHANGELOG.md` (Keep a Changelog), README badges + pip-install note, `.gitignore` build artifacts

## M9 — Post-review polish (done)

- [x] High score saved on quit as well (was only saved on the game-over transition — a mid-game record was lost)
- [x] `Sounds` → `dict[SoundName, Sound]` (new `SoundName` Literal; drops the `getattr` string lookup); `play()` type-checked
- [x] Music rendering deferred to after the first frame (startup no longer blocks ~0.5 s before the window shows; first-iteration mute respected)
- [x] Atomic high-score write (temp + `os.replace`)
- [x] Coverage floor `fail_under = 84` + tests for the fake-mixer paths, XDG home fallback, save-error swallowing, render overlays (TIME UP / YOU WIN / T-SPIN / COMBO / hold dim), bot failure paths (re-plan on mid-lock, blocked move, failed rotate/move in `play`), no-piece safety contract — 115 cases, audio/highscore/input/pieces/layout 100%, total 85%
- [x] `nix fmt` (flake `formatter` = ruff wrapped with the `format` subcommand) + `.pre-commit-config.yaml` (local hooks, `language: system`, no version drift) + `pre-commit` in the devShell
- [x] Release 1.2.0

## Backlog (ideas, not scheduled)

- Deeper bot: 3–4 piece lookahead, T-spin setup search, better hold strategy
- Music: chord voices under the lead (bass line landed in M7); per-section dynamics (piano/ff) like the score
- Official sprint gravity (fixed fast level) and per-line ultra scaling
- More modes (e.g. marathon level cap, "sudden death")
- Key remapping / config file
- Packaging: nixos module (desktop integration), AppImage or pip-installable wheel
