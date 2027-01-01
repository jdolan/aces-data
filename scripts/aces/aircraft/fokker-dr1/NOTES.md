# fokker-dr1: where its polishing stands, 25 December 2026

**State:** branch `polish-fokker-dr1`; b2eae732 was handed over and merged; the last commit, 48af9bc8, adds only
`aircraft/fokker-dr1/preview.py`. The default is a factory machine: fine brushed olive
streaks over linen, turquoise below, crosses on white panels and a white band, white rudder; six liveries whole.

**Rebuild** (from the aces-data checkout, through heavy.sh; no fresh conversion needed):
`scripts/aces/tools/heavy.sh scripts/aces/aircraft/fokker-dr1/rebuild.sh`
which runs, in order: `finishes.py` (materials, wing skids, propeller on its axis, under-wing cross UVs, tail
undersides), `board.py` (ammunition box), `crosses.py` (dr1trans.png), `acleather.py surfaces/fokker-dr1.py`,
`acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`. One skin alone: `acdetail.py build
scripts/aces/detail/fokker-dr1.py dr1` (two minutes). Preview a livery in seconds: `aircraft/fokker-dr1/preview.py`.
- Do NOT run `convert.sh` unless you must: it brings back the box in `dirtmap_808080`, the magenta wing skids and
  the old UVs (the scripts above then redo them), and `pad_islands.py` must not run twice on the upscale.
- Do NOT run `acsurfaces.py mats` alone: it writes the recipe's values over the detail pass's `.mat` values.
- Do NOT put `dirtmap` back into the detail recipe's SKINS: no face wears it, and acdetail dies (KeyError).
- The whole rebuild was not run twice since round 2 (only the `dr1` skin was rebuilt for the last three commits):
  run it once and check `git status` is clean before trusting it.

**31 December 2026: relief.py.** The skin's normal and specular maps, and the wing crosses' (`dr1trans`), are drawn by
`aircraft/fokker-dr1/relief.py` from where each texel lies on the model (`acskinbake.py`; tools from
`aircraft/raf-se5a/relief.py`): a plywood leading edge with a toothed rear edge, linen sagging between ribs to the wire
trailing edge, tapes, open aileron and elevator hinges, the fuselage's cloth over its tubes with the belly's lacing,
aluminium panels and cowling with seams and fasteners. Cloth relief is five times true depth (`CLOTH`), or it reads flat.
- The plywood leading edge is dished between its nose ribs at two thirds of the linen's sag: more than the real one,
  so that the ribs read over the whole chord from above, as the old map's did. The crosses' quads take the wing's relief.
- Rib stations are the cusps of the model's scalloped trailing edges (0.28 to 0.31 m). By eye: the upper wing's ribs
  inboard of the ailerons, the plywood's reach (0.27 chord), the fuselage's frames, the tail's tubes, fasteners' pitches.
- `dr1.mat`, the liveries' and `dr1trans.mat` are relief.py's: roughness 1, specularity 2.75 (they were 1.5 / 3.25, and
  the crosses 0 / 1). The gloss is in the specular maps' alpha. The surfaces recipe's MATERIALS agree.
- It runs last among the painters, after the liveries are painted (aclivery.py, which rebuild.sh does not run): it takes
  the weave out of the seven diffuse maps, shades them lightly (tapes, hollows, gaps, seams), and stamps each one's sha1
  in `relief.json`, so that a second run leaves them alone. A livery painted again has a new sha1 and is shaded again.
  To redo the shading of the same paint, bring the diffuse maps back from before it and delete `relief.json`.
- `acskinbake.bake` now wraps texture coordinates: this model's lie a whole picture to the left (u from -1 to 0).
- The liveries that keep the model's own paint (richthofen, jasta18, jasta26, jacobs) also keep its painted bands and
  zig-zag, which lie at no rib: they were there before, under ridges that did not match them either.
- Not tried: the whole rebuild.sh with relief.py in it. relief.py alone was run twice, to the same bytes.

**Left to do**, worst first:
1. Marking edges step close up (fuselage and rudder crosses, liveries' birds and faces): the sheet is 2048 at about
   200 texels/m. The gauges' top-left quarter of `dr1` looks unused (the OBJ has only `benzin`): confirm with the
   used mask, then lay the fuselage sides and rudder there larger, or go to 4096.
2. (Not tried in the last pass.) 16 of 40 rods wear the skin; the nose wears the wings' picture (3.2 m2): `aircraft/raf-se5a/parts.py`, rewood.
3. (Wheels on their axle and the tail skid in ash: done in finishes.py's `wheels()` and `tail_skid()`, 25 Dec.)
4. The under-wing white panels are the size of the model's cross quads, short of full chord: enlarge the quads.
5. Cowl speckled and facetted (05); a grey stub drum on the fuselage side. The cowling's texels (x 195-1178, y 1086-1830
   of 2048) lie among the hull sides' rows, so a `regions` rectangle can't isolate them: take them by part in acdetail
   (`any_parts` class) with less oil and grime, or give the cowl a skin of its own.
6. Cockpit: no board (right: the Dr.I had none), but the fuel gauge is noise in the viewer (1024 face, 29 px).
7. (Rib relief is relief.py's now; the trailing-edge saw-teeth are right (Orchestrator): leave them.)

**Tried, and no good:** streaks at 75% cover with 5 cm strokes (zebra); a `3*P.y` term (curved stripes); scipy
`mode='wrap'` (a seam; use `grid-wrap`); a field test by `|N.z|` on rim texels (zipper); `material='dirtmap_808080'`
in the detail recipe (a `.mat` naming a missing `_spec`); the box on `brushed_alloy_a3a5a0` (in model.cfg's
`internal` list: drawn for the player's own aircraft alone); new UVs for the tailplane (not needed: the
herringbone was the decking's strokes, cured in `hull_streaks`); a white-edged cross on turquoise under the wing.

**Ghosts of cross bars** on the wings' pale undersides were the grime, sampled by places that jumped between the three
wings (their undersides share texels, as do two tops). `placed=0` now lays each such texel where it is in the picture
(acdetail `make_layers`); the detail recipe's two rectangles hold the wings and the struts' shared strip.

**Richthofen's red (Jay, 31 December 2026)** is deepened by red.py from (165, 37, 36) to (120, 22, 20), toward the
surviving fabric of 425/17; RED there is the one value to change. Lothar's red parts keep the brighter red.

**Decisions that must survive:** the default is the plain factory machine, all-red is the `richthofen` livery.
By the photographs (photos/fokker-dr1/sources.md, Carlson's 403/17 first): STREAK (56,68,40), LINEN (140,128,84),
TURQUOISE (166,214,208), interplane struts turquoise, cabanes and legs olive, strokes near vertical on the fuselage
and SLANT 0.45 across the wings, cover 0.88 with a thin wash, crosses under the lower wing on white panels, the
fuselage field a band. `.mat` values are held in the surfaces recipe's MATERIALS (dr1trans
specularity 1; dirtmap tints roughness 0, specularity 2.25): `git diff -- '*.mat'` after a build.

**Outside the repository:** `~/Coding/aces-sources/up/dr1_dr1.png` (the upscaled skin acsurfaces reads),
`~/Coding/aces-sources/fg-src/dr1/Models` (convert.sh and the surfaces recipe's SOURCE),
`~/Coding/aces-sources/photos/fokker-dr1/` (15 photographs, sources.md; look only).
Pictures: `~/Coding/aces-sources/pictures/fokker-dr1-08c40344/` (before), `fokker-dr1-round2..4/` (after).

**30 December: baked afresh and thinned.** The shipped occlusion was older than the model, so `tools/aircraftfu/convert/acocclusion.py`
ran first; from a few metres it looks as it did. Then `tools/aircraftfu/convert/acthin.py fokker-dr1`, as rebuild.sh ends now: 27,576
triangles to 23,185 in all its parts, the airframe's 14,538 to 11,430. Triangles are only taken out, those that each
part hides itself; no corner is moved. Looked at in 549 pictures before and after: 8 pixels of 379 million differ,
none in patches and none of sky through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures.
A thinned OBJ is marked, and is neither baked nor thinned again: to change anything earlier, bring back the OBJs from
718e1778. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 704 triangles: 27,576 to 23,889, where the thinning before left 23,185. Thinned from the OBJs of 718e1778.
Looked at old against new from 1,426 places round all that went, 0.5 to 4 m off: 51 pixels of 1,365 million differ in
all the 1,975 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.
