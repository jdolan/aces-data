# zeppelin-l30: where its polishing stands, 25 December 2026

**State:** see `git log` for the last commit on `polish-zeppelin-l30` (worktree `~/Coding/polish-zeppelin-l30`), merged into aces-data main. A plain
cotton hull with a grid of longitudinals and frames, slab-sided blue-grey cars with open windows, a walk-in control cabin
about the eye, broad dark propellers; right at a fighter's distance and by night in a searchlight, rough close up.

**Rebuild:** the ship is wholly procedural; nothing is hand-made and nothing must be kept from a rebuild.
`scripts/aces/aircraft/zeppelin-l30/rebuild.sh`, which runs, in this order: `convert.py` (4 s; OBJs, textures, `.mat`,
`black.skin`, `model.cfg`), then `scripts/aces/acmaps.py`, then `tools/aircraftfu/convert/acocclusion.py zeppelin-l30` (1 min, always
last). A second run changes nothing. `aircraft.json` was never touched. No `acsurfaces`/`acdetail` recipe: don't add one.

**Left to do:** nothing open before the blind look. What became of the list of 1c09a13f:
- Cabin from the eye: **fixed** (cockpit picture). Its inside is a material of its own, `cabin` (ply lining in duralumin
  frames, boards, the roof's cloth on arches); a floor from wall to wall; a bulkhead behind the eye; wheels in the ship's
  walnut and brass; compass, two telegraphs, a board of dials, a chart table. The "spikes" were the painted window frames
  of the outside sheet seen from within: that paint is gone, the bays have aluminium posts and rails.
- Cars' tails: **fixed**: `taper()` draws the stern in evenly to the plate, no neck. Exhausts: **fixed**: a fat open
  sleeve slung low on straps, as at Brussels. The wing car's small window: **dropped**, the photograph shows one small one.
- Wing cars and outriggers hung 6 m off the hull: **fixed**, they hang 2 m off, as in L 30's picture; `aircraft.json`'s
  four propeller hubs and four engine boxes moved with them, nothing else in it.
- Struts' two tones: **dropped**: it is the hull's shadow falling on them, not a baked fault. They are thinner now.
- Pale rectangles: **fixed** (patches at 0.03, soft-edged). The hard light edge along a longitudinal: **dropped**, it is
  one flat facet lit and the next not, as L 49's photograph shows; the specks at the frames are the lacing's relief
  catching light at that edge, a few pixels at 20 m. Crosses kinking over facets: **dropped**, paint on a faceted hull does.
- Bow platform: **fixed**: a boarded deck along the hull's back, a light two-bar rail. Its gun is drawn by the game, not
  the viewer. Fins thin: **dropped**, the R class's were thin braced planes; the hinge line is painted. The ball at the
  stern's tip: **dropped**, it is the stern gunner's cockpit.
- 91 texels/m on the hull: **dropped**, a 200 m ship; the atlas of panels is the cure.
- The four failures of `check_g_aces` are main's own (the same four with main's data).

After the blind look on adaaa666 and the Orchestrator's list, all **fixed** and seen: the wing cars are slab-sided with a
flat front; the cabin's sheet repeats every metre, its frames are lattice girders with an edge, the two tall bow bays that
read as gaps in the roof are closed, the telegraphs are plain cast drums; the platform's deck wears the cabin's boards; the
cloth's streaks are down to 0.035 (they read as scratches under the hull, and as plywood); struts are one length again (two
lengths kinked); the outriggers stand on four heavy faired tubes, as L 33's; the tail's wires are 2 cm; blades broader;
radiators smaller. **Dropped** from that look: cars of two tones (sun and the hull's shade), the hull's steps of brightness
(flat facets), the default's khaki (Jay's and the Orchestrator's tone), no gun on the platform (the game draws it).
`check_g_aces` is to be run without `CK_FORK=no`.

**Tried, and no good:**
- `box(mesh, 'metal', ...)`: only `cylinder()` maps 'metal'; a box gets a material that doesn't exist and draws near white.
- A `.mat` alone for a material that shares a picture (`hull_lower`): acmaps writes flat maps; copy `_norm`/`_spec` too.
- Black paint over the cloth's own shine reads brown: cut the shine under the paint mask.
- Strut feet inside a one-sided car: the eye sees stubs in open air. The cars with windows are two-sided now.
- A keel pipe under the hull: the R class's keel is inside; it drew a black line on cotton.
- Cars' shine 30: brighter than the hull in a searchlight. a reflectance of 12 is right (9.7 carried into the specularmap).
- The horizontal fins' "zigzag" crosses are foreshortening from the stern quarter; from above they are whole. Leave them.

**Decisions that must survive:**
- Jay: plain cotton is the default; the black underside (1917, as L 48/L 49) is the livery `black` (`black.skin`).
- Orchestrator, by night: `COTTON = (112,106,92)`, "keep the tone exactly"; `DOPE = (33,34,36)` (dark grey, not black);
  cars `PAINT = (86,93,98)` after Brussels' car; the radiator's core stays as it is; propellers dark.
- Photographs: flat facets between longitudinals stay (L 49); "L 30" low on the bow flank; no outline to the crosses on
  cotton, a pale outline on black; `.mat` values come from `convert.py`, never from the viewer's Save.

**Outside the repository:** the rebuild reads nothing from outside it. In it, beside the script:
`src/aces/aircraft/zeppelin-l30/parabellum.obj` and `post.obj` (the gun and pillar, copied from the Rumpler's), and the
shared `aircraft/common/casting`, `aircraft/common/gunsteel`, `aircraft/common/radiator`, `aircraft/common/spruce`, `aircraft/common/pillar`.
Photographs to look at: `~/Coding/aces-sources/photos/zeppelin-l30/` with `sources.md` (13 Commons files still unfetched).
The Python is `~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B`.

**30 December: not thinned, and don't.** acthin.py looks at each part from far off, every way. The hull stands between
most of those ways and the cars, so the far wall that shows through a wing car's window from 1.6 m, and faces of the
pipes above the forward car, went as unseen, and left holes. It would have saved 2,823 of 73,808 triangles at most.
`~/Coding/aces-sources/tools/thin/check.py` skips the cars too, unless told `NEAR=cars,cabin`.
