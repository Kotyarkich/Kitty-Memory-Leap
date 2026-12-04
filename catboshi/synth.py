# -*- coding: utf-8 -*-
"""Процедурные чиптюн-звуки (чистый Python, wave). Все ассеты оригинальные."""
import math
import os
import random
import struct
import wave

SR = 22050


def _tone(freq, dur, wave_t="sq", vol=0.4, slide=0.0, decay=True):
    n = int(SR * dur)
    out = []
    ph = 0.0
    rnd = random.Random(1)
    for i in range(n):
        f = freq + slide * (i / float(n))
        ph += f / SR
        fr = ph % 1.0
        if wave_t == "sq":
            v = 1.0 if fr < 0.5 else -1.0
        elif wave_t == "tri":
            v = 4 * abs(fr - 0.5) - 1
        elif wave_t == "noise":
            v = rnd.uniform(-1, 1)
        else:
            v = math.sin(2 * math.pi * fr)
        env = (1.0 - i / float(n)) if decay else 1.0
        if i < 80:
            env *= i / 80.0
        out.append(v * vol * env)
    return out


def _seq(parts):
    r = []
    for p in parts:
        r += p
    return r


def _write(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32000)) for s in samples))


def _music():
    """Новый быстрый chiptune-loop: арпеджио памяти и мягкие системные бипы."""
    bpm = 172.0
    step = 60.0 / bpm / 2
    bass = [82, 82, 110, 82, 98, 98, 123, 98]
    lead = [659, 784, 988, 784, 740, 880, 1047, 880, 587, 740, 880, 740, 659, 784, 988, 1175,
            659, 784, 1047, 784, 740, 880, 1175, 880, 587, 740, 988, 740, 659, 784, 1047, 784]
    n = int(SR * step * 32)
    buf = [0.0] * n
    for i in range(32):
        off = int(SR * step * i)
        if i % 4 in (0, 2):
            for k, s in enumerate(_tone(62, 0.10, "sin", 0.45, slide=-18)):
                if off + k < n:
                    buf[off + k] += s
        if i % 4 == 3:
            for k, s in enumerate(_tone(0, 0.025, "noise", 0.11)):
                if off + k < n:
                    buf[off + k] += s
        b = bass[(i // 4) % 8]
        for k, s in enumerate(_tone(b, step * 1.8, "tri", 0.22)):
            if off + k < n:
                buf[off + k] += s
        for k, s in enumerate(_tone(lead[i], step * 0.58, "sq", 0.11, slide=8)):
                if off + k < n:
                    buf[off + k] += s
        if i % 8 == 6:
            for k, s in enumerate(_tone(1320, 0.045, "sin", 0.10)):
                if off + k < n:
                    buf[off + k] += s
    return buf


def _stage_music(boss=False, movement=0):
    step = 60 / ((150 if boss else 106) + movement * 6) / 4
    samples = [0.0] * int(SR * step * 64)
    roots = (55, 65.41, 73.42, 49) if boss else (65.41, 55, 58.27, 49)
    notes = (0, 7, 12, 3, 10, 7, 15, 12) if boss else (0, 7, 10, 14, 12, 10, 7, 3)
    for i in range(64):
        start = int(i * step * SR)
        root = roots[(i // 16 + movement) % 4] * 2 ** (movement / 12)
        parts = [_tone(root * 4 * 2 ** (notes[(i + movement * 3) % 8] / 12), step * .8, "tri", .12)]
        if i % (2 if boss else 4) == 0:
            parts.append(_tone(root, step * 1.8, "sq" if boss else "sin", .15))
        if i % 8 == 0:
            parts.append(_tone(82, .10, "sin", .32, slide=-51))
        if i % 8 == 4:
            parts.append(_tone(200, .07, "noise", .16))
        for part in parts:
            for j, value in enumerate(part[:len(samples) - start]):
                samples[start + j] += value
    return samples


def make_campaign_score(folder):
    """Compose one deterministic loop per screen at build time."""
    from .config import LEVELS, SECRET_LEVEL, ENTK_LEVEL, is_boss

    for screen in (*range(1, LEVELS + 1), SECRET_LEVEL, ENTK_LEVEL):
        rng = random.Random(9100 + screen)
        boss = is_boss(screen) or screen == ENTK_LEVEL
        step = 15 / rng.randint(140 if boss else 94, 172 if boss else 126)
        samples = [0.0] * int(64 * step * SR)
        root = 55 * 2 ** (rng.randint(0, 9) / 12)
        progression = rng.choice(((0, 3, 8, 7), (0, 5, 3, 10), (0, 8, 3, 5), (0, 10, 5, 7)))
        motif = rng.sample((0, 2, 3, 5, 7, 10, 12, 14, 15, 19), 8)
        accents = rng.sample(range(1, 8), 4)
        for i in range(64):
            offset = int(i * step * SR)
            bass = root * 2 ** (progression[i // 16] / 12)
            note = motif[(i + i // 16) % 8]
            parts = []
            if i % 8 in accents or i % 4 == 0:
                parts.append(_tone(bass * 4 * 2 ** (note / 12), step * .85, "sq" if boss else "tri", .13))
            if i % (2 if boss else 4) == 0:
                parts.append(_tone(bass, step * 1.8, "tri", .22))
            if i % 8 in (0, 4):
                parts.append(_tone(85, .09, "sin", .28, slide=-47))
            if boss and i % 8 in (2, 6):
                parts.append(_tone(0, .055, "noise", .12))
            for part in parts:
                for j, value in enumerate(part[:len(samples) - offset]):
                    samples[offset + j] += value
        _write(os.path.join(folder, f"score_{screen:02d}.wav"), samples)


def make_pressure_score(path, section):
    """Original boss loop with a four-beat pickup into a faster chip lead."""
    step = 15 / (164 + section * 9)
    root = 55 * 2 ** (section / 12)
    lead = (0, 7, 12, 14, 10, 12, 7, 3, 0, 7, 10, 14, 15, 14, 10, 7)
    samples = [0.0] * int(SR * step * 64)
    for beat in range(64):
        start = int(beat * step * SR)
        parts = [_tone(0, .035, "noise", .06)] if beat % 2 else [_tone(98, .09, "sin", .21, slide=-61)]
        if beat >= 4:
            note = lead[(beat - 4 + section * 2) % len(lead)]
            parts += [_tone(root * 4 * 2 ** (note / 12), step * .8, "sq", .10),
                      _tone(root * (1 if beat % 8 < 4 else 1.5), step * .96, "tri", .17)]
        elif beat in (0, 2, 3):
            parts.append(_tone(root * 3, step * .9, "tri", .21, slide=beat * 25))
        for part in parts:
            for i, sample in enumerate(part[:len(samples) - start]):
                samples[start + i] += sample
    _write(path, samples)


def _fracture_score(final=False):
    frequencies = (55, 51.91, 58.27, 46.25) if final else (73.42, 61.74, 65.41, 55)
    return _seq([_tone(freq, 2.4, "tri", .24, slide=-2) for freq in frequencies])


SOUNDS = {
    "music_manir": lambda: _stage_music(True, 6),
    "manir_roar": lambda: _seq([_tone(87, .25, "sq", .45, slide=-42), _tone(0, .15, "noise", .27)]),
    "music_root_eye": lambda: _stage_music(True, 5),
    "music_blackout": _fracture_score,
    "music_last_memory": lambda: _seq([_tone(f, 1.8, "sin", .2, slide=-1.5) for f in (73.42, 82.41, 61.74, 58.27)]),
    "music_corrupt_final": lambda: _fracture_score(True),
    "music_afterglow": lambda: _stage_music(False, 2),
    "boss_collapse": lambda: [a + b for a, b in zip(
        _tone(102, .27, "sin", .65, slide=-61), _tone(0, .27, "noise", .27))],
    "boss_disintegrate": lambda: _seq([
        _tone(760 - i * 49, .046, "sq" if i % 3 else "noise", .31 - i * .019, slide=-203)
        for i in range(11)
    ] + [_tone(89, .42, "sin", .36, slide=-63)]),
    "disk_launch": lambda: _seq([_tone(145, .065, "tri", .36, slide=250),
                                  _tone(720, .12, "tri", .25, slide=-410)]),
    "tape_memory": lambda: _seq([_tone(780, .045, "noise", .22),
                                     _tone(98, .21, "sine", .16), _tone(240, .22, "noise", .10)]),
    "disk_ping": lambda: _seq([_tone(980, .037, "tri", .34, slide=-110), _tone(562, .095, "sin", .29, slide=-260)]),
    "disk_break": lambda: _seq([_tone(1200, .045, "noise", .28), _tone(420, .12, "noise", .19)]),
    "glass": lambda: _seq([_tone(1700, .04, "noise", .39), _tone(340, .13, "noise", .28)]),
    "rupture": lambda: _seq([
        _tone(0, .047, "noise", .60) if i % 3 == 0 else
        _tone(680 - i * 64, .034, "sq", .48, slide=-130)
        for i in range(9)
    ]),
    "signal_break": lambda: _seq([_tone(147, .06, "sq", .14, slide=-100), _tone(0, .07, "noise", .13)]),
    "entk_troll": _music,
    "music_ambient": _stage_music,
    "music_boss": lambda: _stage_music(True),
    **{f"music_room_{i}": (lambda i=i: _stage_music(movement=i)) for i in range(1, 5)},
    **{f"music_fight_{i}": (lambda i=i: _stage_music(True, i)) for i in range(1, 4)},
    "jump": lambda: _tone(300, 0.12, "sq", 0.3, slide=380),
    "djump": lambda: _tone(450, 0.12, "sq", 0.3, slide=500),
    "boost": lambda: _tone(400, 0.25, "sq", 0.3, slide=900),
    "shoot": lambda: _tone(900, 0.06, "sq", 0.18, slide=-500),
    "death": lambda: _seq([_tone(500, 0.15, "sq", 0.35, slide=-350), _tone(160, 0.3, "noise", 0.3)]),
    "save": lambda: _seq([_tone(660, 0.08, "sq", 0.3), _tone(880, 0.08, "sq", 0.3), _tone(1320, 0.15, "sq", 0.3)]),
    "key": lambda: _seq([_tone(f, 0.09, "sq", 0.3) for f in (523, 659, 784, 1046)]),
    "gate": lambda: _tone(200, 0.5, "tri", 0.4, slide=400),
    "orb": lambda: _tone(700, 0.1, "sin", 0.35, slide=300),
    "hit": lambda: _tone(180, 0.05, "noise", 0.25),
    "enemy_dead": lambda: _tone(300, 0.2, "noise", 0.3, slide=-200),
    "boss_hit": lambda: _seq([_tone(0, .024, "noise", .25), _tone(175, .095, "tri", .42, slide=-106)]),
    "boss_dead": lambda: _seq([_tone(200 - i * 12, 0.1, "noise", 0.4) for i in range(10)]),
    "boss_phase": lambda: _seq([_tone(f, 0.10, "sq", 0.26, slide=60) for f in (330, 440, 660, 880)]),
    "boss_wave": lambda: _seq([_tone(220, 0.16, "sin", 0.28, slide=180), _tone(440, 0.12, "sin", 0.16, slide=-90)]),
    "boss_ring": lambda: _seq([_tone(620, 0.07, "tri", 0.18, slide=-160), _tone(740, 0.08, "tri", 0.16, slide=-260)]),
    "boss_rain": lambda: _tone(150, 0.22, "noise", 0.24, slide=180),
    "boom": lambda: _tone(80, 0.25, "noise", 0.45, slide=-40),
    "warn": lambda: _seq([_tone(880, 0.06, "sq", 0.2), _tone(0.1, 0.03, "sq", 0.0), _tone(880, 0.06, "sq", 0.2)]),
    "laser": lambda: _tone(1200, 0.25, "sq", 0.25, slide=-900),
    "crumble": lambda: _tone(120, 0.15, "noise", 0.2),
    "cat": lambda: _seq([_tone(600, 0.1, "tri", 0.4, slide=300), _tone(900, 0.2, "tri", 0.4, slide=-400)]),
    "level_done": lambda: _seq([_tone(f, 0.1, "sq", 0.3) for f in (392, 523, 659, 784)]),
    "menu": lambda: _tone(500, 0.04, "sq", 0.2),
    "error": lambda: _seq([_tone(440, 0.15, "sq", 0.3), _tone(330, 0.3, "sq", 0.3)]),
    "music": _music,
}


def make_all(outdir, only_missing=True):
    os.makedirs(outdir, exist_ok=True)
    made = []
    for name, fn in SOUNDS.items():
        p = os.path.join(outdir, name + ".wav")
        if only_missing and os.path.exists(p):
            continue
        _write(p, fn())
        made.append(name)
    return made


def make_one(path, name):
    _write(path, SOUNDS[name]())
