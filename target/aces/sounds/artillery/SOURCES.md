# Artillery sounds: sources

## `whistle.wav`: the whistle of a shell in flight

Synthesized, not sampled, by `scripts/aces/shellwhistle.py` (`python3 -I scripts/aces/shellwhistle.py
target/aces/sounds/artillery/whistle.wav`; it needs numpy): a note at 900 Hz with weaker harmonics at
1800 and 2700 Hz, each partly a steady tone and partly a band of seeded noise about it, its pitch and
level wandering a little and slowly, over the rush of the air, 6 dB down: seeded noise from about 300 Hz
to 4 kHz, fluttering. Every part of it is periodic over the loop, so that the loop has no seam and needs
no crossfade. Mono, 16 bit, 44.1 kHz, 4 s, at -16 dBFS RMS, its peaks at -2.6 dBFS. It has no source
and no third party; it is this repository's own work.

SHA-256: `6c1a192da2f99d10a736fda88922b6a9e7574c414b54e745bc7f1fdda27c12f3` (made with numpy 2.5.3; another
version of numpy may round the last bit of some samples differently)

The sound is steady, and not a falling whistle: the game loops it on the shell, and the shell's approach,
its Doppler and its distance make the sweep and the swell. A falling bomb plays it too, pitched up.

It is synthesized because no recording found would serve: the shell and bomb whistles on Freesound and
OpenGameArt under CC0 or CC BY were one-shot falling whistles, most of them synthesized, with no steady
stretch to loop, or effects from the old Hollywood studio libraries, which this repository does not take.
