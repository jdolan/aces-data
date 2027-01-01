# albatros-c3: where its polishing stands, 25 December 2026

- **State:** `bce60832` on `polish-albatros-c3`, already in main (earlier rounds: c6306131, d5947f43, f1356583). Cream
  linen with faint rib tapes and sharp redrawn wing/tail crosses, amber plywood with grain, plain painted nose metal;
  better than before, not yet the N.28's standard. Audit and check_aces were last run on the first version only (16 of
  64 surfaces; 2 of 91 rods; 168 texels/m; 0 maps missing; may glare: radiator_case; 228 checks, 0 failures).
- **Rebuild:** from the checkout's root: `git merge main` first, then
  `ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-c3/rebuild.sh`
  (10-15 min; it queues itself through heavy.sh). It runs finishes, engine, nose, clean, acsurfaces build, acdetail
  classes + build, acsurfaces mats, finishes, radiator, varnish. NOT rebuilt: `parabellum*` and `spandau*` (the script
  saves and restores them: acdetail would regrime them differently). Don't run `convert.sh`, `upscale.sh`, `stock.py`,
  `paint_out.py`, `slot_uvs.py`, `tail_uvs.py`, `hub.sh` again: they made the OBJs and the upscaled sheets once.
  `finishes.py` has its own `propeller()` and reproduces the shipped `propeller.jpg` bit for bit; it still borrows the
  colour-free helpers of `acpainters.py` (`faces_of`, `raster`, `bump`, `pieces`, `lay_tile`): if those change, the
  airscrew changes. Picture BOTH the default and `/c1359` after every rebuild.
- **Left to do**, worst first:
  1. (Last pass: fuselage grime 0.4 -> 0.12 and cross ink (14,14,13); the nose looks smoother, crosses blacker. Not
     re-judged close up: the nose's relief/normals may still show facets.)
  2. The "15" of the serial "/15" on the tail is still faint (`clean.py`, the two letter passes on rows > TAIL).
  3. Pale fuzzy patch at the pilot's rim: it is the `padding` part, classed interior, not the fuselage sheet. Give it
     a leather/grey-green picture of its own.
  4. c1359's underwing white fields have ragged edges: `clean.py` redraws fields only on the fuselage sheet.
  5. Wings at 4096 with sharp crosses (the Orchestrator asked; never started). Crosses are already symmetrised by
     `clean.py`, so upscale the `-clean` sheets.
  6. Plywood has little sheen; struts dark green in shade; skid orange where photographs show pale varnished wood;
     observer's ring padding colour unchecked; gunner's Parabellum speckled orange/grey; no instrument board seen
     from the pilot's eye; wheel covers flat discs with slivers; engine plain; issue #1337 (slanted ribs) unverified.
- **Tried, and no good:** classing the plywood `lacquer` (a white sparkling band along the fuselage: it is `wood` now,
  with a specularity of at least 1.1 for the sheen). One tone threshold to find the crosses (took stains for crosses, lost washed
  ones: `clean.py` tries four tone/opening pairs). Closing of 10 to label the wing islands (merged them; the livery's
  upper wing went blue). `fill_holes` on letters (filled the counters). A metal mask without `(g >= b) & (r >= b)`
  (blotched c1359's blue underside; that was merged once, at d5947f43, because no livery picture was taken).
- **Decisions that must survive:** no colour photograph of a C.III exists; the Krakow C.I and the B.II/D.Va folders
  stand in: honey/amber varnished ply (`AMBER = (178,134,80)`, a step less orange, as the B.II), cream linen with ribs
  as faint lines, pale grey-green metal nose. One livery, `c1359`, kept whole, blue undersides its own. Airscrew:
  walnut (27,17,11) and ash (36,24,14), then varnish x(2.1,2.0,1.8). `.mat`: only the two fuselage materials' specularity
  is guarded (by `varnish.py`); all else as Jay saved it. `aircraft.json` untouched.
- **Outside the repository:** `~/Coding/aces-sources/albatros-c3/up/` (upscaled sheets `albatros_ciii_F.png`,
  `albatros_ciii_w.png`, `ciii1359-16F.png`, `ciii1359-16W.png`; derived there by nose.py `*-nose.png` and by clean.py
  `*-clean.png`, which the surfaces and liveries recipes read);
  photographs and `sources.md` in `~/Coding/aces-sources/photos/albatros-c3/` (to look at only); pictures of
  each round in `~/Coding/aces-sources/pictures/albatros-c3-round2/`, `-round3/`.
- **Borrowed:** `finishes.py` still takes `faces_of`, `raster`, `bump`, `pieces` and `lay_tile` from `acpainters.py`: a change
  to how those lay or rasterize alters this aircraft's rebuild.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py albatros-c3`, as rebuild.sh ends now: 17,274 triangles to 13,518 in all its
parts, the airframe's 9,082 to 7,296. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 591 pictures before and after: 28 pixels of 408 million differ, none in patches and none of sky
through the skin; from 49 places of the seat and the sights, 7 pixels of sky in 4050 pictures. A thinned OBJ is
marked, and is neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not
seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 1,410 triangles: 17,274 to 14,928, where the thinning before left 13,518. Thinned from the OBJs of
462087e0. Looked at old against new from 2,261 places round all that went, 0.5 to 4 m off: 30 pixels of 1,971 million
differ in all the 2,852 pictures, none in patches, no pixels of sky through the skin; from the seat, 4 pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.
