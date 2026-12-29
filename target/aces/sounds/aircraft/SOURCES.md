# Aircraft sounds: sources

Every engine sound in this directory, and the sounds of a crash, where they came from, and on what
terms. This is their one record: the FlightGear sounds' records, which were
`target/aces/docs/sounds-*.txt`, are folded in below.

## The rotaries, from the Shuttleworth Trust's engine runs

The rotary engines' sounds are cut from the Shuttleworth Trust's own engine-run videos on YouTube,
or synthesized from measurements of them. Jay Dolan's note on their licence: "don't worry about
taking clips from the Shuttleworth Collection their stuff is all public domain." YouTube lists no
licence of its own for these videos (`yt-dlp` reports `NA`).

### Videos

| Video | Uploader | Aircraft and engine |
|---|---|---|
| https://www.youtube.com/watch?v=MsLQhapz7D0, "Sopwith Camel Full Engine Run", 2022-04-21 | The Shuttleworth Trust | Sopwith Camel (Northern Aeroplane Workshops reproduction), Clerget 9B |
| https://www.youtube.com/watch?v=BGGceGFTWf8, "Sopwith Pup Full Engine Run", 2022-03-29 | The Shuttleworth Trust | Sopwith Pup, Le Rhone 80 hp (9C) |
| https://www.youtube.com/watch?v=6BxMIKey9vw, "Bristol M1c Full Engine Run", 2022-04-21 | The Shuttleworth Trust | Bristol M.1C (Northern Aeroplane Workshops reproduction), Le Rhone 110 hp (9J) |

The audio was downloaded alone, with `yt-dlp -f bestaudio`, and decoded to mono at 44.1 kHz.

### Files

Each loop is the stretch of a ground run at full or part throttle where the engine held its speed
steadiest. Its speed was measured from its firing frequency: a nine-cylinder four-stroke rotary
fires 4.5 times a revolution. Each was high-passed at 25 Hz, cut to about 3 s, meant for a whole number
of the engine's cycles (two revolutions), its seam crossfaded over 0.25 s at equal power, normalized to
-16 dBFS RMS, and its peaks above -2 dBFS softly limited. Mono, 16 bit, 44.1 kHz. Measured, by the
beat that each holds in itself, two of them were not whole cycles, and were cut anew: see "The loops'
beats", below.

| File | Engine | Video | From | rpm |
|---|---|---|---|---|
| `sopwith-camel/slowrunning.wav` | Clerget 9B | MsLQhapz7D0 | 2:26.12 | 770 |
| `sopwith-camel/running.wav` | Clerget 9B | MsLQhapz7D0 | 1:23.50 | 903 |
| `sopwith-camel/fastrunning.wav` | Clerget 9B | MsLQhapz7D0 | 1:48.88 | 1117 |
| `nieuport-11/slowrunning.wav` | Le Rhone 9C | BGGceGFTWf8 | 4:19.00 | 623 |
| `nieuport-11/running.wav` | Le Rhone 9C | BGGceGFTWf8 | 1:22.62 | 853 |
| `nieuport-11/fastrunning.wav` | Le Rhone 9C | BGGceGFTWf8 | 1:46.00 | 1029 |
| `nieuport-17/slowrunning.wav` | Le Rhone 9J | 6BxMIKey9vw | 1:37.00 | 818 |
| `nieuport-17/running.wav` | Le Rhone 9J | 6BxMIKey9vw | 0:53.50 | 969 |
| `nieuport-17/fastrunning.wav` | Le Rhone 9J | 6BxMIKey9vw | 2:12.12 | 1117 |
| `rotary/start.wav` | Clerget 9B | MsLQhapz7D0 | 0:07.30 to 0:10.60 | its first coughs and catch |
| `rotary/windmill.wav` | any rotary | none: synthesized | | 605.6 |

Each loop lasts from the time given, 2.8 to 3.3 s; `nieuport-11/running.wav` and `nieuport-17/fastrunning.wav`, 2.8 and 2.9 s,
are the two cut anew.

`rotary/start.wav` is the Camel's start, faded in over 20 ms and out over its last second, and
normalized so that its loudest half second is at -16 dBFS RMS.

`rotary/windmill.wav` is an engine turning with its ignition cut. No ground run holds one steady,
so it is noise shaped to the octave spectrum of the Pup's engine running down after its ignition
was cut (BGGceGFTWf8, 4:30 to 4:31), swelling with its two-bladed propeller and, less, with each
revolution, as the Pup's swish did, at 605.6 rpm. Its period is a whole number of samples
(131072, 2.972 s), so it loops without a seam.

### Where each engine is heard

The client game (`src/cgame/aces/cg_module.c`) gives each rotary the engine it flew, or the nearest
one recorded:

- the Clerget 9B: the Sopwith Camel and the Sopwith Triplane;
- the Le Rhone 9C: the Nieuport 11 and the Caudrons G.3 and G.4, which flew it, and the Airco DH.2's
  Gnome Monosoupape and the Fokker E.III's Oberursel U.I, which none of these videos records;
- the Le Rhone 9J: the Nieuport 17, and the Fokker Dr.I, whose Oberursel Ur.II copied it.

### Measured only

Historical Aviation Film Unit's "Sopwith Camel Rotary Engine Rock 'n' Roll"
(https://www.youtube.com/watch?v=u3DXEsC4Pq8), of a Gnome-engined Camel, reserves its rights. None of
it is in these files. Its blips, at 0:42 to 0:46, were measured to set how the client game cuts and
catches an engine: its firing stops and starts within 0.1 to 0.15 s, and blipped, it is 11 to 13 dB
quieter.

## The loops' beats

An engine's loop that is not a whole number of its beats stumbles each time it wraps: the beat that
the engine makes, of its firings and its cylinders' unevenness, comes a part of a beat early or late
at the seam. Each loop that an engine plays (`engines/*.json` name them) was measured on
2026-12-28: the envelope of its
30 to 800 Hz band, smoothed at 80 Hz, its autocorrelation, and the period of its strongest peak refined at its multiples
over 0.85 of the file, which gives the beat to better than a part in a thousand; its strength is
that peak's height, 0 to 1. A rotary's beat is its cycle of two revolutions (nine firings), at the
rpm it was cut at; an inline engine's is the 9.4 or 25.4 a second that the SPAD's files beat at.
"Slip" is the file's length in beats less the whole number nearest it: how far the beat comes
early (-) or late (+) at each wrap. A beat is clear at a strength of 0.25 and more, and held to a
slip of 0.06 of a beat or less.

| File | Rate | Length | Beat | Strength | Beats in the file | Slip | |
|---|---|---|---|---|---|---|---|
| `spad-s7/running.wav` | 44.1 kHz | 1.9505 s | 0.1061 s | 0.52 | 18.38 | +0.38 beat, +40.7 ms | cut anew |
| `spad-s7/slowrunning.wav` | 22.05 kHz | 3.2970 s | 0.0393 s | 0.42 | 83.89 | -0.11 beat, -4.3 ms | cut anew; its wrap stepped, too |
| `nieuport-17/fastrunning.wav` | 44.1 kHz | 3.0450 s | 0.1075 s | 0.63 | 28.34 | +0.34 beat, +36.3 ms | cut anew |
| `nieuport-11/running.wav` | 44.1 kHz | 3.0697 s | 0.1410 s | 0.32 | 21.78 | -0.22 beat, -31.5 ms | cut anew |
| `nieuport-17/slowrunning.wav` | 44.1 kHz | 3.0639 s | 0.1463 s | 0.49 | 20.95 | -0.06 beat, -8.1 ms | holds |
| `nieuport-11/slowrunning.wav` | 44.1 kHz | 3.2717 s | 0.1927 s | 0.35 | 16.98 | -0.02 beat, -4.5 ms | holds |
| `nieuport-17/running.wav` | 44.1 kHz | 2.8497 s | 0.1239 s | 0.43 | 23.00 | +0.00 beat, +0.5 ms | holds |
| `sopwith-camel/running.wav` | 44.1 kHz | 2.9238 s | 0.1329 s | 0.47 | 22.00 | -0.00 beat, -0.2 ms | holds |
| `sopwith-camel/fastrunning.wav` | 44.1 kHz | 3.1145 s | 0.1075 s | 0.54 | 28.98 | -0.02 beat, -2.0 ms | holds |
| `nieuport-11/fastrunning.wav` | 44.1 kHz | 3.1207 s | 0.1166 s | 0.17 | 26.77 | -0.23 beat, -27.2 ms | no clear beat: left |
| `sopwith-camel/slowrunning.wav` | 44.1 kHz | 2.8068 s | 0.1571 s | 0.12 | 17.87 | -0.14 beat, -21.2 ms | no clear beat: left |
| `fokker-dr1/engine.wav` | 44.1 kHz | 3.9388 s | | 0.37 | | | a pattern of its own: left |

`fokker-dr1/engine.wav` has no single beat: the gaps between the peaks of its envelope run from 0.18
to 0.45 s, and repeat every 3.9388 s, the file's own length, to the millisecond, across its wrap.
Its wrap steps no more than any other place in it. The two with no clear beat have an idle that is
smooth, and a stumble of their weak beat is small; they are left as they were. Held to 0.06, the
rest hold, though the rotaries' beats wander by 0.04 to 0.3 of a beat between one three beats and the
next, in the recordings themselves, which no seam can be asked to better.

### The four cut anew

Each is a loop of a whole number of the file's own beats, taken from inside the file as it was (the
git commit `deb9f84c`), at the position that joins best: by how the beat is kept across the seam (the
beat's phase over the three beats before it against after it), by its step, level and spectrum
against the same at other places in the loop, and by its loudness against the file's. The seam is
crossfaded at equal power over the samples that follow the loop, which the file has. The sample rate,
the pitch (the strongest peaks of the spectrum are at the same frequencies; each third-octave band
within 0.5 dB), the loudness (RMS, within 0.1 dB), the format and the name are the file's. Its
rpm, as `engines/*.json` name it, is the file's. Nothing else was changed.

| File | From (sample) | Length | Beats | Crossfade | Beat moves across the seam | Slip: before, after | SHA-256 before | SHA-256 after |
|---|---|---|---|---|---|---|---|---|
| `spad-s7/running.wav` | 3080 | 74890 (1.6982 s) | 16 | 3528 | -0.017 (was -0.441) | +0.38, +0.00 | `4348e1d2...efbd1cb44` | `07402a8b...c2bfb1d` |
| `spad-s7/slowrunning.wav` | 440 | 68462 (3.1049 s) | 79 | 1764 | -0.043 (was +0.051) | -0.11, -0.04 | `75667a7d...b21` | `9895c72e...ac95c55` |
| `nieuport-11/running.wav` | 6820 | 124325 (2.8192 s) | 20 | 882 | -0.003 (was +0.006) | -0.22, -0.00 | `680bff58...d407d` | `4251758b...e7fb` |
| `nieuport-17/fastrunning.wav` | 2200 | 127775 (2.8974 s) | 27 | 882 | +0.060 (was -0.235) | +0.34, -0.04 | `2f8a91ed...e820535` | `2f57c5c4...c423733` |

`spad-s7/running.wav` is a hard-limited file (1.7% of its samples are at full scale): its loop is at
the same loudness (-8.29 dB RMS against -8.22), and so, to keep its peaks under full scale as
the file's are, is softly limited above 0.8 (a knee of tanh) at 4.8% of its samples, as many as the
file has above 0.8.

Full SHA-256 sums, before and after:

- `spad-s7/running.wav`: `4348e1d28075a9637560399842cd5e295379ccc81723902d72300b4efbd1cb44`, `07402a8b35976a3d6762de051742b34b6780beed74f821d80f8ddbf60c2bfb1d`
- `spad-s7/slowrunning.wav`: `75667a7d5e95eae965cda8c3edbb7b17312bed738ffdd74aef5c98210d0b9e21`, `9895c72e153b02c389e9c48869c773b7be5a91839de29f47c3c093e399a95c55`
- `nieuport-11/running.wav`: `680bff58d91bfaf7fe85b50975dbd81f37b2e5f799ea2d2b4e4c1d904f7d407d`, `4251758b5fb94637db1b7486f575e0a5d4c256b56fdb4aee14c3459e6156e7fb`
- `nieuport-17/fastrunning.wav`: `2f8a91ed201e62e47004dc851f9f51a10f9807f5bb33fb3a0be278425e820535`, `2f57c5c4b527de49e6ac034fa913852acff8fd7fd7587246ad4dae017c423733`

The SPAD's two files are Emmanuel Baranger's, under the GPL, version 2, from FlightGear's
SPAD-VII (below); they were changed as this section says, on 2026-12-28, for Aces. The other two are
the Shuttleworth Trust's recordings, on the terms of the rotaries above.

## The engine's faults

`engine/` holds what every engine sounds like as it fails: the client game plays them at our own
engine. They are made by `scripts/aces/enginefaults.py` (`python3 -I scripts/aces/enginefaults.py
target/aces/sounds/aircraft`; it needs numpy). Mono, 16 bit, 44.1 kHz.

| File | What it is | Made from |
|---|---|---|
| `engine/failedstart.wav` | a try at starting the engine that does not catch, 2 s | synthesized |
| `engine/sputter.wav` | one cough, as it misfires, 0.25 s | the Camel's start, `rotary/start.wav` |
| `engine/knock.wav` | a rattle of detonation, 0.33 s | synthesized |

`engine/failedstart.wav` is a nine-cylinder engine turned over by hand at about 140 rpm, slowing at
each compression, and coasting to a stop at 1.9 s: at each compression a puff of seeded noise about
600 Hz over a thump, a click as each valve shuts, and the swish of each blade of the propeller. Its
loudest half second is at -30 dBFS RMS. It has no source and no third party; it is this
repository's own work.

`engine/sputter.wav` is the strongest of the Camel's first coughs as it was swung: `rotary/start.wav`
from 0.755 to 1.0 s, which is the Shuttleworth Trust's video MsLQhapz7D0 from 0:08.055 to 0:08.30,
and so on the terms of the rotaries above. Its mean is taken out, its tail is expanded down, 2 to 1,
below 24 dB under its peak, to quieten the wind beneath it, and it is faded in over 4 ms and out over
60 ms. It keeps the level it has in `rotary/start.wav`: its peak is at -6.4 dBFS.

`engine/knock.wav` is the pings of a cylinder 130 mm across, at about half the firings of 0.3 s of a
nine-cylinder engine at 1200 rpm: the cylinder's first three acoustic modes, at about 4.1, 6.8 and
8.5 kHz, ringing out within 2 ms over a click of seeded noise, its fins and head ringing at about 1.6
and 2.6 kHz, and the piston's slap at 450 Hz. Its peaks are at -3 dBFS. It has no source and no
third party; it is this repository's own work.

SHA-256 (made with numpy 2.4.2; another version of numpy may round the last bit of some samples
differently):

- `engine/failedstart.wav`: `a11b7061380d454794266e2cdc6d956025389cec3bc36aca4647bcdef51ebe21`
- `engine/sputter.wav`: `3d25f31c5dbfed8713ddf2c3f198a443ef9398ad68c8c682144e4d1f0732ffc3`
- `engine/knock.wav`: `0ccc387b2eb03790e26e818d98e798ee13c8e8c693d082f334a60a0af98636bd`

No recording of an engine turned over without catching, or of one knocking, was found that would
serve: the CC0 ones on Freesound were cars' and modern aircraft's electric starters, a car's rod
knock, which is not detonation, or effects from the old Hollywood studio libraries, which this
repository does not take.

## A crash

`crash/` holds what an aircraft sounds like as it crashes: the client game plays them where one
strikes the ground. They are made by `scripts/aces/crash.py` (`python3 -I scripts/aces/crash.py
target/aces/sounds/aircraft`; it needs numpy and scipy). Mono, 16 bit, 44.1 kHz.

| File | What it is | Made from |
|---|---|---|
| `crash/crunch.wav` | an airframe of wood, wire and fabric breaking up against the ground, 1.8 s | synthesized |
| `crash/fire.wav` | its spilled fuel and its wood burning, a loop of 4 s | synthesized |

`crash/crunch.wav` is the blow, a low sweep from 75 to 38 Hz under a burst of noise below 180 Hz;
120 cracks of its spars and ribs splintering, each a click of noise and two or three damped modes
of wood between 350 Hz and 3.5 kHz, thick in the first half second and thinning out over the next;
its fabric tearing, noise between 0.9 and 4 kHz fluttering at 25 to 45 Hz; and eight duller knocks
of the wreckage falling back. The client game plays it over the bomb's burst, `weapons/common/
explosion.wav`, which stands for its fuel going up. Its peaks are at -1 dBFS.

`crash/fire.wav` is a roar of noise below 220 Hz that swells and sinks, a hiss of noise between 2
and 7 kHz, and a crackle of about 28 snaps a second, each a click and two damped modes between 1.2
and 5 kHz. Every part of it repeats over its 4 s, so that it loops without a seam. It is at -20 dBFS
RMS.

Both have no source and no third party; they are this repository's own work, and are dedicated to
the public domain under CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/).

SHA-256 (made with numpy 2.4.2 and scipy 1.17.1; other versions may round the last bit of some
samples differently):

- `crash/crunch.wav`: `222953909766bcc0ab518761f63fa7f55ef6371eb4a11ab76c0d4b53e61b793c`
- `crash/fire.wav`: `8e6d64cbfa6141c54b67c8a101e95a0798060eec43ab89194335dee7d3989880`

Recordings of crashes, which are of modern aircraft and cars, or are effects from the old Hollywood
studio libraries, were not looked for: an airframe of wood and fabric breaking up is no sound any
of them makes.

## The Clerget of FlightGear's Sopwith Camel

`fokker-dr1/engine.wav` is `sopwithCamel/Sounds/yasim/leclerget.wav`, unmodified: mono, 16 bit, at
44.1 kHz. It is the Clerget rotary of FlightGear's Sopwith Camel (YASim), by AJ MacLeod and Vivian
Meazza, from FlightGear's aircraft download:
https://mirrors.ibiblio.org/flightgear/ftp/Aircraft-2024/sopwithCamel.zip

It was the Fokker Dr.I's, and every rotary's, until the Shuttleworth Trust's recordings replaced
it. It is now heard only from the Siemens-Schuckert D.IV's counter-rotary Siemens-Halske Sh.III,
which none of those videos records. It is looped, and pitched in proportion to the engine's speed,
at its own pitch at 1800 rpm, the D.IV's rated speed of its cylinders against its crankshaft, from
0.3 to 1.4. `Sounds/yasim/sopwithCamel-sound.xml` pitches it at 0.3 plus 0.0008 times the rpm, to
at most 1, which reaches its own pitch near full power as well.

Licence: the GNU General Public License, version 2 or later,
https://www.gnu.org/licenses/old-licenses/gpl-2.0.html. FlightGear distributes aircraft under the
GPL, version 2 or later (https://www.flightgear.org/about/policy/), and `sopwithCamel.zip` has no
licence file of its own, so FlightGear's terms cover it.

## The SPAD VII's Hispano-Suiza, from FlightGear's SPAD-VII

`spad-s7/running.wav` is `Sounds/running.wav`, and `spad-s7/slowrunning.wav` is
`Sounds/slowrunning.wav`, trimmed on 2026-12-28 to a whole number of the engine's beats, and
otherwise unmodified (see "The loops' beats", below, for what was changed, which the licence asks
us to mark): mono, 16 bit, at 44.1 and 22.05 kHz. They are the engine of
FlightGear's SPAD-VII by Emmanuel Baranger, in FGAddon:
https://sourceforge.net/p/flightgear/fgaddon/HEAD/tree/trunk/Aircraft/SPAD-VII/Sounds/
(Subversion: https://svn.code.sf.net/p/flightgear/fgaddon/trunk/Aircraft/SPAD-VII, revision 21878).

Every inline engine is heard with them. Each is looped, and pitched by the engine's speed as
`Sounds/spadvii-sound.xml` pitches it: running at 0.00066 times the rpm, and slowrunning, below
1100 rpm, at 0.0006 times it.

Licence: the GNU General Public License, version 2,
https://www.gnu.org/licenses/old-licenses/gpl-2.0.html. `Aircraft/SPAD-VII` holds the GPL, version
2, as its COPYING, and FGAddon hosts aircraft under the GPL, version 2 or later:
https://www.flightgear.org/about/policy/
