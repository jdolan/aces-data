# albatros-d1: where its polishing stands, 25 December 2026
**Relief (25 Dec):** `varnish.py` now flattens the speckle in the fuselage's map, keeps its long lines, lays the
plywood's joints and pins at the painted joints (`acrelief.py`), and gives the varnished skins roughness 0.8, not 0.
**State:** worktree `~/Coding/polish-albatros-d1`, branch `polish-albatros-d1`. Since the seven rounds: the engine
and exhaust built afresh (`engine.py`), the engine bay painted as an opening, the undersides evened.
Pictures: `~/Coding/aces-sources/pictures/albatros-d1-092cb06f/`.
**Rebuild:** from the worktree, one command, about 7 minutes, takes its own turn at `heavy.sh`:
`ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-d1/rebuild.sh`
It runs, in this order: `plywood.py`, `cloth.py`, `finishes.py`, `engine.py`, `edges.py`, `shells.py`,
`acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`, `acsurfaces.py mats`, `varnish.py`,
`acocclusion.py albatros-d1`. `acocclusion.py` MUST be last (it bakes one grey a vertex into the OBJs' `v` lines).
`engine.py` takes out every face on `cylinder`, `crankcase`, `exhaust`, `materials/casting`, `enamel`, `brass` and
`steel` in albatros-d1.obj and lays its own in: nothing else in that file may wear those. It imports the AEG G.IV's
`metals.py` by path for the cylinder's and crankcase's pictures. `aircraft.json` was never touched.
Not proved: that a second rebuild leaves every file byte-identical. Never run: acaudit, check_aces.
**Done since the note of 25 Dec:** 1 the engine and exhaust: fixed (round cylinders on a sheet, cam housing, rockers,
inlets, water pipe, a round manifold in scorched iron; seen in 05 and 07). 2 the marbled deck: fixed; it was the
source's drawing of a black pit with white rings on the nose's closed top (`bay()` in `plywood.py`). 4 the stain
under the elevator: fixed (`STAIN` in `cloth.py`).
**Left to do**, worst first:
1. Undersides still faintly clouded grey-green in 04 (less than before): the wings' wear is at 0.25 of the recipe's;
   what is left is acdetail's grime and the viewer's light from below. Try `grime=0` in the `albd2_w` spec.
2. Wing tops soft up close: draw the wing sheets afresh in flat fields, as the Halberstadt D.III's were.
3. The water pipe stands over the cylinders on six legs and reads a little like a rail from the side (01, 02).
4. Small: tailplane's rear rim orange-tan one side, olive the other (06); a hairline across the tail cross's white;
   thin orange line at the rudder's hinge (10); cockpit view has a dark bar across the breeches, a grey hexagonal
   object at right and a black trapezoid in the upper wing's centre; plywood more orange than the replica's birch
   (`VARNISH` in `plywood.py`); wheel covers cream beside the cowl; white slivers of wood at the belly's tail (04).
**Tried, and no good:** the dark rectangle behind the cockpit (08) is the pilot's cast shadow (normals, shared
vertices, patches, diffuse, normal map, gloss all ruled out): leave it. The spine's "stripe" (06) is the fin seen
edge-on, the belly's white slivers are the side crosses at a grazing angle. GRIME does not move the brown blots ahead
of the louvre: they are engine weep (`engine['weep'] = 0.2`). Whitening the crosses before the mean-shift repaint
leaves grey blobs: do it after. The shared `steel` on valve springs reads white, the shared `casting` on the
cam housing reads as wood: both are on `enamel`. An exhaust of (46, 40, 38) with a bold scale reads as cork bark. Matching shell faces by identical vertex triples misses pairs: match by shared edge.
**Decisions that must survive:** the wings' scalloped trailing edges stay (the wire edge). The authors' liveries
(jasta4/7/10/16: `460`, `1782`, `1773`, `910`) stay as drawn, whole. A glossy sheet carries no relief. `RIB_LIMIT = 16`.
`.mat`: `albd2_f` roughness 0, hardness 3.0; glass roughness 0, hardness 3. `VARNISH = (143, 96, 40)`, `SEAM = 0.15`,
underside `BLUE = (166, 190, 200)`, struts `greygreen (84, 92, 76)`, exhaust `RUST = (44, 42, 42)`. Detail:
`WEAR 0.3`, `SCRATCHES 0.4`, `GRIME 0.2`, `patches=0` on `albd2_f`. Nothing copied from the N.28 or the SPAD XIII.
**Outside the repository** (`ACES_SOURCES`, default `~/Coding/aces-sources`): `~/Coding/aces-sources/albatros-d1/dl/Models/`
(FlightGear's originals); `~/Coding/aces-sources/albatros-d1/up/` (the upscaled originals `albd2_F/W.png`,
`albintwalls.png`, `spandau.png`, `wood2.png`, `460/1782/1773/910-16F/W.png`, which cannot be remade the same, and the
derived `*_varnished.png`, `*_clean.png`, `albd2_F_bare*.png` the scripts write beside them);
Photographs: `~/Coding/aces-sources/photos/albatros-d1/`.
- The pilot's seat and hit box are 18 cm ahead of the conversion's (Jay, 25 Dec): his back was through the wall behind the seat.
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on the
  wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py
  albatros-d1 aileron-left aileron-right` took the walls out (18 faces each) and laid a half-round about each hinge (40
  faces each), with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges moved half
  a millimetre. The occlusion is baked again. After a conversion: then `achinge.py`, then `acocclusion.py`. Checked in
  renders with the ailerons held over each way, from above and below, and by `check_aces`; not in the game. The hit
  boxes are as they were.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py albatros-d1`, as rebuild.sh ends now: 20,392 triangles to 16,720 in all its
parts, the airframe's 11,846 to 9,788. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 534 pictures before and after: 17 pixels of 369 million differ, none in patches and none of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 431 triangles: 20,392 to 17,151, where the thinning before left 16,720. Thinned from the OBJs of 462087e0.
Looked at old against new from 1,249 places round all that went, 0.5 to 4 m off: 24 pixels of 1,232 million differ in
all the 1,783 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.
