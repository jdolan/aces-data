#!/usr/bin/env python3
"""Synthesizes sounds/artillery/whistle.wav: the whistle of a shell in flight, which the game loops on
the shell itself, and pitched up on a falling bomb.

The sound is steady: the game makes the sweep and the swell, by Doppler, the approach and the falling
off with distance, so the loop holds one note. That note is 900 Hz, with two weaker harmonics, each
partly a steady tone and partly a band of noise about it, its breath; its pitch and level wander a
little, slowly, as the air shed from the shell's base does. Beneath it, 6 dB down, air rushes past:
noise from about 300 Hz to 4 kHz, falling off toward the top, and fluttering as turbulence does.

Every part is built around the loop: the noise is filtered in the frequency domain, which is circular,
each wobble is periodic over the loop, and each note's frequency makes a whole number of cycles in it,
so that the loop has no seam, and needs no crossfade. White noise from a fixed seed is the only
material. Nothing is sampled: the sound is made here, entirely. It needs numpy.

    python3 -I scripts/aces/shellwhistle.py target/aces/sounds/artillery/whistle.wav

Mono, 16 bit, 44.1 kHz, 4 s, at -16 dBFS RMS.
"""

import sys
import wave

import numpy as np

RATE = 44100
SECONDS = 4
N = RATE * SECONDS
SEED = 1916

# the note, in Hz; F0 * SECONDS must be whole, so that the note closes on itself at the loop
F0 = 900.0

# (harmonic, amplitude, spread in Hz): the spread is the standard deviation of the Gaussian band of
# noise that is the partial's breath
PARTIALS = ((1, 1.0, 40.0), (2, 0.25, 60.0), (3, 0.08, 80.0))

# of each partial's power, the share that is a steady tone; the rest is narrow noise, its breath
TONE = 0.55

# the pitch's wander, as a fraction of it: a slow swing, and a random drift between 0.5 and 3 Hz
PITCH_SWING = 0.004
PITCH_DRIFT = 0.005

# the note's level's wander: a slow swing, and a random drift between 0.25 and 4 Hz
LEVEL_SWING = 0.06
LEVEL_DRIFT = 0.05

# the rush of the air: its band, its tilt (amplitude falls as frequency ** -RUSH_TILT), its level
# relative to the note's, and its flutter, a random drift between 3 and 30 Hz and a slower one
RUSH_BAND = (300.0, 4000.0)
RUSH_TILT = 0.35
RUSH_LEVEL = 0.5
RUSH_FLUTTER = 0.18
RUSH_SWELL = 0.06

# the output's RMS level, in dBFS, and the ceiling beneath which its peaks are softly limited; as it
# is, no peak reaches the limiter, which is only a guard for a change to the sound
TARGET_DB = -16.0
CEILING_DB = -1.5

assert (F0 * SECONDS).is_integer()

rng = np.random.default_rng(SEED)
t = np.arange(N) / RATE


def drift(lo, hi):
  """Return a random signal, periodic over the loop, with its energy between lo and hi Hz; unit RMS."""
  freqs = np.fft.rfftfreq(N, 1.0 / RATE)
  band = (freqs >= lo) & (freqs <= hi)
  spectrum = np.zeros(len(freqs), dtype=complex)
  spectrum[band] = rng.standard_normal(band.sum()) + 1j * rng.standard_normal(band.sum())
  x = np.fft.irfft(spectrum, N)
  return x / np.sqrt(np.mean(x ** 2))


def swing(cycles, phase):
  """Return a sine of a whole number of cycles over the loop."""
  return np.sin(2.0 * np.pi * cycles * t / SECONDS + phase)


def breath(width):
  """Return complex noise at baseband, periodic over the loop, of Gaussian spread width Hz; unit power."""
  freqs = np.fft.fftfreq(N, 1.0 / RATE)
  spectrum = (rng.standard_normal(N) + 1j * rng.standard_normal(N)) * np.exp(-0.5 * (freqs / width) ** 2)
  z = np.fft.ifft(spectrum)
  return z / np.sqrt(np.mean(np.abs(z) ** 2))


def integrate(x):
  """Return the integral of x, which has no mean, as a signal that is periodic over the loop."""
  freqs = np.fft.rfftfreq(N, 1.0 / RATE)
  spectrum = np.fft.rfft(x)
  spectrum[0] = 0.0
  spectrum[1:] /= 2j * np.pi * freqs[1:]
  return np.fft.irfft(spectrum, N)


def whistle():
  """Return the note: its partials, each a tone and a breath, on one wandering pitch."""
  deviation = F0 * (PITCH_SWING * swing(2, 0.7) + PITCH_DRIFT * drift(0.5, 3.0))
  phase = 2.0 * np.pi * (np.mod(F0 * t, 1.0) + integrate(deviation - deviation.mean()))
  level = 1.0 + LEVEL_SWING * swing(3, 2.3) + LEVEL_DRIFT * drift(0.25, 4.0)
  out = np.zeros(N)
  for harmonic, amplitude, width in PARTIALS:
    tone = np.cos(harmonic * phase + rng.uniform(0.0, 2.0 * np.pi))
    noise = np.real(breath(width) * np.exp(1j * harmonic * phase))
    out += amplitude * (np.sqrt(TONE) * tone + np.sqrt(1.0 - TONE) * noise)
  return level * out


def rush():
  """Return the rush of the air: band-limited, tilted noise, fluttering; unit RMS."""
  freqs = np.fft.rfftfreq(N, 1.0 / RATE)
  f = np.maximum(freqs, 1.0)
  lo, hi = RUSH_BAND
  shape = (f / lo) ** 2 / np.sqrt(1.0 + (f / lo) ** 4)  # a second-order high pass
  shape /= np.sqrt(1.0 + (f / hi) ** 4)  # a second-order low pass
  shape *= (f / 1000.0) ** -RUSH_TILT
  shape[0] = 0.0
  spectrum = (rng.standard_normal(len(freqs)) + 1j * rng.standard_normal(len(freqs))) * shape
  x = np.fft.irfft(spectrum, N)
  x *= 1.0 + RUSH_FLUTTER * drift(3.0, 30.0) + RUSH_SWELL * drift(0.25, 1.0)
  return x / np.sqrt(np.mean(x ** 2))


def limit(x, ceiling):
  """Softly limit the peaks of x above nine tenths of the ceiling; leave the rest untouched."""
  knee = 0.9 * ceiling
  over = np.abs(x) > knee
  y = x.copy()
  y[over] = np.sign(x[over]) * (knee + (ceiling - knee) * np.tanh((np.abs(x[over]) - knee) / (ceiling - knee)))
  return y


def main():
  note = whistle()
  mix = note + RUSH_LEVEL * np.sqrt(np.mean(note ** 2)) * rush()
  mix *= 10.0 ** (TARGET_DB / 20.0) / np.sqrt(np.mean(mix ** 2))
  mix = limit(mix, 10.0 ** (CEILING_DB / 20.0))
  samples = np.round(np.clip(mix, -1.0, 1.0) * 32767.0).astype("<i2")
  with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(samples.tobytes())


main()
