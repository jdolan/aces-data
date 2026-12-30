# The Fokker D.VII

The aircraft has no rebuild script. Its maps are hand-made, and its conversion is told in
`target/aces/docs/models-fokker-d7.txt`. The D.VIIF wears its model.

**29 December: thinned.** `tools/aircraftfu/convert/acthin.py fokker-d7`, last of all: 141,909 triangles to 134,304 in all its parts, in 42
seconds. Triangles are only taken out, those that each part hides itself; no corner is moved. The airframe, with its
Mercedes, had 118,329 and has 110,931. Looked at in 582 pictures before and after: 93 pixels of 402 million differ, 12
in patches, none of sky through the skin; from 49 places of the seat, no sky in 4,050 pictures. A thinned OBJ is marked,
and is neither baked nor thinned again: to change anything earlier, bring back the OBJs from db49091c. Not seen in the
game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 1,710 triangles: 141,909 to 136,014, where the thinning before left 134,304. Thinned from the OBJs of
db49091c. Looked at old against new from 4,020 places round all that went, 0.5 to 4 m off: 23 pixels of 3,181 million
differ in all the 4,602 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.
