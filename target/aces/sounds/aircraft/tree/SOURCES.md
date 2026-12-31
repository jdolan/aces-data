# The sound of an aircraft in a tree: source

`crash.wav` is what an aircraft sounds like as it strikes a tree's trunk or passes through its crown: the client game plays it once
for each meeting with the trees, where it happens, louder the faster the aircraft flies and a little higher or lower each time.

It is a recording, under CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/): "A Tree Falling Down", by ecfike,
https://freesound.org/people/ecfike/sounds/139952/. Freesound serves a file only to a signed-in visitor, so this is the preview that
it serves to all, 128 kbit/s MP3. It was decoded to mono at 44.1 kHz, high-passed at 40 Hz, normalized to -16 LUFS with its peaks
held under -2 dBFS, and trimmed to begin on the crack, 1.9 s from 1 s in, with ffmpeg: 16 bit WAV.
