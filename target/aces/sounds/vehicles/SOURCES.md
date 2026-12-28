# Vehicle sounds: sources

What a lorry, a locomotive and a ship sound like, and where each came from. Each is one loop, which the client
game plays where a vehicle that has an engine is running, on every vehicle that names it in its `vehicle.json`
(`"sound": "vehicles/lorry"`), at one pitch at every speed. The vehicles that name none, a horse wagon and the
cars of a train, make none.

| File | Played by | Source | Licence |
|---|---|---|---|
| `lorry.wav` | `lorry`, `german-lorry`, `liberty-truck`, `staff-car` | "R19-48-Old Large Truck Start Idle Out.wav", craigsmith, Freesound 487161 | CC0 |
| `locomotive.wav` | `locomotive`, `jinty` | "Steam Train.wav", Benboncan, Freesound 58293 | CC BY 4.0 |
| `ship.wav` | `barge`, `tug`, `v-class-destroyer` | "Running ship steam engine", derplayer, Freesound 587171 | CC0 |

## Credit

`locomotive.wav` is "Steam Train.wav" by Benboncan, from Freesound
(https://freesound.org/people/Benboncan/sounds/58293/), under the Creative Commons Attribution 4.0 licence
(https://creativecommons.org/licenses/by/4.0/). It was cut to a loop of 32 chuffs, and its level set: changes, as the
licence asks them marked. Its whistle is not in it.

## The files

They are made from the public previews (the high-quality MP3) of Freesound's sounds, which need no login: the originals
do, and are lossless, which would serve better. Each is mono, 16 bit, at its preview's rate, and one loop, a whole number
of its engine's beats long (measured from the envelope of the sound, as the engine loops' beats are in "The loops' beats" of
`../aircraft/SOURCES.md`), cut where its join keeps the beat across the seam and is no more out of the ordinary than any
other place in it. The seam is crossfaded at equal power from the sound that follows the loop, so that it joins itself
without a step. Each was then brought to -17 dBFS RMS, which leaves each peak under -1 dBFS.

| File | Rate | Length | Of | The beat | Cut from |
|---|---|---|---|---|---|
| `lorry.wav` | 48 kHz | 2.8810 s | an idle that holds steady from 6 to 64 s | 75 firings, 26 a second (0.0384 s) | 13.27 s of the preview, crossfade 30 ms |
| `locomotive.wav` | 44.1 kHz | 3.7222 s | a train at line speed, from 50 to 62 s | 8 turns of the wheels, 32 chuffs, 8.6 a second, four to a turn | 52.96 s of the preview, crossfade 30 ms |
| `ship.wav` | 44.1 kHz | 3.0999 s | a paddle steamer's compound engine | 3 beats of 1.0319 s, one to two strokes | 1.26 s of the preview, crossfade 30 ms |

`lorry.wav`'s beat is the weak one: its engine does not fire evenly, and wanders by 0.13 of a beat in the preview itself,
so the seam keeps it as well as the preview does (0.04 of a beat across it). The locomotive's beat across the seam moves 0.016
of a chuff and 0.024 of a turn, and the ship's 0.004 of a beat.

`ship.wav` plays on every vessel, steam or diesel, a tug, a barge or a destroyer: it was chosen to.

SHA-256:

- `lorry.wav`: `64002c21f2a1e4dd8d211435f74db42741111141d1764f2e07ee49d204fc7e74`
- `locomotive.wav`: `5032fa5bbd63bf0da96ba336822f4ed367b3d54122a2452e9817665cc69b47f7`
- `ship.wav`: `2bb29575b67fae0a7c2f8c8cdbc5428c2b9f7063572eb088d1dace24d6bffd9b`
