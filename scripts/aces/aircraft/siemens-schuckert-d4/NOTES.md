# siemens-schuckert-d4: where its polishing stands, 25 December 2026

**State:** branch `polish-siemens-schuckert-d4`, worktree `~/Coding/polish-siemens-schuckert-d4`, last handed over at
`30166596`. Dark varnished plywood hull, gloss-black cowl, five-colour lozenge above and (paler) below with pale blue
rib tapes, white rudder, laminated propeller, cockpit in birch and brown. Pictures:
`~/Coding/aces-sources/pictures/siemens-schuckert-d4-30166596/`; the source as found: `...-08c40344/`.

**Rebuild:** one script makes everything, about 25 s, and a second run changes nothing:
    cd target/aces/models/aircraft/siemens-schuckert-d4
    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B ../../../../../scripts/aces/aircraft/siemens-schuckert-d4/finishes.py
It prints "the parts have their materials" when no face moves. Do NOT run `scripts/aces/surfaces/siemens-schuckert-d4.py`
or `detail/siemens-schuckert-d4.py` (acsurfaces/acdetail build): they are the old recipes, stale, and would lay the
old skins back over this. The script reads the .obj files as they are, not the source's: it lays out only what still
wears an old material, so from the source's files it does more than from main's, to the same end. `fuselage.png` (the
old palette sheet) must stay: `paint_interior` reads it.

**The last pass (25 Dec):** the cockpit's front wall (36 faces at x 1.10) is the instrument board, on a picture
of its own (`board`, `paint_board`, `DIALS`): tachometer between the guns, two small gauges below, altimeter and fuel
pressure outboard behind the breeches. The eye was at x 0.40, 0.41 m behind the seat, as if on the headrest; it is
now at 0.74, 0.12 m behind it as on the D.VII and N.28 (`model.cfg`), and the seat 5 cm forward (0.8604 in
`aircraft.json`), which clears the head from the headrest. The headrest's cap left the palette sheet for the hull's
plywood (`cap`). The spinner and cowl are smooth (`smooth`, a 53 degree crease). The eye and seat are hand edits,
not the script's.

**The slit down the upper wing** (25 Dec) was 3 mm between the halves: `close` in finishes.py puts their inner edges'
points on the centre line, with their occlusion.

**Left to do, worst first:**
1. The guns fill the pilot's view, 13 cm from the eye; the board shows at the foot of the view, its middle alone
   between the guns. Looking down shows it; a lower or further-aft eye would put the head back in the headrest.
2. The board's plywood is a mottle rather than a figure; its small gauges' names are small.
3. Engine and guns' surround still on the source's `engine.png` (max slope 53 degrees in `engine_norm`).
4. Hairlines at the rudder's panel joins: real gaps between panels, seen through from abeam.
5. A ledge at the elevator hinge beside the fuselage: a step between two bays in the geometry.
6. Slight kink in the hull cross's border at the hull station x=-0.471; saw-toothed lozenge fringe at trailing
   edges and tips from below; 6 small wing parts read white (1.35 m2), not traced; 23 rods without wood grain.
7. `check_aces` last run at `18bb84bd` (228 passed); `check_g_aces` 162 passed after the seat moved.

**Tried, and no good:**
- Dropping the rudder's thin strips as "proud strips": they cover real slots. Shade them instead (`one_sheet`).
- Telling a wing's underside by winding or by a plane fitted to each piece: every face has a twin of the other
  winding, and the under-panels are thin and cambered. Use the wing's thickness nearby (`wing_faces`).
- Counting sloping faces as underside: brings saw-teeth back along the leading edge.
- Propeller plies from rasterised depth: the blades share texels; they came out blotched. Plies run along the chord.
- A softer-than-a-texel edge on the hull cross: its border came out toothed. `soft=2.2 / HSCALE`.

**Decisions that must survive:**
- Jay, 24 Dec: the undersides wear lozenge (paler set of the same five colours, `LOZ_UNDER`), not off-white.
- Orchestrator, on omaka-01.jpg: keep the pale blue rib tapes; rudder white with a plain black cross; cowl gloss black.
- Plywood `PLY = (54, 32, 23)`: lightened for the game's light, don't darken it again. The `.mat` values come from the script, but for
  cowl, engine, hull and wings, as Jay saved them: finishes.py puts those back at its end (acsaved.py).
- No liveries: no named pilot or photograph supported one. The source's blue and white scheme was let go.

**Outside the repository:** the rebuild reads nothing outside the worktree (it imports
`scripts/aces/aircraft/handley-page-o400/finishes.py` and `wartime.py`, `scripts/aces/acmaps.py`, `acjson.py`).
Photographs to look at only: `~/Coding/aces-sources/photos/siemens-schuckert-d4/` (omaka-01.jpg settles the finish);
its `sources.md` was never written by the subagent that fetched them.

**Relief (Jay, 25 December: the normal maps had next to none):** finishes.py paints the hull's joints and pins, the
cowl's seams and rivets, and a grain on the paint, iron and cockpit, with `../../acrelief.py`. The plain tiles had none.

**28 December: thinned whole, its slits closed, and each upper aileron drawn once.** `rebuild.sh` runs the two steps.
- It had 284,297 triangles all-in. `aileron-left-wing2-2.obj` and `aileron-right-wing2-2.obj` were the upper ailerons
  over again, corner for corner, on the same hinge: the converter took two of the X-Plane model's objects for two
  pieces of one aileron. They are dropped, from `aircraft.json` and from the folder (Jay, 28 December: "We should
  definitely drop duplicate parts"): 279,997.
- `tools/aircraftfu/convert/acthin.py siemens-schuckert-d4` takes out what nobody can see and the corners that a flat area does not
  need, of every part: 187,549. The airframe 115,547 of 165,109, the wings 19,235 and 19,037 of 37,514 and 37,454,
  the tail 5,048 of 6,082. No lip is laid at a hinge.
- Its fabric, `wings`, is named in acthin's `SKIN`. It is bays, rib to rib, whose edges lie a tenth of a millimetre
  apart and share no corner, and every sheet has an inner face upon it: 58% of the material. The inner faces hid the
  hairlines. Without the skin named they went and the sky showed along every rib; with it the bays are joined once
  the inner faces are gone. Its `hull` and `cowl` are not skin: they are closed bodies 1 to 2.5 mm apart, which
  nothing joins, and what shows between them stays.
- `slits.py` closes the two slits in the horizontal tail. The X-Plane model cuts the tailplane and the elevator in
  three across the span, and the pieces stood 3.0 mm apart at 0.44 m to each side: a line of sky clean through,
  before any thinning. 56 corners of `tail.obj` and 36 of `elevator.obj` are brought to the middle of each pair.
- Checked by `aces-sources/tools/thin/check.py` against the models before: of 450 million pixels in 651 pictures (the
  whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
  164,366 differ, most of them edges that the joining moved by up to 2 mm, 44,213 in patches, nearly all where the
  tail's slits closed; 2,056 show sky where none was, 40 of them through the skin. The survey of cracks
  (`aces-sources/tools/seams`): 27.2 m to 18.0 m, and sky shows through 2.4 m of it before and 2.2 m after, nearly all
  at the nose, between the cowl and the hull. Each of the 17 places where it finds sky after was drawn with this model
  and with the first thinning's (`cracklook.py`): the same picture on both, but for the rudder's, which is shorter now.
  `check_aces` passes. Not in the game.
- **Thinned twice, the second time (29 December) for the seat.** The first thinning (182,780 triangles) shut hairlines
  in the pictures from the pilot's eye, as it does in those from outside, and took faces that a head which leans in the
  cockpit sees: 3,113 pixels of sky from the seat, the most at the upper ailerons' outer ends at full travel, about
  (1.29, 1.09, +-4.20), on the rudder and in the airframe. `acthin.py` shuts no hairline from an eye now, and looks from
  where the eye rests and from some 900 places in open air within 20 cm of it (21 of the 26 corners of that box are in
  open air here). Every part is thinned again from the models of 2f4b68f2, after `slits.py`. The airframe keeps 2,206
  triangles more and the other parts some hundreds between them, as `acthin.py` has changed since the first thinning:
  each part is looked at from the seat behind its company, and a corner that meets another part stays where it is.
- Checked from the seat by `aces-sources/tools/thin/seat.py` against the models before: from where the eye rests and
  from 48 places in open air about it, 4,050 pictures of 16 million pixels at the scale of the zoom. 20 pixels show sky
  where none was near, none of them in a patch and none from where the eye rests; the most in one picture is 3, at the
  rudder's hinge at full travel, 3.3 m off. 14,021 pixels of sky that the models before show are gone by the same count.
  The first thinning showed 3,113, 8 of them from where the eye rests.
- To change anything earlier, bring back the OBJs from 2f4b68f2, the commit before the first thinning.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 2,871 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 187,549 to 190,420. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 115 pixels of new sky through the skin in 6,377 pictures; from
  the seat, 20 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

## Relief and shine, 1 January 2027 (relief.py)

`relief.py` runs after finishes.py, last in rebuild.sh, and replaces its normal and specular maps for `wings` and
`hull`, on acskinbake.py with the Albatros's tools (`../albatros.py`). finishes.py still paints both skins; when it
paints one again, relief.py shades it again (`relief.json` says which are shaded). A second run changes nothing.

- **Wings and tail:** linen sagging between the ribs, 0.16 m apart on the wings and 0.22 m on the tailplane and
  elevators, which are the model's bays and the paint's tapes; a tape with its stitches over each; the hinges open;
  the spars underneath. The sag is 1.3 mm drawn five times over (`depth`), which gives the slope of the Albatros
  D.Va's ribs on bays half as wide: at 4.0 and at 2.6 mm every bay was a bright half and a dark half from above and
  the wing read as corrugated iron. The rudder is one smooth sheet in a hem, as the photographs have it.
- **The model draws each cloth surface from both sides on the same texels** (the faces that the thinning left). Which
  side a texel is seen from is told by the wing's thickness (`albatros.faced`), not by the OBJ's normals.
- **Hull:** the joints are rings alone, at finishes.py's stations, each right round the hull. The two seams along
  each side and their rows of pins are gone from the relief, and the seams from the colour: no photograph shows a
  seam or a pin on the shell (omaka-01.jpg, d4-8922254438.jpg, period-nara-side.jpg). `relief.py --check` lists the
  joints' ends: 16, all at the shell's edge, none loose. Between two rings a sheet is flat and has one gloss.
- **Materials:** `hull.mat` and `wings.mat` are the script's now (roughness 1; specularity 3 and 2.75), and no
  longer in acsaved.py: Jay's saved 1.7 and 1.71, and 4 and 1.25, were for the old maps. `cowl` and `engine` stay
  as he saved them. `cowl` is black enamel and has no metal flag; `engine` (the Siemens-Halske's steel: 90% dark,
  10% bright by faces) and `iron` keep theirs.
- `acskinbake.bake` takes a sheet that is not square, (width, height), for these two; a square one bakes as before.
