#!/usr/bin/env python3
"""Makes the sounds of an aircraft crashing, which the client game plays where one strikes the ground:

  crash/crunch.wav  An airframe of wood, wire and fabric breaking up against the ground: the blow of it,
                    a low thump of the airframe and the earth; its spars and ribs splintering, crack on
                    crack, thick at first and thinning out; its fabric tearing; and the wreckage falling
                    back, in a few duller knocks. Played over the burst of its fuel, which is the bomb's.
  crash/fire.wav    Its spilled fuel and its wood burning: a roar that swells and sinks, a hiss, and the
                    crackle and snap of the wood. A loop, which the client game plays at each fire.

    python3 -I scripts/aces/crash.py target/aces/sounds/aircraft

It writes crash/*.wav under that directory. Both are synthesized from white noise of a fixed seed,
filtered, and damped sines; nothing in them is sampled. It needs numpy and scipy.

Each crack of the splintering is a click of noise and the ringing of a piece of wood, two or three
damped modes between 350 Hz and 3.5 kHz, dying in 4 to 25 ms; most of them come in the first half
second, as the airframe folds, and their number thins out over the next second. The fabric's tearing
is noise between 0.9 and 4 kHz, fluttering at 25 to 45 Hz as it rips. Its peaks are at -1 dBFS.

The fire is 4 s long, and every part of it repeats over those 4 s: its noise is filtered around the
loop, its swells are sines of whole numbers of cycles in it, and its snaps that run past its end
wrap to its start, so that it loops without a seam. Its roar is noise below 220 Hz, swelling and
sinking at 0.25 to 1.75 Hz; its hiss is noise between 2 and 7 kHz; and its crackle is about 28 snaps
a second, each a click and two damped modes between 1.2 and 5 kHz, a few of them much louder than the
rest. It is at -20 dBFS RMS, its peaks below -1 dBFS.

Mono, 16 bit, 44.1 kHz.
"""

import os
import sys
import wave

import numpy as np
from scipy import signal

RATE = 44100
SEED = 1917

CRUNCH_SECONDS = 1.8
CRUNCH_CRACKS = 120
CRUNCH_KNOCKS = 8
CRUNCH_PEAK_DB = -1.0

FIRE_SECONDS = 4.0
FIRE_SNAPS = 28.0
FIRE_RMS_DB = -20.0
FIRE_PEAK_DB = -1.0

rng = np.random.default_rng(SEED)


def db(value):
  """Return the gain of the decibels."""
  return 10.0 ** (value / 20.0)


def write(path, samples):
  """Write the floats, from -1 to 1, to path as a mono 16 bit WAV."""
  os.makedirs(os.path.dirname(path), exist_ok=True)
  data = np.clip(np.round(samples * 32767.0), -32768, 32767).astype('<i2')
  with wave.open(path, 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(data.tobytes())


def filtered(noise, low, high, periodic=False):
  """Return the noise band-passed between low and high Hz, or low-passed below high if low is None. A
  periodic one is filtered around its own length, as though it repeated, so that it loops."""
  if low is None:
    sos = signal.butter(2, high, 'lowpass', fs=RATE, output='sos')
  else:
    sos = signal.butter(2, (low, high), 'bandpass', fs=RATE, output='sos')
  if periodic:
    n = len(noise)
    return signal.sosfilt(sos, np.concatenate((noise, noise, noise)))[2 * n:]
  return signal.sosfilt(sos, noise)


def normalized(x):
  """Return x scaled to a peak of 1."""
  peak = np.max(np.abs(x))
  return x / peak if peak > 0.0 else x


def ring(length, modes, click):
  """Return a struck piece: a click of high-passed noise `click` long, and damped sines, each a
  frequency, a gain and a time constant."""
  t = np.arange(length) / RATE
  out = np.zeros(length)
  for frequency, gain, tau in modes:
    out += gain * np.exp(-t / tau) * np.sin(2.0 * np.pi * frequency * t + rng.uniform(0.0, 2.0 * np.pi))
  clicks = int(click * RATE)
  if clicks > 4:
    burst = filtered(rng.standard_normal(clicks), 1500.0, 9000.0)
    out[:clicks] += 0.6 * normalized(burst) * np.exp(-np.arange(clicks) / (0.3 * clicks))
  return out


def place(out, sound, start, wrap=False):
  """Add the sound into out from the sample start, wrapping past its end to its start if wrap."""
  n = len(out)
  if wrap:
    idx = (start + np.arange(len(sound))) % n
    np.add.at(out, idx, sound)
  else:
    end = min(n, start + len(sound))
    if start < n:
      out[start:end] += sound[:end - start]


def crunch():
  """Return the airframe breaking up against the ground."""
  n = int(CRUNCH_SECONDS * RATE)
  t = np.arange(n) / RATE
  out = np.zeros(n)

  # the blow: a low sweep of the airframe and the earth, under a burst of dull noise
  thump = normalized(filtered(rng.standard_normal(n), None, 180.0)) * np.exp(-t / 0.09)
  frequency = np.interp(t, (0.0, 0.4), (75.0, 38.0))
  sweep = np.sin(2.0 * np.pi * np.cumsum(frequency) / RATE) * np.exp(-t / 0.22)
  out += 0.9 * thump + 0.8 * sweep

  # the splintering of its spars and ribs, thick at first, thinning out
  for _ in range(CRUNCH_CRACKS):
    start = rng.exponential(0.18) if rng.random() < 0.8 else rng.uniform(0.2, 1.3)
    if start > 1.45:
      continue
    gain = rng.uniform(0.25, 1.0) * np.exp(-start / 0.5)
    modes = [(np.exp(rng.uniform(np.log(350.0), np.log(3500.0))), rng.uniform(0.4, 1.0), rng.uniform(0.004, 0.025))
             for _ in range(rng.integers(2, 4))]
    crack = ring(int(0.12 * RATE), modes, rng.uniform(0.001, 0.003))
    place(out, gain * 0.5 * crack, int(start * RATE))

  # the tearing of its fabric, fluttering as it rips
  rip = normalized(filtered(rng.standard_normal(n), 900.0, 4000.0))
  flutter = 0.6 + 0.4 * np.sin(2.0 * np.pi * np.interp(t, (0.0, 0.7), (45.0, 25.0)) * t)
  envelope = np.minimum(t / 0.02, 1.0) * np.exp(-t / 0.3)
  out += 0.35 * rip * flutter * envelope

  # the wreckage falling back, duller
  for _ in range(CRUNCH_KNOCKS):
    start = rng.uniform(0.35, 1.4)
    knock = ring(int(0.25 * RATE), [(rng.uniform(90.0, 260.0), 1.0, rng.uniform(0.03, 0.07)),
                                    (rng.uniform(400.0, 900.0), 0.3, 0.01)], 0.002)
    place(out, rng.uniform(0.15, 0.4) * knock, int(start * RATE))

  fade = int(0.2 * RATE)
  out[-fade:] *= np.linspace(1.0, 0.0, fade)

  return normalized(out) * db(CRUNCH_PEAK_DB)


def fire():
  """Return the fuel and the wood burning, as a loop."""
  n = int(FIRE_SECONDS * RATE)
  t = np.arange(n) / RATE

  # swells of whole numbers of cycles in the loop
  def swell(cycles, depth):
    s = np.zeros(n)
    for c in cycles:
      s += np.sin(2.0 * np.pi * c * t / FIRE_SECONDS + rng.uniform(0.0, 2.0 * np.pi))
    return 1.0 + depth * s / len(cycles)

  roar = normalized(filtered(rng.standard_normal(n), None, 220.0, periodic=True)) * swell((1, 2, 3, 5, 7), 0.6)
  hiss = normalized(filtered(rng.standard_normal(n), 2000.0, 7000.0, periodic=True)) * swell((2, 4, 6), 0.5)

  crackle = np.zeros(n)
  for _ in range(rng.poisson(FIRE_SNAPS * FIRE_SECONDS)):
    start = int(rng.uniform(0.0, n))
    gain = min(rng.pareto(2.5) * 0.25 + 0.1, 1.0)
    modes = [(rng.uniform(1200.0, 5000.0), 1.0, rng.uniform(0.001, 0.006)) for _ in range(2)]
    place(crackle, gain * ring(int(0.03 * RATE), modes, rng.uniform(0.0005, 0.002)), start, wrap=True)

  out = 0.55 * roar + 0.08 * hiss + 0.5 * crackle

  rms = np.sqrt(np.mean(out ** 2))
  out *= db(FIRE_RMS_DB) / rms

  # softly limit what few snaps would peak above the ceiling
  ceiling = db(FIRE_PEAK_DB)
  return ceiling * np.tanh(out / ceiling)


def main():
  if len(sys.argv) != 2:
    sys.exit('usage: crash.py target/aces/sounds/aircraft')
  root = sys.argv[1]
  write(os.path.join(root, 'crash', 'crunch.wav'), crunch())
  write(os.path.join(root, 'crash', 'fire.wav'), fire())


if __name__ == '__main__':
  main()
