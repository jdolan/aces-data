#!/usr/bin/env python3
"""Synthesizes sounds/ambient/wires.wav: the whistle of the bracing wires of a biplane in the wind.

White noise, from a fixed seed, is passed through three narrow resonators, a fundamental and two
overtones, each swelling and fading slowly, as the wires' vortex shedding locks on and loses their
note. The filter is run about the loop, so that its seam is continuous. Nothing is sampled: the
sound is made here, entirely.

    python3 -I scripts/aces/wirewhistle.py target/aces/sounds/ambient/wires.wav
"""

import math
import random
import struct
import sys
import wave

RATE = 22050
SECONDS = 6
N = RATE * SECONDS

# (frequency Hz, Q, swell cycles per loop, phase): the sound is recorded at the pitch the game plays
# at about half the dive, and rises with airspeed as the wires' note does
VOICES = ((690.0, 70.0, 2, 0.0), (1040.0, 55.0, 3, 1.9), (1530.0, 45.0, 5, 4.1))
GAINS = (1.0, 0.55, 0.3)


def resonate(x, freq, q):
  """Run a band-pass biquad over x, three times about the loop; return the last."""
  w = 2.0 * math.pi * freq / RATE
  alpha = math.sin(w) / (2.0 * q)
  a0 = 1.0 + alpha
  b0 = alpha / a0
  b2 = -alpha / a0
  a1 = -2.0 * math.cos(w) / a0
  a2 = (1.0 - alpha) / a0
  y = [0.0] * len(x)
  z1 = z2 = 0.0
  for _ in range(3):
    for i, v in enumerate(x):
      out = b0 * v + z1
      z1 = z2 - a1 * out
      z2 = b2 * v - a2 * out
      y[i] = out
  return y


def main():
  random.seed(1914)
  noise = [random.uniform(-1.0, 1.0) for _ in range(N)]
  mix = [0.0] * N
  for (freq, q, cycles, phase), gain in zip(VOICES, GAINS):
    y = resonate(noise, freq, q)
    peak = max(abs(v) for v in y) or 1.0
    for i in range(N):
      swell = 0.55 + 0.45 * math.sin(2.0 * math.pi * cycles * i / N + phase)
      mix[i] += gain * swell * y[i] / peak
  peak = max(abs(v) for v in mix)
  scale = 0.5 / peak
  with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(b"".join(struct.pack("<h", int(v * scale * 32767)) for v in mix))


main()
