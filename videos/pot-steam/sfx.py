"""Soft boiling sound for pot-steam, synthesized with numpy (no samples), loops seamlessly.

- a gentle "blub" for every bubble that pops, at its exact pop time (pops.json, taken from scene.html),
  lower for bigger bubbles, panned left/right to where the bubble sits in the pot;
- a very quiet low hum from the gas flame (low frequencies only, no hiss).
Everything is band-limited (nothing above ~3 kHz) because the owner found bright, noisy effects harsh.
Usage: python3 sfx.py sfx.wav
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
EV = json.loads((Path(__file__).parent / "pops.json").read_text())
DUR = float(EV["duration"])
N = int(SR * DUR)
rng = np.random.default_rng(3)
left, right = np.zeros(N), np.zeros(N)


def add_wrapped(buf, sig, start):
    """Add sig at start seconds, wrapping past the end so the loop has no seam."""
    i = int(start * SR) % N
    j = i + len(sig)
    if j <= N:
        buf[i:j] += sig
    else:
        buf[i:] += sig[: N - i]
        buf[: j - N] += sig[N - i:]


def blub(r):
    """A soft, low, rounded plop: a short sine whose pitch lifts as the bubble opens."""
    d = 0.16
    t = np.arange(int(SR * d)) / SR
    f0 = 470 - r * 11 + rng.uniform(-25, 25)                 # bigger bubble, lower blub (~200–380 Hz)
    f = f0 * (1 + 0.55 * (1 - np.exp(-t / 0.018)))
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = (1 - np.exp(-t / 0.006)) * np.exp(-t / 0.045)
    tone = np.sin(phase) + 0.18 * np.sin(2 * phase) * np.exp(-t / 0.02)
    return env * tone


def lowpass_fft(x, cut, n=None):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 / (1 + (f / cut) ** 4)                           # gentle roll-off
    return np.fft.irfft(spec, len(x))


# bubbles
for p in EV["pops"]:
    s = blub(p["r"]) * 0.11 * (p["r"] / 18) * rng.uniform(0.55, 1.0)
    pan = np.clip((p["x"] - 575) / 300, -1, 1) * 0.6
    add_wrapped(left, s * np.sqrt((1 - pan) / 2), p["t"])
    add_wrapped(right, s * np.sqrt((1 + pan) / 2), p["t"])

# flame: a very quiet low hum. FFT-made noise is periodic over N samples, so it loops seamlessly.
def band(lo, hi):
    spec = np.fft.rfft(rng.standard_normal(N))
    f = np.fft.rfftfreq(N, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(spec, N)
    return x / np.max(np.abs(x))
t = np.arange(N) / SR
hum = band(45, 240) * (1 + 0.12 * np.sin(2 * np.pi * t * (6 / DUR)))   # 6 slow swells per loop
left += hum * 0.035
right += band(45, 240) * (1 + 0.12 * np.sin(2 * np.pi * t * (6 / DUR) + 1)) * 0.035

# soften everything: nothing bright or sharp
left, right = lowpass_fft(left, 2800), lowpass_fft(right, 2800)
peak = max(np.max(np.abs(left)), np.max(np.abs(right)))
left, right = left / peak * 0.7, right / peak * 0.7          # about -3 dBFS peak, calm overall
st = np.stack([left, right], axis=1)
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print("wrote", sys.argv[1], f"{DUR:.0f}s,", len(EV["pops"]), "blubs")
