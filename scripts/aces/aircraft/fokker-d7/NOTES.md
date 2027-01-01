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

**1 January 2027: relief and gloss.** `relief.py`, beside this note, is the aircraft's first script, and says at its
head what it draws and why. Run it from the checkout, last of all:

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/fokker-d7/relief.py

It takes a little over a minute, and needs numpy, scipy, Pillow and OpenCV (the Camel's relief.py, whose tools it
uses, imports it). It writes the hull's and the wings' normal maps, a specular map and a material for each of
their liveries, and once, by a stamp (`relief.json` beside the maps), each livery's colour: a second run changes
nothing.

- **Kept:** the author's maps for all that is no cloth (the nose's panels, louvres and fasteners, the fittings, the
  radiator), and the whole of `floaters`, `engine`, `gun`, `cockpit` and `glass`, which it does not touch. On the
  wings the author's ribs, a raised bar each, stay under the new sag.
- **Its sources:** `src/aces/aircraft/fokker-d7/<skin>_norm.jpg`, the author's normal maps; `shipped/`, the hull's
  and the wings' specular maps as they shipped until today; `<skin>.jpg`, the model's own checked paint, which says
  where the checks lay; and `paint/`, where each livery's paint covers the lozenge, which the script measures from
  a livery the first time it meets it. To begin again from the liveries' painter (`acdetail.py build`), delete
  `relief.json` and `paint/` and run this after it.
- **Materials:** `hull*.mat` and `wings*.mat` are the script's: roughness 1 (Jay's 2 and 8 are in the maps),
  specularity 3.25 and 2.75 (the wings' was 1.25). `acmaterials.json` and `acdetail.json` still hold what the older
  scripts wrote, and are stale for these two sheets.
- **Mixed sheets, none flagged as metal** (bare metal's share by faces, by area and by texels): `hull` 3.0%, 2.4%,
  3.6% (the radiator's core, the tail's fittings and horns); `cockpit` 37%, 15%, 16% (the tank, tubes and controls,
  among wood, leather and the cloth's inner face); `floaters` under 0.1%. `engine` and `gun` keep `surface "metal"`;
  the gun's sheet also holds the cartridge belts.
- **Not good yet:** Goering's white still shows a trace of the squares in a low light, and of Mimmi. on the upper
  wing; the fuselage keeps a few thin dark lines where the author drew the frame; the wings' undersides were looked
  at from few angles; the engine, guns and cockpit were judged from the nose and the rear quarter only, as the
  viewer's camera does not come closer than the upper wing.
- Pictures: `aces-sources/pictures/relief/fokker-d7/` (before-NN and after-NN, the same twenty views, ten of the
  default and ten of the liveries; n28-NN, the Nieuport 28 at the first ten; d7f-NN, the D.VIIF).
