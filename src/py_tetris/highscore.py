"""High score persistence in ~/.config/py-tetris/highscore (XDG honored)."""

import logging
import os

_log = logging.getLogger(__name__)


def highscore_path() -> str:
    base = os.environ.get("XDG_CONFIG_HOME", "")
    if not base:
        base = os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "py-tetris", "highscore")


def load_highscore() -> int:
    try:
        with open(highscore_path(), encoding="utf-8") as f:
            return max(0, int(f.read().strip() or 0))
    except (OSError, ValueError):
        _log.debug("could not read high score", exc_info=True)
        return 0


def save_highscore(score: int) -> None:
    if score <= 0:
        return
    path = highscore_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # write-then-rename: a crash mid-write can never truncate the file
        tmp = f"{path}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(f"{score}\n")
        os.replace(tmp, path)
    except OSError:
        _log.debug("could not save high score", exc_info=True)
