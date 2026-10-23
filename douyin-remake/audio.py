"""合成配乐和音效：读取 out/events.json（由 timeline.js 导出），写出 out/audio.wav。"""
import json
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).parent / "out"
data = json.loads((OUT / "events.json").read_text(encoding="utf-8"))
DUR = data["duration"]
N = int(SR * (DUR + 2))
mix = np.zeros(N)
rng = np.random.default_rng(7)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def tone(f, dur, kind="sine"):
    t = np.arange(int(SR * dur)) / SR
    ph = (t * f) % 1
    if kind == "square":
        return np.where(ph < 0.5, 1.0, -1.0)
    if kind == "pulse":
        return np.where(ph < 0.25, 1.0, -1.0)
    if kind == "tri":
        return 2 * np.abs(2 * ph - 1) - 1
    return np.sin(2 * np.pi * f * t)


def env(n, a=0.005, r=0.1, exp=False):
    e = np.ones(n)
    ai, ri = min(n, int(SR * a)), min(n, int(SR * r))
    if ai:
        e[:ai] = np.linspace(0, 1, ai)
    if exp:
        e *= np.exp(-np.arange(n) / SR / max(r, 1e-3) * 3)
    elif ri:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def add(sig, t, gain):
    i = int(t * SR)
    if i >= N or i + len(sig) <= 0:
        return
    j = min(N, i + len(sig))
    mix[i:j] += sig[: j - i] * gain


def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, "same")


# ---------- 配乐：Am - F - C - G，84 BPM ----------
BPM = 84
beat = 60 / BPM
bar = beat * 4
CHORDS = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]

# (起, 止, 风格)
SECTIONS = [
    (0, 8, "busy"), (8, 12, "none"), (12, 30, "soft"), (30, 74, "main"), (74, 118, "main"),
    (118, 158, "mystery"), (158, 175, "tense"), (175, 178, "none"), (178, 198, "pad"),
    (198, 220, "warm"), (220, 222.4, "none"), (222.4, 228, "morning"), (228, 252, "soft"),
    (252, 258, "pad"), (258, 268, "warm"),
]


def style_at(t):
    for a, b, s in SECTIONS:
        if a <= t < b:
            return s
    return "none"


sixteenth = beat / 4
k = 0
while k * sixteenth < DUR:
    t = k * sixteenth
    st = style_at(t)
    ci = int(t // bar) % 4
    ch = CHORDS[ci]
    pos = k % 16
    if st in ("soft", "main", "mystery", "warm", "morning", "busy"):
        if pos % 2 == 0 or st == "busy":
            m = ch[[0, 1, 2, 1, 2, 1, 0, 2][(pos // 2) % 8]] + (24 if st == "morning" else 12)
            kind = "tri" if st in ("soft", "morning", "warm") else "pulse"
            s = tone(hz(m), sixteenth * 1.8, kind)
            g = {"soft": 0.05, "main": 0.035, "mystery": 0.03, "warm": 0.06, "morning": 0.04, "busy": 0.03}[st]
            add(s * env(len(s), 0.003, sixteenth, exp=True), t, g)
    if st in ("main", "mystery", "warm", "soft", "tense") and pos == 0:
        s = tone(hz(ch[0] - 12), bar, "tri")
        add(s * env(len(s), 0.02, 0.4), t, 0.10 if st != "soft" else 0.06)
    if st == "main" and pos in (4, 12):
        n = int(SR * 0.05)
        add(rng.uniform(-1, 1, n) * np.linspace(1, 0, n) ** 3, t, 0.025)
    if st == "tense":
        # 越来越快的低音脉冲
        speed = 1 + (t - 158) / 17 * 3
        if pos % max(1, int(4 / speed)) == 0:
            s = tone(hz(45), 0.12, "square")
            add(lowpass(s, 40) * env(len(s), 0.002, 0.1, exp=True), t, 0.12)
        if pos % 4 == 0:
            s = tone(hz(81 + (pos // 4) % 2), sixteenth * 2, "pulse")
            add(s * env(len(s), 0.002, 0.08, exp=True), t, 0.02 * speed)
    k += 1

# 铺底和弦（pad）
for a, b, st in SECTIONS:
    if st not in ("pad", "warm", "mystery", "soft", "morning"):
        continue
    t = a
    while t < b:
        ch = CHORDS[int(t // bar) % 4]
        d = min(bar, b - t)
        s = sum(tone(hz(m), d) + 0.3 * tone(hz(m) * 2.003, d) for m in ch)
        g = {"pad": 0.05, "warm": 0.04, "mystery": 0.025, "soft": 0.02, "morning": 0.03}[st]
        add(s * env(len(s), 0.4, 0.5), t, g)
        t += d

# ---------- 音效 ----------
for e in data["events"]:
    t, kind = e["t"], e["type"]
    if kind == "tick":
        f = {"L": 1500, "R": 1150, "T": 900}.get(e["side"], 1200)
        s = tone(f, 0.025, "square")
        add(s * env(len(s), 0.001, 0.02), t, 0.022 if e["side"] != "T" else 0.03)
    elif kind == "glyph":
        f = hz(e["midi"])
        s = 0.6 * tone(f, 0.16, "pulse") + 0.4 * tone(f * 2, 0.16)
        add(s * env(len(s), 0.002, 0.12, exp=True), t, 0.07)
    elif kind == "strike":
        n = int(SR * 0.3)
        add(lowpass(rng.uniform(-1, 1, n), 8) * np.linspace(1, 0, n), t, 0.12)
    elif kind == "card":
        n = int(SR * 0.4)
        f = np.linspace(300, 900, n)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, np.pi, n))
        add(s, t, 0.05)
    elif kind == "merge":
        for i, m in enumerate([72, 76, 79, 84]):
            s = tone(hz(m), 0.3, "tri")
            add(s * env(len(s), 0.002, 0.25, exp=True), t + i * 0.06, 0.08)
    elif kind == "boom":
        n = int(SR * 1.5)
        s = (tone(48, 1.5) + 0.5 * lowpass(rng.uniform(-1, 1, n), 60)) * np.exp(-np.arange(n) / SR * 3)
        add(s, t, 0.35)
    elif kind == "explode":
        n = int(SR * 2.0)
        s = lowpass(rng.uniform(-1, 1, n), 12) * np.exp(-np.arange(n) / SR * 2.2) + tone(40, 2.0) * np.exp(-np.arange(n) / SR * 2)
        add(s, t, 0.45)
    elif kind == "glitch":
        n = int(SR * 0.5)
        s = np.sign(np.sin(2 * np.pi * np.cumsum(rng.uniform(200, 2000, n)) / SR)) * rng.uniform(0.3, 1, n)
        add(s * np.linspace(1, 0.3, n), t, 0.05)
    elif kind == "flash":
        n = int(SR * 2.5)
        s = sum(tone(hz(m), 2.5) for m in (72, 76, 79, 83, 88)) * np.sin(np.linspace(0, np.pi, n)) ** 2
        add(s, t, 0.05)
    elif kind == "birds":
        for i in range(6):
            tt = t + i * 0.7 + rng.uniform(0, 0.3)
            n = int(SR * 0.12)
            f = np.linspace(3200, 4200, n) if i % 2 else np.linspace(4000, 3000, n)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.linspace(0, np.pi, n))
            add(s, tt, 0.03)
    elif kind == "chime":
        for i, m in enumerate([76, 83, 88]):
            s = tone(hz(m), 1.2)
            add(s * env(len(s), 0.002, 0.6, exp=True), t + i * 0.12, 0.08)

mix = mix[: int(SR * DUR)]
fade = int(SR * 2)
mix[-fade:] *= np.linspace(1, 0, fade)
mix = mix / np.max(np.abs(mix)) * 0.89
pcm = (np.repeat(mix[:, None], 2, axis=1) * 32767).astype(np.int16)
with wave.open(str(OUT / "audio.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("audio.wav", DUR, "s")
