# Miscellaneous sounds: sources

The other files in this folder (`chat.wav`, `hit_*.wav`, `ominous_bwah.ogg`, `teamchat.wav`, `teleport.wav`,
`water_*.wav`) are Quetoo's own, shared with it.

## `recall.ogg`: the bugle call that ends a match

The U.S. Army's bugle call "Recall", which signals that duties and drills cease, played at the end of a match
(the game's intermission). It is the file [Recall.mp3](https://commons.wikimedia.org/wiki/File:Recall.mp3) on
Wikimedia Commons, a work of a U.S. Army soldier or employee, which is in the public domain in the United
States (U.S. government work).

Made by decoding that MP3 (96 kbps, 44.1 kHz, stereo, 10.3 s), raising it 3.5 dB, so that its peak is at
-2.2 dBFS, as the sting it replaces, and encoding it with `oggenc -q 6`: Ogg Vorbis, 44.1 kHz, stereo.

SHA-256 of the original MP3: `ce993e470d4fd5d33c0c29b5ad526dc6e55c5e4dc0afe72268856abd5df6b533`
SHA-256 of `recall.ogg`: `061f31fbfd67d11ff9b38527afabb53359c9f5db718bca8147c0c472488e5fff`

It is a modern recording of a call that the Army used well before 1917.
