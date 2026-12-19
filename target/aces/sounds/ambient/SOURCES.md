# Ambient sounds: sources

## `wires.wav`: the whistle of a biplane's bracing wires

Synthesized, not sampled, by `scripts/aces/wirewhistle.py` (`python3 -I scripts/aces/wirewhistle.py
target/aces/sounds/ambient/wires.wav`): seeded white noise through three narrow resonators at 690,
1040 and 1530 Hz, each swelling slowly, with the filter run about the loop so that it has no seam.
Mono, 16 bit, 22.05 kHz, 6 s. It has no source and no third party; it is this repository's own work.

SHA-256: `7639a4e4f01efa50b66e95291bfcc17f9bce12bcb6c5e4905ce36114e6c34a64`

The engine plays it pitched by the airspeed, from about half of its recorded pitch to nearly twice
it, as the note of a wire in the wind is in proportion to the speed of the air.

## `wind_3.wav` and `wind_7.wav`: the gusts, and now the slipstream

Copied from quetoo-data's `target/default/sounds/ambient/`, unchanged. The gusts on the ground use
them, and in flight the slipstream's hiss (`wind_3`) and rush (`wind_7`) do.

## The ambience of the ground: `birds_day.wav`, `birds_dawn.wav`, `crickets_a.wav`, `crickets_b.wav`

The birds of the day and the dawn chorus, and the crickets of the night, which cappy's `misc_sound`
beds play about the listener on the ground (`ambient/birds_day`, `ambient/birds_dawn`,
`ambient/crickets_a`, `ambient/crickets_b`, in `src/aces/maps/cappy-entities.map`). Each is cut from
the recordings below, which are all CC0 1.0 Universal, a public-domain dedication, on the page they
are published at, by `scripts/aces/ambience.py`:

    python3 -I scripts/aces/ambience.py <directory of the downloaded sources> target/aces/sounds/ambient

Each output is stereo, 48 kHz, 16 bit, a seamless loop (its tail crossfaded into its head at equal
power), high-passed (450 Hz for the birds, 1.5 kHz for the crickets) to leave out the recordings'
rumble, normalized to -26 dB RMS and its peaks softly limited.

### The recordings

All are from OpenGameArt.org, whose licence for each is stated on its page as `CC0`, with the licence
text at https://creativecommons.org/publicdomain/zero/1.0/ ("CC0 1.0 Universal Public Domain
Dedication": the person who associated the work with the deed has dedicated it to the public domain by
waiving all of their rights to the work worldwide under copyright law, including all related and
neighbouring rights, to the extent allowed by law; the work may be copied, modified, distributed and
performed, even for commercial purposes, all without asking permission).

| Recording | Page (licence: CC0) | Original | SHA-256 of the original |
|---|---|---|---|
| "Ambient Bird Sounds", isaiah658, 2017-04-14, 30.7 s stereo | https://opengameart.org/content/ambient-bird-sounds | https://opengameart.org/sites/default/files/birds-isaiah658_0.ogg | `359e4e3f9da9d75aac64cede511c7e3ef8b461f9d9f8c230f8f80e44c4b3e35f` |
| "Bird chirping sounds", syncopika, 2014-07-15, 3.0 s | https://opengameart.org/content/bird-chirping-sounds | https://opengameart.org/sites/default/files/birdchirping071414.wav | `bc6e28bd823b653b2abf3384d4147718603af6bcd98e26166345df71a61eeb08` |
| "Crickets Ambient Noise - loopable", Wolfgang_, 2021-09-03, 11.5 s | https://opengameart.org/content/crickets-ambient-noise-loopable | https://opengameart.org/sites/default/files/crickets_1.mp3 | `5b5bd1f744087888c5623543c3ff80be9c2ce106093993e7c8a8492b0280b2c0` |
| "cricket sounds", syncopika, 2014-07-15, 38.5 s | https://opengameart.org/content/cricket-sounds | https://opengameart.org/sites/default/files/cricketsounds090613.wav | `ecc088a3d1ab967202b63a92836dadc47bd08c8ab3f17d8527f620264aa5faf9` |

### The files

| File | Made from | Length | SHA-256 |
|---|---|---|---|
| `birds_day.wav` | Ambient Bird Sounds, from 1.0 s to 29.5 s, seam crossfaded over 2 s | 26.5 s | `3417cc267a4903f33f303a5cdc741f3874b36a03ead3a185a0f75312d8a2cc78` |
| `birds_dawn.wav` | Ambient Bird Sounds three times over, one pitched up 5%, one down 4% and each offset, one with its channels swapped, with Bird chirping sounds scattered four times over them, pitched and offset; the same stretch and seam | 26.5 s | `c7a93cb8c709b44bb6d3e77e2e2e6453bb0e31a820b78cc6aee83e96bc5e87af` |
| `crickets_a.wav` | Crickets Ambient Noise, mixed to mono, its right channel the left rotated by 3.1 s, seam crossfaded over 0.3 s | 11.1 s | `d74fa8ea64140a7c150609e8db34a145c0964b9aa650e5bef5eeb33e68cc43ec` |
| `crickets_b.wav` | cricket sounds, from 0.5 s to 38 s, mixed to mono, its right channel the left rotated by 13 s, seam crossfaded over 1.5 s | 36.0 s | `0f00639cf192229953baac8309360bdbdb6d0851d7d1c59233574c0ec4270adf` |

## `water_2.wav` and `frogs_1.wav`: the rivers, and the frogs on their banks

Copied from quetoo-data's `target/default/sounds/ambient/`, unchanged. The `misc_sound`s that
`sceneryfu --river-sound` stands along cappy's rivers play them.

SHA-256: `water_2.wav` `65c609b450e27595bbd1548df5a9407527f0b4690e347dc624f5d21a79a63a3a`,
`frogs_1.wav` `fc6305dc379032d987c871e56a307d85affdf055ec99782c98702d2402ddbd7c`.

## `slipstream.ogg`: the rush of the air past an open cockpit

"strong wind blowing" by Flixberry Entertainment, https://opengameart.org/content/strong-wind-blowing,
licensed under Creative Commons Attribution 4.0 International (CC BY 4.0),
https://creativecommons.org/licenses/by/4.0/. The original is
https://opengameart.org/sites/default/files/strong%20wind%20blowing_0.mp3 (SHA-256
`261f8a92a9e9c76f8e2f7fa343f583a466511def26f2ff366048931c37f5b542`).

Changed: the fade over its last fifty seconds is undone, its swells are evened out a little, and some
forty seconds of it is looped with a crossfade and set to a level, by `scripts/aces/slipstream.py`:

    python3 -I scripts/aces/slipstream.py "<path to strong wind blowing_0.mp3>" target/aces/sounds/ambient/slipstream.ogg

Stereo, 44.1 kHz, Ogg Vorbis at quality 6, 39.5 s. The client game pitches it by the airspeed, and
sets its gain.
