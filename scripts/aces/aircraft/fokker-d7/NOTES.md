# The Fokker D.VII

The aircraft has no rebuild script. Its maps are hand-made, and its conversion is told in
`target/aces/docs/models-fokker-d7.txt`. The D.VIIF wears its model.

**29 December: thinned.** `../../acthin.py fokker-d7`, last of all: 141,909 triangles to 134,304 in all its parts, in 42
seconds. Triangles are only taken out, those that each part hides itself; no corner is moved. The airframe, with its
Mercedes, had 118,329 and has 110,931. Looked at in 582 pictures before and after: 93 pixels of 402 million differ, 12
in patches, none of sky through the skin; from 49 places of the seat, no sky in 4,050 pictures. A thinned OBJ is marked,
and is neither baked nor thinned again: to change anything earlier, bring back the OBJs from db49091c. Not seen in the
game.
