# albatros-d1: where its polishing stands, 25 December 2026
**State:** last handed over and merged is `ee1ea58b` on `polish-albatros-d1` (aces-data main `e3fb40e9`); worktree
`~/Coding/polish-albatros-d1`, clean. Seven rounds. It looks like a varnished plywood Albatros in even paint with
gentle ribs; the engine and exhaust are still crude blocks. Pictures: `~/Coding/aces-sources/pictures/albatros-d1-ee1ea58b/`.
**Rebuild:** from the worktree, one command, about 6 minutes, takes its own turn at `heavy.sh`:
`ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-d1/rebuild.sh`
It runs, in this order: `plywood.py`, `cloth.py`, `finishes.py`, `edges.py`, `shells.py`, `acsurfaces.py build`,
`acdetail.py classes`, `acdetail.py build`, `acsurfaces.py mats`, `varnish.py`, `acocclusion.py albatros-d1`.
`acocclusion.py` MUST be last (it bakes one grey a vertex into the OBJs' `v` lines; `shells.py` before it, or the
cockpit's inside darkens the deck outside). `shells.py` is idempotent. `aircraft.json` is not rebuilt and was never
touched. Not proved: that a second rebuild leaves every file byte-identical. Never run: acaudit, check_aces.
**Left to do** (the Orchestrator's order for the next round, worst first):
1. Engine and exhaust: crude blocks on shared `materials/enamel` (596 faces) and `materials/casting` (24). The
   engine's UVs are scrambled (u up to 14), so no sheet can be drawn: it needs a new UV layout, then a sheet, and
   a scorched iron exhaust with it (`finishes.py` `scorch()` has the colour already).
2. White marbled swirls on the grey-green deck under the cylinders (view 07). Not investigated; look at the detail
   overlay there first (wear or scratches on `greygreen`), then the sheet.
3. Wing tops soft up close: draw the wing sheets afresh in flat fields, as the Halberstadt D.III's were.
4. Undersides cloudy grey-green, with a black speckled stain at the elevator's rear centre (04): it is in the
   authors' sheet; `cloth.py` `fields()` evens it only at `COAT = 0.85`.
5. Small: tailplane's rear rim orange-tan one side, olive the other (06); a hairline across the tail cross's white;
   thin orange line at the rudder's hinge (10); dark gap at the propeller's root; cockpit view has a dark bar across
   the breeches, a grey hexagonal object at right and a black trapezoid in the upper wing's centre; plywood more
   orange than the replica's birch (`VARNISH` in `plywood.py`); wheel covers cream beside the cowl.
**Tried, and no good:** the dark rectangle behind the cockpit (08) is the pilot's cast shadow (normals, shared
vertices, patches, diffuse, normal map, gloss all ruled out): leave it. The spine's "stripe" (06) is the fin seen
edge-on, the belly's white slivers are the side crosses at a grazing angle. GRIME does not move the brown blots ahead
of the louvre: they are engine weep (`engine['weep'] = 0.2`). Whitening the crosses before the mean-shift repaint
leaves grey blobs: do it after. Matching shell faces by identical vertex triples misses pairs: match by shared edge.
**Decisions that must survive:** the wings' scalloped trailing edges stay (the wire edge). The authors' liveries
(jasta4/7/10/16: `460`, `1782`, `1773`, `910`) stay as drawn, whole. A glossy sheet carries no relief. `RIB_LIMIT = 16`.
`.mat`: `albd2_f` roughness 0, hardness 3.0; glass roughness 0, hardness 3. `VARNISH = (143, 96, 40)`, `SEAM = 0.15`,
underside `BLUE = (166, 190, 200)`, struts `greygreen (84, 92, 76)`, exhaust `RUST = (44, 42, 42)`. Detail:
`WEAR 0.3`, `SCRATCHES 0.4`, `GRIME 0.2`, `patches=0` on `albd2_f`. Nothing copied from the N.28 or the SPAD XIII.
**Outside the repository** (`ACES_SOURCES`, default `~/Coding/aces-sources`): `~/Coding/aces-sources/albatros-d1/dl/Models/`
(FlightGear's originals); `~/Coding/aces-sources/albatros-d1/up/` (the upscaled originals `albd2_F/W.png`,
`albintwalls.png`, `spandau.png`, `wood2.png`, `460/1782/1773/910-16F/W.png`, which cannot be remade the same, and the
derived `*_varnished.png`, `*_clean.png`, `albd2_F_bare*.png` the scripts write beside them);
`~/Coding/aces-sources/tools/pictures/heavy.sh`. Photographs: `~/Coding/aces-sources/photos/albatros-d1/`.
