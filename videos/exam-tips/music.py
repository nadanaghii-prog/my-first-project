"""My Exam Plan — warm piano + paper/pen sounds, synthesized with numpy (no samples).

Reads timeline.json (run `node export-timeline.js` first) so page turns, writing, the water pour,
the phone flip and the breathing land on the picture. Usage: python3 music.py music.wav
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
TL = json.loads((HERE / "timeline.json").read_text())
SR = 44100
DUR = float(TL["duration"])
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(21)


def bandnoise(lo, hi, n):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, n)
    return x / (np.max(np.abs(x)) + 1e-9)


def add(buf, sig, start, amp=1.0):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if 0 <= i < len(buf):
        buf[i:j] += amp * sig[: j - i]


def piano(freq, dur, amp=1.0, decay=1.6):
    tt = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, tt / 0.008) * np.exp(-tt * decay)
    tone = (np.sin(2 * np.pi * freq * tt) + 0.35 * np.sin(4 * np.pi * freq * tt) * np.exp(-tt * 2.5)
            + 0.12 * np.sin(6 * np.pi * freq * tt) * np.exp(-tt * 4) + 0.05 * np.sin(8 * np.pi * freq * tt) * np.exp(-tt * 6))
    return amp * env * tone


def pad(freqs, dur, amp):
    tt = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, tt / 1.2) * np.minimum(1, (dur - tt) / 1.5)
    sig = sum(np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * f * 2.003 * tt) for f in freqs) / len(freqs)
    return amp * np.clip(env, 0, 1) * sig


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


# ---------------- music: calm piano in F major, 70 bpm; opens up on "Your grade doesn't define you" ----------
music = np.zeros(N)
beat = 60 / 70
prog = [[41, 53, 57, 60, 65], [38, 50, 53, 57, 62], [46, 53, 58, 62, 65], [48, 55, 60, 64, 67]]   # F Dm Bb C
mel_a = [69, 67, 65, None, 67, 69, 72, None]
mel_b = [72, 74, 72, 69, 67, None, 69, None]
calm, end = TL["calm"], TL["end"]
b = 0
while b * beat < DUR - 3:
    s = 0.3 + b * beat
    ch = prog[(b // 8) % 4]
    warm = 1.0 + 0.6 * (calm <= s < end + 2)                # fuller during the reassurance
    if b % 8 == 0:
        add(music, piano(midi(ch[0]), 4.0, 0.22 * warm, 0.8), s)
        add(music, pad([midi(x) for x in ch[1:4]], 8 * beat + 1.0, 0.035 * warm), s)
    add(music, piano(midi(ch[1 + (b % 4)]), 2.2, 0.09, 1.6), s)
    phrase = (b // 8) % 4
    mel = mel_a if phrase in (1, 3) else (mel_b if s >= calm else None)
    if mel and mel[b % 8]:
        add(music, piano(midi(mel[b % 8]), 2.0, 0.11 * (1.15 if s >= calm else 1), 1.4), s)
    b += 1
# final chord on the school name, held
for m in [41, 53, 57, 60, 65, 69]:
    add(music, piano(midi(m), 6.0, 0.10, 0.6), end + 2.6)
music *= np.minimum(1, t / 2.5) * np.minimum(1, (DUR - t) / 3.5)

# ---------------- paper, pen and desk sounds ----------------
fx = np.zeros(N)


def page_turn(start, dur, amp=0.32):
    n = int(SR * (dur + 0.25))
    tt = np.arange(n) / SR
    swoosh = bandnoise(500, 5000, n) * np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.5
    crackle = (rng.uniform(0, 1, n) > 0.996) * rng.uniform(-1, 1, n) * np.exp(-((tt - dur * 0.15) ** 2) / 0.01)
    land = bandnoise(150, 900, n) * np.exp(-np.maximum(0, tt - dur) * 30) * (tt > dur)
    add(fx, swoosh * 0.7 + crackle * 0.6 + land * 0.5, start, amp)


page_turn(TL["open"], 1.6, 0.42)                              # the cover
tt = np.arange(int(SR * 0.3)) / SR
add(fx, bandnoise(60, 400, len(tt)) * np.exp(-tt * 25), TL["open"] + 1.55, 0.35)   # cover lands
for a, z in TL["turns"]:
    page_turn(a, z - a)

pen = bandnoise(2500, 7000, N)                                  # nib on paper
env = np.zeros(N)
for a, z in TL["writes"] + TL["draws"]:
    i0, i1 = int(a * SR), int(z * SR)
    seg = np.arange(i1 - i0) / SR
    flutter = 0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 5.5 * seg + rng.uniform(0, 6)))   # letter strokes
    fade = np.minimum(1, np.minimum(seg / 0.04, (seg[-1] - seg) / 0.06 + 1e-9))
    env[i0:i1] = np.maximum(env[i0:i1], flutter * fade)
fx += pen * env * 0.09
for a, z in TL["fills"]:                                       # highlighter swipe
    n = int(SR * (z - a))
    add(fx, bandnoise(800, 3000, n) * np.sin(np.pi * np.arange(n) / n), a, 0.06)

for e in TL["events"]:
    d = e["t1"] - e["t0"]
    n = int(SR * d)
    tt = np.arange(n) / SR
    if e["type"] == "pour":                                     # water into the glass
        gurgle = bandnoise(300, 2200, n) * (0.6 + 0.4 * np.sin(2 * np.pi * 8 * tt)) * np.sin(np.pi * tt / d) ** 0.6
        add(fx, gurgle, e["t0"], 0.16)
    elif e["type"] == "flip":                                   # phone turned face down
        add(fx, bandnoise(200, 1500, n) * np.sin(np.pi * tt / d) ** 2, e["t0"], 0.08)
        k = np.arange(int(SR * 0.12)) / SR
        add(fx, bandnoise(300, 2500, len(k)) * np.exp(-k * 45), e["t1"] - 0.02, 0.3)
    elif e["type"].startswith("breathe"):                       # soft air that rises / falls with the circle
        rise = np.sin(np.pi * tt / d) ** 2
        air = bandnoise(250, 1600 if e["type"].endswith("in") else 1100, n) * rise
        add(fx, air, e["t0"], 0.07)

mix = music + fx
mix /= np.max(np.abs(mix)) / 0.89
st = np.stack([mix, mix], axis=1)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print("wrote", sys.argv[1], f"{DUR:.0f}s")
