"""Makes the slipstream, the rush of the air past an open cockpit, sounds/ambient/slipstream.ogg, from
Flixberry Entertainment's "strong wind blowing" (CC-BY 4.0; see sounds/ambient/SOURCES.md).

The recording is some twenty seconds of a strong wind, which then fades away over its last fifty. Its
fade is undone, and its swells are evened out a little, so that some forty seconds of it is one steady
wind. That is looped with a crossfade, so that it has no seam, and set to a level a little over the
gusts' wind_7, as the slipstream is heard over a throttled engine. The client game pitches it by the
airspeed, and sets its gain.

It needs ffmpeg, to read the mp3, oggenc, to write the ogg, and numpy:

    python3 -I scripts/aces/slipstream.py "<path to strong wind blowing_0.mp3>" target/aces/sounds/ambient/slipstream.ogg
"""

import subprocess
import sys
import tempfile
import wave

import numpy as np

RATE = 44100

# the windows in which its loudness is measured, in seconds
WINDOW = .25

# the wind at full strength, before its fade, whose level the faded wind is raised back to
STEADY = (6., 24.)

# the fade, over which a line is fit to its loudness, and undone
FADE = (26., 60.)

# the share of a swell's rise over its neighbourhood that is taken back, and the neighbourhood, in seconds
LEVELING = .6
NEIGHBOURHOOD = 1.

# the wind that is looped, in seconds of the recording, and the crossfade at the loop's seam
LOOP = (4.5, 46.)
CROSSFADE = 2.

# the loop's level, in dB RMS: wind_7 is -30
LEVEL = -24.


def read(path):
    raw = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2",
                          "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def loudness(x):
    """The loudness of each window, in dB, and the time of its middle."""
    n = int(RATE * WINDOW)
    count = len(x) // n
    mono = x[:count * n].mean(axis=1).reshape(count, n)
    db = 20 * np.log10(np.sqrt((mono ** 2).mean(axis=1)) + 1e-9)
    return db, (np.arange(count) + .5) * WINDOW


def apply(x, times, gain_db):
    t = np.arange(len(x)) / RATE
    return x * (10 ** (np.interp(t, times, gain_db) / 20))[:, None]


def main(src, dst):
    x = read(src)
    x -= x.mean(axis=0)

    # undo the fade: raise the wind back to its level before it, along the line fit to the fade
    db, times = loudness(x)
    steady = np.median(db[(times >= STEADY[0]) & (times < STEADY[1])])
    fading = (times >= FADE[0]) & (times < FADE[1])
    slope, intercept = np.polyfit(times[fading], db[fading], 1)
    x = apply(x, times, np.maximum(0., steady - (intercept + slope * times)) * (times >= STEADY[1]))

    # even out its swells, a share of each one's rise over its neighbourhood
    db, times = loudness(x)
    k = max(1, int(NEIGHBOURHOOD / WINDOW))
    smooth = np.convolve(np.pad(db, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="same")[k:-k]
    x = apply(x, times, -LEVELING * (smooth - np.median(smooth)))

    # loop it, crossfaded with equal power, as two stretches of a wind are not alike
    start, end = int(LOOP[0] * RATE), int(LOOP[1] * RATE)
    fade = int(CROSSFADE * RATE)
    length = end - start - fade
    s = x[start:end]
    loop = s[:length].copy()
    phase = np.linspace(0., np.pi / 2, fade)[:, None]
    loop[:fade] = s[:fade] * np.sin(phase) + s[length:length + fade] * np.cos(phase)

    loop *= 10 ** ((LEVEL - 20 * np.log10(np.sqrt((loop ** 2).mean()))) / 20)
    peak = np.abs(loop).max()
    if peak > .95:
        loop *= .95 / peak

    db, _ = loudness(loop)
    print(f"slipstream: {length / RATE:.1f} s, {20 * np.log10(np.sqrt((loop ** 2).mean())):.1f} dB RMS, peak "
          f"{np.abs(loop).max():.2f}, its loudness within {np.std(db):.2f} dB (std) of a quarter second's, "
          f"slope of the fade undone {slope:.2f} dB/s")

    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((np.clip(loop, -1., 1.) * 32767).astype("<i2").tobytes())
        subprocess.run(["oggenc", "-Q", "-q", "6", "-o", dst, tmp.name], check=True)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
