"""合成 8-bit 配乐和音效：读取 out/events.json（由 timeline.js 导出），写出 out/audio.wav。"""
import json
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).parent / "out"
data = json.loads((OUT / "events.json").read_text(encoding="utf-8"))
DUR = data["duration"]
mix = np.zeros(int(SR * (DUR + 1)))

NOTE_IDX = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def freq(name):
    midi = 12 * (int(name[1]) + 1) + NOTE_IDX[name[0]]
    return 440 * 2 ** ((midi - 69) / 12)


def midi_freq(m):
    return 440 * 2 ** ((m - 69) / 12)


def square(f, dur, duty=0.5):
    t = np.arange(int(SR * dur)) / SR
    return np.where((t * f) % 1 < duty, 1.0, -1.0)


def triangle(f, dur):
    t = np.arange(int(SR * dur)) / SR
    return 2 * np.abs(2 * ((t * f) % 1) - 1) - 1


def env(n, attack=0.005, release=0.05):
    e = np.ones(n)
    a, r = min(n, int(SR * attack)), min(n, int(SR * release))
    if a:
        e[:a] = np.linspace(0, 1, a)
    if r:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def add(sig, t, gain):
    i = int(t * SR)
    j = min(len(mix), i + len(sig))
    if i < len(mix):
        mix[i:j] += sig[: j - i] * gain


# ---------- 背景音乐：C - Am - F - G，每和弦一小节 ----------
BPM = 112
beat = 60 / BPM
chords = [[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]]


def bgm_gain(t):
    if t < 58:
        return 1.0
    if t < 67:
        return 0.6 - 0.3 * (t - 58) / 9
    if t < 69:
        return 0.0
    if t < 76:
        return 0.35
    return 1.0 if t < DUR - 2 else max(0.0, (DUR - t) / 2)


eighth = beat / 2
n_eighths = int(DUR / eighth)
for k in range(n_eighths):
    t = k * eighth
    g = bgm_gain(t)
    if g <= 0:
        continue
    chord = chords[(k // 8) % 4]
    sparse = 69 <= t < 76
    tired = 58 <= t < 67
    if not sparse:
        m = chord[[0, 1, 2, 1][k % 4]] + 12
        sig = triangle(midi_freq(m), eighth * 0.9) if tired else square(midi_freq(m), eighth * 0.9, 0.25)
        add(sig * env(len(sig), release=0.04), t, 0.035 * g)
    if k % 4 == 0:
        sig = triangle(midi_freq(chord[0] - 12), beat * 1.8)
        add(sig * env(len(sig), release=0.15), t, 0.12 * g)
    if k % 2 == 0 and not sparse and not tired:  # 节拍里的小军鼓
        n = int(SR * 0.04)
        noise = np.random.default_rng(k).uniform(-1, 1, n) * np.linspace(1, 0, n) ** 2
        add(noise, t, 0.02 * g if k % 4 else 0.012 * g)

# ---------- 音效 ----------
rng = np.random.default_rng(7)
for e in data["events"]:
    t, kind = e["t"], e["type"]
    if kind == "tick":
        f = 1320 if e["side"] == "L" else 990
        s = square(f, 0.03, 0.5)
        add(s * env(len(s), 0.001, 0.02), t, 0.04)
    elif kind == "note":
        s = square(freq(e["note"]), e["dur"], 0.5) * 0.7 + triangle(freq(e["note"]) / 2, e["dur"]) * 0.3
        add(s * env(len(s), 0.003, 0.08), t, 0.16)
    elif kind == "pop":
        s = square(880, 0.06) * np.linspace(1, 0, int(SR * 0.06))
        add(s, t, 0.08)
    elif kind == "whoosh":
        n = int(SR * 0.35)
        s = np.convolve(rng.uniform(-1, 1, n), np.ones(30) / 30, "same") * np.sin(np.linspace(0, np.pi, n))
        add(s, t, 0.35)
    elif kind == "stamp":
        n = int(SR * 0.25)
        s = (triangle(70, 0.25) + rng.uniform(-0.5, 0.5, n)) * np.linspace(1, 0, n) ** 3
        add(s, t, 0.35)
    elif kind == "off":
        n = int(SR * 0.8)
        f = np.linspace(660, 60, n)
        s = np.where((np.cumsum(f) / SR) % 1 < 0.5, 1.0, -1.0) * np.linspace(1, 0, n)
        add(s, t, 0.08)
    elif kind == "ding":
        s = square(1568, 0.08) * env(int(SR * 0.08), 0.001, 0.06)
        add(s, t, 0.05)
    elif kind == "chime":
        for i, m in enumerate([72, 76, 79, 84]):
            s = square(midi_freq(m), 0.25, 0.25)
            add(s * env(len(s), 0.002, 0.2), t + i * 0.09, 0.08)

mix = mix[: int(SR * DUR)]
mix = mix / np.max(np.abs(mix)) * 0.89
pcm = (np.repeat(mix[:, None], 2, axis=1) * 32767).astype(np.int16)
with wave.open(str(OUT / "audio.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("audio.wav", DUR, "s")
