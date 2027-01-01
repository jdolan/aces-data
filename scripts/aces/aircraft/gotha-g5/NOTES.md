# gotha-g5: where its polishing stands, 25 December 2026

- **State:** polish-gotha `16c47680` (last pass, 25 Dec). Night lozenge over a clean skin, chipped and oil-wept nacelles,
  a pale birch-ply cockpit with a dark board and white-faced German dials, each with its own face, name and needle,
  and black Mercedes engines laid out on a sheet of their own with some painted detail.
- **Rebuild:** from a clean checkout, `scripts/aces/aircraft/gotha-g5/rebuild.sh`, twice; the second run must leave
  `git status` clean. Then `acmaps.py --list` (silent) and check_aces. NOT proven: the whole rebuild.sh has not been
  run since it began calling engine.py and cockpit.py (each was run twice alone, same output), nor check_aces since
  4a0e1ab5. Must not be rebuilt: `guns.*` and every `.mat` but `texture.mat` (acsurfaces/acdetail remake them
  differently; rebuild.sh puts them back from git: keep that line). cockpit.py and engine.py edit `gotha-g5.obj`,
  `wing-left/right.obj` and `model.cfg` in place and print "0 faces" on a second run. engine.py keeps the engine's
  layout in `engine-layout.json`: never delete it while the wings are laid out (the OBJs carry a closing mark line);
  with both checked out from before d868bb77 it is written afresh. One full rebuild.sh ran on 25 Dec (exit 0); it
  rewrote `src/aces/aircraft/gotha-g5/texture.jpg` and `_norm.jpg` a few texels differently (mean 0.001, the
  encoder): put them back from git. Its warning "interior: the source model's UVs are not the OBJ's (IoU 0.884)" is
  the padding and shelf that cockpit.py moved, and is expected. check_aces not run since 4a0e1ab5.
- **Left to do, worst first:**
  1. The pilot's forearms pass into the board's return (`panel` faces, x 4.15..4.35; board face x 4.346, switch boxes
     x 4.09..4.40, yoke x 4.11..4.17). Aircraft's: cut the return to x 4.30 or move the board 15 cm forward.
  2. Engines: laid out and painted (engine.py), but black enamel in the nacelle's shade still reads near black in
     every standard view; the nuts, caps and seams show only faintly in 08. A close look was not had: the viewer
     orbits the aircraft's middle and the upper wing hides the engines. Curled exhaust stubs where the real G.V has
     one collector pipe (geometry). Parts that share a side share texels, so the oil runs repeat on both sides.
  3. The tachometer shows two thin grey lines in a V across its lower half (the `rpm` material's two small side
     parts, z 0.238 and 0.331); the names on the smallest dials blur at the pilot's distance; the switch box and the
     four-holed disc (`mag-switch`) are flat grey.
  4. The plywood is pale birch now (`PLY`, `DECK`); no colour photograph of a Gotha's inside was found.
  5. A thin pale blue rim on the nose gunner's ring from the pilot's eye; lozenge soft close up (124 texels/m);
     possible shin and coat-hem poke-throughs of the crew, unconfirmed.
- **Tried, and no good:** the dial bars as needles at their full 9 mm depth (clubs from the pilot's eye: they are
  1 mm thick now);  new UVs laid over the wood or gunsteel swatches of the atlas (struts.py/metals.py pick
  faces by those rects and steal them); the skin recipe without `rewooded=True` (overlap check fails); shared
  aluminium on the wing tank (white noise; casting instead); copper or bright colours on the engine (toy-like, and
  the photographs show none); pale cast-metal camshaft housing (chalky; it is black enamel); white-on-black dials
  (the wartime photograph shows white faces); mirrored weathering on the top deck (`mirror=False` now).
- **Decisions that must survive:** the serpent and chevrons stay sharp on the default livery (Jay). The side
  window's clouds are the glass's reflection, meant. The gun tunnel in the belly and the brown wall seen through it
  stay exactly as they are. The brightness is the viewer's, not the paint's. Dials black on aged white
  (`PAPER`/`INK`, cockpit.py), kept so at Jay's word on 25 Dec. German names: Umdr., Höhe km, km/h, Kompass, and by
  DIALS in cockpit.py Öl L/R, Wasser L/R, Benzin, Druck, Luft °C, each dial on its own material (the five new ones
  are listed as internal faces in model.cfg). Engine colours from the
  photographs: black cylinders, camshaft housing and pipes, browned steel rocker gear, cast aluminium crankcase.
  `aircraft.json` and `model.cfg` untouched by me.
- **Outside the repository:** `~/Coding/aces-sources/gotha-g5/dl/x/Gotha-G-V/Models` (surfaces recipe's
  SOURCE) and `$ACES_SOURCES` = `~/Coding/aces-sources` (repaint.py, jobs.py);
  `~/Coding/quetoo/src/tools/.venv/bin/python3`.
  The font is in the repository (`target/aces/ui/fonts/LibreFranklin-SemiBold.ttf`). Photographs, looked at only:
  `~/Coding/aces-sources/photos/gotha-g5/` with `sources.md`. Pictures: `pictures/gotha-g5-8b822404/` (before the last pass), `gotha-g5-d868bb77/`,
  `gotha-g5-16c47680/` (after).

# Handover: gotha

- **29 December: thinned.** `tools/aircraftfu/convert/acthin.py gotha-g5`, as rebuild.sh ends now: 115,445 triangles to 104,738 in all its
  parts, in 213 seconds. Triangles are only taken out, those that each part hides itself; no corner is moved. The wings,
  with the two Mercedes on them, had 77,509 and have 67,879. Looked at in 1,095 pictures before and after: 54 pixels of
  757 million differ, 12 in patches, no sky through the skin; from 58 places of the seat and the bomb sight, no sky in
  5,508 pictures. Not seen in the game.
- **30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4
  m off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close
  by. It gives back 2,388 triangles: 115,445 to 107,126, where the thinning before left 104,738. Thinned from the OBJs
  of db49091c. Looked at old against new from 3,411 places round all that went, 0.5 to 4 m off: 31 pixels of 3,115
  million differ in all the 4,506 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels
  of sky in 5,508 pictures. The figures above are the thinning before this one. Not seen in the game.
- **1 January 2027: the skin as a built thing.** `relief.py` is new and runs last in `rebuild.sh`: it draws
  `texture_norm.jpg` and `texture_spec.png` from where each texel lies on the model, in three bands of rows, and
  shades `texture.jpg` once (`relief.json` says that it is done).
  - Ribs stay 0.35 m apart on the wings and 0.25 m on the tail, one comb above and below, now as sagging cloth with a
    tape over each, at 1.4 times the fighters' sag and tape (0.0195 of a bay): at the fighters' measure they read
    softer from above, over the lozenge, than the ridges before. The model's trailing
    edge has no scallops: its steps are the sheet's texels, 8 mm each, along a swept edge.
  - The four ailerons' and the elevator's hinges are open grooves. The rudder and the fin stay plain.
  - The fuselage is painted plywood all over, as the G.IV's and G.V's were, with a joint across every 0.7 m, the
    same stations on the sides, the belly and the deck; none lies within 0.25 m of either end of the gun tunnel
    (x -3.118 to 0.983), which is as it was. The fin is taut cloth. The pitch is a guess: no Gotha survives. No
    tacks: a texel is 8 mm.
  - The nacelles' shells are smooth paint, the airscrews varnish and the wheels dull, all three flat: the airscrews
    lose the grain that their old normal map had.
  - `texture.mat`: roughness 3 to 1, as the maps are made for; specularity 3.25 kept.
  - `engine` is mixed, and left as it was (roughness 3, no flag): black enamel 53% of its faces and of its area,
    browned steel 46% of faces and 16% of area, and the bare cast crankcase 1% of faces and 31% of area (10.3 m2 on
    both engines). Its map reflects 0.046 on the crankcase, as paint does; bare cast aluminium would be about 0.2.
    `guns` is bare steel and flagged; the struts, tank, radiators and fittings wear the shared materials.
  - Checked: a second run changes no file; 4.0 GB at the peak, 21 s; the normals lean away from every rib (wrong on
    0 to 0.8% of texels, clear of the rims); hue moves 0.35 degrees in the mean, over 6 degrees on 0.6% of texels,
    in patches of 92 at the most; the painted weave is left in the lozenge. Seen in `viewModel` in 22 pictures,
    beside the Albatros D.Va. Not run: the whole of `rebuild.sh`. Not seen in the game.

- **1 January 2027: the crankcases have a material of their own** (`metal.py`, last in rebuild.sh). `engine-metal`
  takes the faces in the crankcase's pieces of engine-layout.json: 440 of both engines' 47,438 faces (0.9 %), 3.67 of
  10.32 m2 (35.6 %; the 31 % above was from before the model was thinned). Only the `usemtl` above a face changes.
  `engine-metal.mat` is engine.mat's lines and `surface "metal"`, with the same pictures; in the crankcase's pieces
  the specularmap holds cast aluminium (150 of 255, gloss 160) where the casting is clean and oil (56, gloss 175)
  where the picture is darker. The `-lod` models keep `engine`.
  **It shows nowhere:** the crankcase sits inside the nacelle's shell. Given a wholly different picture, it changed
  no pixel but the crew's in three views from near (35 45 0.25, 20 5 0.18, 60 -15 0.2). The split costs a draw
  for each wing and is kept only so that the sheet is sorted as the Caproni's is; dropping it loses nothing seen.
  engine.py fails on the thinned models as they are committed ("an engine face off its layout"), with or without
  this: acthin.py took the faces whose coordinates it wrote. engine.py now counts `engine-metal` as the engine's.
