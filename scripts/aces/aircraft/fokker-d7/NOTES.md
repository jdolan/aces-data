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

It takes three minutes the first time and one after, and needs numpy, scipy, Pillow and OpenCV (the Camel's relief.py, whose tools it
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
- **The liveries' colour:** the model's own scheme (checks, the fin's serial and cross, Mimmi.) showed through
  every livery painted over it. A plain coat is now its paint's own colour with the weave (`clean`), lozenge and
  Gabriel's streaks have the squares divided out (`unchecked`), and the painter's thin lines on the lozenge are
  gone (`overspray`). A coat is no one even colour: the second version's read as plastic. It keeps the shipped
  sheet's wear, taken from the model's white squares alone and carried lengthwise over the black ones, and gains
  brushwork, soot and oil behind the engine and along the belly, dust low and aft, and a very faint shade at the
  frame's tubes and the author's seams. The fuselage's straight crosses are drawn anew as two bars, and the edge
  between two paints is soft; Hantelmann's skulls keep their eyes, nose and teeth (`DRAWN`).
- **A coat's contrast**, as the standard deviation of its light between 3 and 24 texels, and 3 and 60, over its
  mean, in a box of the left side with no marking; the shipped sheet within the model's white squares, then this
  one over the whole box: Goering 0.036 and 0.044, now 0.045 and 0.048; Udet 0.032 and 0.039, now 0.040 and 0.044;
  Beaulieu 0.054 and 0.106, now 0.054 and 0.115; Hantelmann 0.053 and 0.073, now 0.058 and 0.075; the Dutch
  0.037 and 0.047, now 0.049 and 0.061. Jasta 12's bolt crosses every box tried, and it is not measured. It must
  not fall under the shipped sheet's. The first day's version brought a white fin toward the red of the sides about it: each paint
  is measured by itself now. When this is changed, compare each livery with the shipped one by numbers (hue moved
  by more than 0.1, patch by patch) and look at every patch: `scripts/aces/achue.py --against <commit> --sheet
  out.jpg <the .jpg files>` lists them and cuts them out, the old beside the new.
- **The maps' files:** `hull_norm.png` (1.7 MB) and `wings_norm.png` (1.9 MB), every value odd, and specular maps
  with even values, 25 MB in all for the 18 of them: the game's BC7 keeps such texels whole.
- **Not good yet:** Beaulieu's two blues are one paint to `clean`, being of one hue: the edge between them is a
  soft gradient where the shipped sheet has a line, and a few squares show faintly beside it, forward of the
  emblem; Gabriel's fuselage crosses lie on its streaks, which are no plain coat, and keep their stepped edges
  and the model's print in their white; a dark wedge stays at the forward foot of the fin, smaller than it
  was: it looks like stretched texels at the sheet's seam, and not the black check that `sheet` now paints
  out there, but its cause was not looked into; the skulls' grey shade under the jaw went with the squares; the small
  outlined boxes low on each side are the model's own stencils, and stay; the default's lozenge fin keeps the
  ghost of the serial; a few specks of paint are left on the lozenge of Gabriel's and Hantelmann's wings; the
  ply's teeth shine much on the Dutch green seen from above; the author's normal map has no lacing seam nor
  inspection panel on the sides, so none is shaded; the engine, guns and cockpit were judged from the nose and
  the rear quarter only.
- Pictures: `aces-sources/pictures/relief/fokker-d7/` (before-NN and after-NN, the same twenty views, ten of the
  default and ten of the liveries; look-NN, both sides and the top of the default and each livery; n28-NN, the
  Nieuport 28 at the first ten; d7f-NN, the D.VIIF).
