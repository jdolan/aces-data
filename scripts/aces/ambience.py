#!/usr/bin/env python3
"""
Builds aces's ambient beds, the birdsong and the crickets, from the sources that
target/aces/sounds/ambient/SOURCES.md names. It writes birds_day.wav, birds_dawn.wav, crickets_a.wav and
crickets_b.wav to the output directory.

    python3 -I ambience.py <directory of the downloaded sources> <output directory>

It needs ffmpeg. Each file is stereo, 48 kHz, 16 bit, so that it lays a bed about the listener that is
not placed in the world, and each is a seamless loop: the tail of the stretch is crossfaded into its
head at equal power, and the loop is the stretch less the crossfade. Each is high-passed to leave out
the recordings' rumble, normalized to -26 dB RMS, the level of aces's wind and rain loops, and its
peaks softly limited, so that the level's gains sit it quietly beneath the engine.
"""

import os
import re
import subprocess
import sys
import tempfile

RATE = 48000
TARGET_DB = -26.0

STEREO = "pan=stereo|c0=c0|c1=c1"
MONO = "pan=mono|c0=0.5*c0+0.5*c1"


def ffmpeg(*args):
    result = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True)
    if result.returncode:
        sys.exit(result.stderr)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout
    return float(out)


def mean_db(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.search(r"mean_volume: (-?[\d.]+) dB", out).group(1))


def loop(graph, inputs, start, end, cross, out):
    """
    Makes the stretch of `[x]`, the graph's output, from `start` to `end` seconds, a seamless loop: the
    tail's last `cross` seconds crossfaded into the head's first, and the rest after them, so that the
    end runs on into the start.
    """
    chain = (graph + ";[x]asplit=3[xh][xt][xm];"
             f"[xh]atrim={start}:{start + cross},asetpts=PTS-STARTPTS[h];"
             f"[xt]atrim={end - cross}:{end},asetpts=PTS-STARTPTS[t];"
             f"[xm]atrim={start + cross}:{end - cross},asetpts=PTS-STARTPTS[c];"
             f"[t][h]acrossfade=d={cross}:c1=qsin:c2=qsin[f];[f][c]concat=n=2:v=0:a=1[o]")
    args = []
    for i in inputs:
        args += ["-i", i]
    ffmpeg(*args, "-filter_complex", chain, "-map", "[o]", "-ar", str(RATE), "-ac", "2", out)


def finish(path, dest):
    gain = TARGET_DB - mean_db(path)
    ffmpeg("-i", path, "-af", f"volume={gain}dB,alimiter=limit=0.89:level=disabled", "-ar", str(RATE), "-ac", "2",
           "-c:a", "pcm_s16le", dest)
    print(f"{os.path.basename(dest)}: {duration(dest):.2f} s, {mean_db(dest):.1f} dB RMS")


def decorrelated(hp, rotate):
    """A mono mix of the input, as stereo whose right is the left rotated by `rotate` seconds."""
    return (f"[0]{hp},{MONO},asplit=3[l][ra][rb];"
            f"[ra]atrim={rotate},asetpts=PTS-STARTPTS[r1];[rb]atrim=0:{rotate},asetpts=PTS-STARTPTS[r2];"
            f"[r1][r2]concat=n=2:v=0:a=1[r];[l][r]amerge=inputs=2,{STEREO}[x]")


def main():
    src, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    birds = os.path.join(src, "birds-isaiah658_0.ogg")
    chirp = os.path.join(src, "birdchirping071414.wav")
    crick1 = os.path.join(src, "crickets_1.mp3")
    crick2 = os.path.join(src, "cricketsounds090613.wav")

    with tempfile.TemporaryDirectory() as tmp:
        tmpfile = os.path.join(tmp, "loop.wav")
        hp = f"highpass=f=450,aresample={RATE}"

        # birdsong by day: the recording, from after its first second to before its last
        loop(f"[0]{hp},{STEREO}[x]", [birds], 1.0, 29.5, 2.0, tmpfile)
        finish(tmpfile, os.path.join(out, "birds_day.wav"))

        # the dawn chorus: three copies of the recording, pitched against each other and set apart,
        # the second with its channels swapped, and the short chirping clip scattered over them
        k = f"highpass=f=450,aresample={RATE},{STEREO},volume=9dB"
        graph = (f"[0]{hp},{STEREO},asplit=3[a][b0][c0];"
                 f"[b0]asetrate={int(RATE * 1.05)},aresample={RATE},adelay=9000|9000,pan=stereo|c0=c1|c1=c0[b];"
                 f"[c0]asetrate={int(RATE * 0.96)},aresample={RATE},adelay=17000|17000[c];"
                 f"[1]{k},asplit=4[k1][k2][k3][k4];"
                 f"[k1]adelay=2000|2000[d1];"
                 f"[k2]asetrate={int(RATE * 1.1)},aresample={RATE},adelay=11000|11000[d2];"
                 f"[k3]asetrate={int(RATE * 0.93)},aresample={RATE},adelay=19000|19000,pan=stereo|c0=c1|c1=c0[d3];"
                 f"[k4]asetrate={int(RATE * 1.05)},aresample={RATE},adelay=26000|26000[d4];"
                 f"[a][b][c][d1][d2][d3][d4]amix=inputs=7:normalize=0:duration=longest,atrim=0:30,"
                 f"asetpts=PTS-STARTPTS[x]")
        loop(graph, [birds, chirp], 1.0, 29.5, 2.0, tmpfile)
        finish(tmpfile, os.path.join(out, "birds_dawn.wav"))

        # the crickets: two recordings of different lengths, which together do not repeat for a minute
        hp = f"highpass=f=1500,aresample={RATE}"
        loop(decorrelated(hp, 3.1), [crick1], 0.0, 11.4, 0.3, tmpfile)
        finish(tmpfile, os.path.join(out, "crickets_a.wav"))
        loop(decorrelated(hp, 13.0), [crick2], 0.5, 38.0, 1.5, tmpfile)
        finish(tmpfile, os.path.join(out, "crickets_b.wav"))


if __name__ == "__main__":
    main()
