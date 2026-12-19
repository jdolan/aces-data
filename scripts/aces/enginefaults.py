#!/usr/bin/env python3
"""Makes the sounds of an aircraft engine's faults, which the client game plays at our own engine:

  engine/failedstart.wav  A try at starting the engine that does not catch: the engine turned over
                          by hand, its propeller swung, against the compression of its cylinders,
                          for as long as the try lasts, and coasting to a stop. Synthesized.
  engine/sputter.wav      A misfire: one cough of the Camel's Clerget, the strongest of its first
                          coughs as it was swung, cut from rotary/start.wav. Played on each cough of
                          the try, over the engine turning over, and pitched a little apart each time.
  engine/knock.wav        Detonation: a rattle of hard metallic pings, as the charge in one cylinder
                          after another explodes rather than burns, and rings the cylinder at its own
                          modes. Synthesized, at the firing rate of a nine-cylinder engine at 1200 rpm,
                          which the client game pitches by the engine's speed against its rated speed.

    python3 -I scripts/aces/enginefaults.py target/aces/sounds/aircraft

It reads rotary/start.wav and writes engine/*.wav under that directory. The synthesized sounds are
made from white noise of a fixed seed and damped sines; nothing in them is sampled. It needs numpy.

The engine turned over is a nine-cylinder four-stroke, which compresses 4.5 times a revolution,
swung up to about 140 rpm and held there, slowing at each compression and gathering after it, for
1.4 s, then coasting down to a stop at 1.9 s, as the client game's try gives up after its fourth
cough, 1.35 s in. At each compression the air it could not fire is pushed out through the valves, a
puff of noise about 600 Hz over a thump; each valve that opens clicks; and each blade of the
propeller swishes as it passes. At its loudest half second it is at -30 dBFS RMS: far quieter than
the engine running, whose loops are at -16 dBFS, and under the coughs, which keep the level they
have in the start, as loud as the start's coughs.

Each ping of the knock is the first three acoustic modes of a cylinder 130 mm across, full of burnt
gas at about 900 m/s: its first and second circumferential modes and its first radial, at about 4.1,
6.8 and 8.5 kHz, ringing out within 2 ms, over a click of the impact, and the cylinder's fins and head
ringing lower and longer, at about 1.6 and 2.6 kHz, and the piston's slap, a dull 450 Hz. Of the firings of 0.3 s, at 90 a second, about
half knock, each as hard as chance makes it, swelling and fading over the rattle so that one rattle
runs into the next: the client game plays it every 0.16 to 0.4 s, the sooner the harder the engine
knocks. Its peaks are at -3 dBFS.

Mono, 16 bit, 44.1 kHz.
"""

import os
import sys
import wave

import numpy as np

RATE = 44100
SEED = 1918

# the try: how the engine turns over, in revolutions a second, and when it slows to a stop
FAILED_START_SECONDS = 2.0
FAILED_START_SPEED = 2.35
FAILED_START_SWING = 0.2
FAILED_START_COAST = (1.4, 1.9)
FAILED_START_COMPRESSIONS = 4.5
FAILED_START_DB = -30.0

# the cough, in seconds of rotary/start.wav, with its fades, and the level beneath which its tail is
# expanded down, in dB against its own peak, to quieten the wind under it
SPUTTER_SPAN = (0.755, 1.0)
SPUTTER_FADES = (0.004, 0.06)
SPUTTER_FLOOR_DB = -24.0

# the knock: its firings, a second, and its length
KNOCK_SECONDS = 0.3
KNOCK_FIRINGS = 90.0
KNOCK_SHARE = 0.5
KNOCK_MODES = ((4100.0, 1.0, 0.0018), (6800.0, 0.35, 0.0012), (8500.0, 0.18, 0.0010))
KNOCK_RINGS = ((1600.0, 0.35, 0.006), (2600.0, 0.3, 0.004))
KNOCK_SLAP = (450.0, 0.3, 0.004)
KNOCK_PEAK_DB = -3.0

rng = np.random.default_rng(SEED)


def read(path):
  """Return the mono 16 bit WAV at path, as floats from -1 to 1, and its rate."""
  with wave.open(path, 'rb') as w:
    if w.getnchannels() != 1 or w.getsampwidth() != 2:
      sys.exit('%s: not mono, 16 bit' % path)
    rate = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768.0
  return x, rate


def write(path, x):
  """Write x, from -1 to 1, as a mono 16 bit WAV at RATE."""
  os.makedirs(os.path.dirname(path), exist_ok=True)
  samples = np.round(np.clip(x, -1.0, 1.0) * 32767.0).astype('<i2')
  with wave.open(path, 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(samples.tobytes())
  print('%s: %.2f s, peak %.1f dBFS, loudest half second %.1f dBFS RMS' % (
    path, len(x) / RATE, db(np.abs(x).max()), db(loudest(x, 0.5))))


def db(x):
  return 20.0 * np.log10(max(float(x), 1e-9))


def loudest(x, seconds):
  """Return the RMS of the loudest stretch of x of this many seconds."""
  n = min(len(x), int(seconds * RATE))
  power = np.convolve(x ** 2, np.ones(n) / n, mode='valid')
  return np.sqrt(power.max())


def band(n, lo, hi, tilt=0.0):
  """Return n samples of noise between lo and hi Hz, falling as frequency ** -tilt; unit RMS."""
  freqs = np.fft.rfftfreq(n, 1.0 / RATE)
  f = np.maximum(freqs, 1.0)
  shape = (f / lo) ** 2 / np.sqrt(1.0 + (f / lo) ** 4)
  shape /= np.sqrt(1.0 + (f / hi) ** 4)
  shape *= (f / lo) ** -tilt
  shape[0] = 0.0
  x = np.fft.irfft((rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs))) * shape, n)
  return x / np.sqrt(np.mean(x ** 2))


def ring(n, freq, tau):
  """Return n samples of a sine at freq Hz, of random phase, dying away with time constant tau."""
  t = np.arange(n) / RATE
  return np.sin(2.0 * np.pi * freq * t + rng.uniform(0.0, 2.0 * np.pi)) * np.exp(-t / tau)


def add(out, at, x):
  """Add x into out from the sample at, as far as out reaches."""
  i = int(round(at * RATE))
  if i >= len(out):
    return
  n = min(len(x), len(out) - i)
  out[i:i + n] += x[:n]


def failed_start():
  """Return the engine turned over by hand: its compressions, its valves and its propeller."""
  n = int(FAILED_START_SECONDS * RATE)
  t = np.arange(n) / RATE

  # its speed, in revolutions a second: swung up, held, and coasting to a stop, slowing as each
  # cylinder compresses and gathering after it
  swing = np.clip(t / FAILED_START_SWING, 0.0, 1.0)
  start, stop = FAILED_START_COAST
  coast = np.clip((stop - t) / (stop - start), 0.0, 1.0) ** 1.5
  wander = 1.0 + 0.06 * np.interp(t, np.linspace(0.0, FAILED_START_SECONDS, 9), rng.uniform(-1.0, 1.0, 9))
  base = FAILED_START_SPEED * np.sin(0.5 * np.pi * swing) * coast * wander
  speed = np.zeros(n)
  angle = 0.0
  for i in range(n):
    speed[i] = base[i] * (1.0 - 0.3 * np.cos(2.0 * np.pi * FAILED_START_COMPRESSIONS * angle))
    angle += speed[i] / RATE
  revolutions = np.cumsum(speed) / RATE

  out = np.zeros(n)

  # each compression: the air the cylinder could not fire, pushed out through the valves, over a thump
  k = np.arange(1, int(revolutions[-1] * FAILED_START_COMPRESSIONS) + 1)
  for c in k:
    i = int(np.searchsorted(revolutions, c / FAILED_START_COMPRESSIONS))
    if i >= n:
      break
    strength = min(1.0, speed[i] / FAILED_START_SPEED + 0.25) * rng.uniform(0.7, 1.1)
    m = int(0.2 * RATE)
    tt = np.arange(m) / RATE
    envelope = (1.0 - np.exp(-tt / 0.006)) * np.exp(-tt / 0.04)
    puff = band(m, 250.0, 1800.0, 0.3) * envelope
    thump = ring(m, rng.uniform(40.0, 52.0), 0.05) * (1.0 - np.exp(-tt / 0.004))
    add(out, i / RATE, strength * (puff + 0.6 * thump))

  # each valve, two a cylinder in two revolutions, clicks as its rocker lets it shut
  for c in np.arange(1, int(revolutions[-1] * 2.0 * FAILED_START_COMPRESSIONS) + 1):
    i = int(np.searchsorted(revolutions, (c + 0.3) / (2.0 * FAILED_START_COMPRESSIONS)))
    if i >= n:
      break
    m = int(0.02 * RATE)
    click = sum(a * ring(m, f * rng.uniform(0.95, 1.05), tau) for f, a, tau in ((2300.0, 1.0, 0.003), (3700.0, 0.6, 0.002), (5600.0, 0.4, 0.0015)))
    add(out, i / RATE, 0.12 * rng.uniform(0.6, 1.0) * click)

  # each blade of the two-bladed propeller swishes as it passes, louder the faster it turns
  blade = 0.5 - 0.5 * np.cos(2.0 * np.pi * 2.0 * revolutions)
  swish = band(n, 150.0, 1200.0, 0.5) * blade ** 4 * (speed / FAILED_START_SPEED) ** 2
  out += 0.25 * swish

  out *= np.minimum(1.0, t / 0.005)
  return out * 10.0 ** (FAILED_START_DB / 20.0) / loudest(out, 0.5)


def expand(x, floor_db, release):
  """Expand x downward, 2 to 1, wherever its envelope falls below floor_db of its peak."""
  envelope = np.zeros(len(x))
  e = 0.0
  k = np.exp(-1.0 / (release * RATE))
  for i, v in enumerate(np.abs(x)):
    e = v if v > e else e * k
    envelope[i] = e
  floor = np.abs(x).max() * 10.0 ** (floor_db / 20.0)
  return x * np.minimum(1.0, np.maximum(envelope, 1e-9) / floor)


def sputter(start):
  """Return the cough, cut from the start, its tail quietened and faded."""
  source, rate = read(start)
  if rate != RATE:
    sys.exit('%s: not at %d Hz' % (start, RATE))
  a, b = (int(s * RATE) for s in SPUTTER_SPAN)
  x = source[a:b].copy()
  x -= x.mean()
  x = expand(x, SPUTTER_FLOOR_DB, 0.02)
  fade_in, fade_out = (int(s * RATE) for s in SPUTTER_FADES)
  x[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
  x[-fade_out:] *= np.cos(np.linspace(0.0, 0.5 * np.pi, fade_out))
  return x


def knock():
  """Return a rattle of detonation: pings at about half the firings of 0.3 s."""
  n = int(KNOCK_SECONDS * RATE)
  out = np.zeros(n + int(0.03 * RATE))
  firings = np.arange(0.004, KNOCK_SECONDS, 1.0 / KNOCK_FIRINGS)
  swell = np.sin(np.pi * np.clip(firings / KNOCK_SECONDS, 0.0, 1.0)) ** 0.5
  for at, s in zip(firings, swell):
    if rng.random() > KNOCK_SHARE:
      continue
    at += rng.normal(0.0, 0.0004)
    strength = s * min(1.6, rng.lognormal(0.0, 0.45))
    bore = rng.uniform(0.96, 1.04)
    m = int(0.03 * RATE)
    tt = np.arange(m) / RATE
    ping = sum(a * ring(m, f * bore, tau) for f, a, tau in KNOCK_MODES)
    ping += sum(a * ring(m, f * rng.uniform(0.97, 1.03), tau) for f, a, tau in KNOCK_RINGS)
    ping += 0.35 * band(m, 1500.0, 8000.0) * np.exp(-tt / 0.0004)
    f, a, tau = KNOCK_SLAP
    ping += a * ring(m, f * rng.uniform(0.9, 1.1), tau)
    ping *= 1.0 - np.exp(-tt / 0.00015)
    add(out, at, strength * ping)
  return out * 10.0 ** (KNOCK_PEAK_DB / 20.0) / np.abs(out).max()


def main():
  if len(sys.argv) != 2:
    sys.exit(__doc__)
  aircraft = sys.argv[1]
  write(os.path.join(aircraft, 'engine', 'failedstart.wav'), failed_start())
  write(os.path.join(aircraft, 'engine', 'sputter.wav'), sputter(os.path.join(aircraft, 'rotary', 'start.wav')))
  write(os.path.join(aircraft, 'engine', 'knock.wav'), knock())


main()
