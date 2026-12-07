"""Procedural sound effects and the Korobeiniki music (headless)."""

from typing import NoReturn, cast

import pygame
import pytest

from py_tetris.audio import (
    _B1,
    _B2,
    _B_BRIDGE,
    _B_CLIMAX,
    _B_RUN,
    _B_RUN2,
    _B_WALKDOWN,
    _BRIDGE,
    _CLIMAX,
    _P1,
    _P2,
    _RUN,
    _RUN2,
    _WALKDOWN,
    MUSIC_BEAT,
    THEME_A,
    THEME_BASS,
    Music,
    Sounds,
    _tone,
    note_freq,
    render_melody,
    render_voices,
)

# --- sound effects ----------------------------------------------------------------


def test_tone_renders_valid_pcm() -> None:
    data = _tone(440.0, 100, 0.5)
    assert len(data) == 2 * (22050 * 100 // 1000)
    assert _tone(440.0, 100, 0.5) == data  # deterministic


def test_sounds_build_without_mixer() -> None:
    s = Sounds.build()  # headless: no mixer -> no sounds, no crash
    s.play("move")


def test_sounds_disabled_plays_nothing() -> None:
    s = Sounds(enabled=False)
    s.play("move")


# --- mixer paths (fake mixer, headless) ------------------------------------------


class _FakeChannel:
    def __init__(self) -> None:
        self.stopped = 0

    def stop(self) -> None:
        self.stopped += 1


class _FakeSound:
    def __init__(self, buffer: bytes | None = None) -> None:
        self.buffer = buffer
        self.played: list[int] = []

    def play(self, loops: int = 0) -> _FakeChannel:
        self.played.append(loops)
        return _FakeChannel()


def _fake_mixer(monkeypatch: pytest.MonkeyPatch, rate: int = 22050) -> None:
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: (rate, -16, 1, 512))
    monkeypatch.setattr(pygame.mixer, "Sound", _FakeSound)


def test_sounds_build_with_fake_mixer(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_mixer(monkeypatch)
    s = Sounds.build()
    assert set(s.tones) == {
        "move",
        "rotate",
        "drop",
        "hold",
        "hard",
        "clear",
        "tetris",
        "tspin",
        "over",
    }
    assert all(isinstance(t, _FakeSound) for t in s.tones.values())
    s.play("move")
    assert cast(_FakeSound, s.tones["move"]).played == [0]
    # muted: nothing plays
    muted = Sounds(enabled=False, tones=dict(s.tones))
    muted.play("rotate")
    assert cast(_FakeSound, muted.tones["rotate"]).played == []


def test_music_start_play_stop_with_fake_mixer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fake_mixer(monkeypatch, rate=800)  # low rate: render_voices stays fast
    m = Music()
    m.start()
    assert len(m.sounds) == 2  # lead + bass
    assert all(isinstance(snd, _FakeSound) for snd in m.sounds)
    m.play()
    m.stop()
    m.start()  # idempotent: the voices are already rendered
    assert len(m.sounds) == 2


def test_audio_swallows_mixer_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_sound(*_args: object, **_kwargs: object) -> NoReturn:
        raise pygame.error("no device")

    monkeypatch.setattr(pygame.mixer, "get_init", lambda: (800, -16, 1, 512))
    monkeypatch.setattr(pygame.mixer, "Sound", broken_sound)
    s = Sounds.build()  # must not raise
    assert s.tones == {}
    s.play("move")  # no-op
    m = Music()
    m.start()  # must not raise
    assert m.sounds == []
    m.play()
    m.stop()


# --- music ------------------------------------------------------------------------


def test_note_freq_reference_values() -> None:
    assert note_freq("A4") == pytest.approx(440.0)
    assert note_freq("E5") == pytest.approx(659.255, rel=1e-3)
    assert note_freq("C5") == pytest.approx(523.251, rel=1e-3)
    assert note_freq("G4") == pytest.approx(392.0, rel=1e-3)
    assert note_freq("B4") == pytest.approx(493.883, rel=1e-3)
    # an octave up doubles the frequency
    assert note_freq("E4") == pytest.approx(note_freq("E5") / 2)


def test_render_melody_rest_is_silence() -> None:
    data = render_melody((("R", 1), ("E5", 1)), 0.1, rate=8000)
    assert len(data) == 2 * 2 * 800  # two beats, 16-bit
    first_beat = data[:1600]
    assert first_beat == b"\x00" * 1600
    second_beat = data[1600:]
    peak = max(
        abs(int.from_bytes(second_beat[i : i + 2], "little", signed=True))
        for i in range(0, len(second_beat), 2)
    )
    assert peak > 0


def test_theme_a_is_well_formed() -> None:
    # transcription of tmp/korobeiniki_score_transcribed.txt:
    # (P1+P2) x4 + bridge + G5 climax + runs x4 + walkdown = 380 beats
    assert sum(b for _, b in _P1) == 32
    assert sum(b for _, b in _P2) == 32
    assert sum(b for _, b in _BRIDGE) == 56
    assert sum(b for _, b in _CLIMAX) == 8
    assert sum(b for _, b in _RUN) == 32
    assert sum(b for _, b in _RUN2) == 32
    assert sum(b for _, b in _WALKDOWN) == 60
    assert sum(beats for _, beats in THEME_A) == 380.0
    # the 64-beat phrase P1+P2 opens the piece and repeats 4 times
    assert THEME_A[: len(_P1) + len(_P2)] == _P1 + _P2
    assert THEME_A[len(_P1) + len(_P2) : 2 * (len(_P1) + len(_P2))] == _P1 + _P2
    for name, _ in THEME_A:
        if name != "R":
            note_freq(name)  # must not raise
    assert THEME_A[0][0] == "E5"  # opens on the accented high E
    assert THEME_A[-1][0] == "G4"  # ends on the walkdown's final G


def test_theme_bass_is_well_formed() -> None:
    # the bass is the score's lower voice; each section matches its
    # lead section's length so the voices stay in sync
    assert sum(b for _, b in _B1) == 32
    assert sum(b for _, b in _B2) == 32
    assert sum(b for _, b in _B_BRIDGE) == 56
    assert sum(b for _, b in _B_CLIMAX) == 8
    assert sum(b for _, b in _B_RUN) == 32
    assert sum(b for _, b in _B_RUN2) == 32
    assert sum(b for _, b in _B_WALKDOWN) == 60
    assert sum(beats for _, beats in THEME_BASS) == 380.0
    # same statement structure as THEME_A: phrase x4, bridge, climax,
    # runs x4, walkdown
    assert THEME_BASS[: len(_B1) + len(_B2)] == _B1 + _B2
    assert THEME_BASS[len(_B1) + len(_B2) : 2 * (len(_B1) + len(_B2))] == _B1 + _B2
    for name, _ in THEME_BASS:
        if name != "R":
            assert note_freq(name) < note_freq("C4")  # stays under the lead
    assert THEME_BASS[0][0] == "R"  # enters after the lead's first two beats
    assert THEME_BASS[-1][0] == "R"  # walkdown rests: the lead is already the bass


def test_render_melody_bass_mix() -> None:
    lead = (("R", 2), ("E5", 2))
    bass = (("B3", 4),)
    data = render_melody(lead, 0.1, rate=8000, bass=bass)
    # covers the full 4 beats (per-note rounding allows a few samples)
    assert abs(len(data) / 2 - 4 * 800) < 50
    assert data == render_melody(lead, 0.1, rate=8000, bass=bass)  # deterministic
    # where the lead rests, only the bass sounds: not silent
    first_beat = data[:1600]
    peak = max(
        abs(int.from_bytes(first_beat[i : i + 2], "little", signed=True))
        for i in range(0, len(first_beat), 2)
    )
    assert peak > 0
    # without a bass the output is the lead alone (unchanged behavior)
    assert render_melody(lead, 0.1, rate=8000) == render_melody(
        lead, 0.1, rate=8000, bass=None
    )
    # a loud mix is clamped to the 16-bit range, not lost
    mono = render_melody(lead, 0.1, rate=8000, vol=0.9, bass=bass, bass_vol=0.9)
    samples = [
        int.from_bytes(mono[i : i + 2], "little", signed=True)
        for i in range(0, len(mono), 2)
    ]
    assert max(samples) == 32767


def test_theme_render_with_bass_deterministic() -> None:
    a = render_melody(THEME_A, MUSIC_BEAT, rate=8000, bass=THEME_BASS)
    assert a == render_melody(THEME_A, MUSIC_BEAT, rate=8000, bass=THEME_BASS)
    # covers the full 380 beats (per-note rounding allows a few samples)
    expected = 8000 * MUSIC_BEAT * 380
    assert abs(len(a) / 2 - expected) < 200


def test_render_voices_length_aligned() -> None:
    # polyphonic playback: lead and bass are separate buffers that must have
    # the SAME sample count, or their independent play(-1) loops drift apart
    bufs = render_voices(rate=8000)
    assert len(bufs) == 2  # lead + bass
    lens = {len(b) for b in bufs}
    assert len(lens) == 1  # length-aligned
    # covers the full 380 beats (a few samples of rounding slack)
    expected = 8000 * MUSIC_BEAT * 380
    assert abs(lens.pop() / 2 - expected) < 200


def test_music_start_play_stop_without_mixer() -> None:
    m = Music()
    m.start()
    m.play()
    m.stop()
    m.start()  # idempotent
    m.play()
    m.stop()
