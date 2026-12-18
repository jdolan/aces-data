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
