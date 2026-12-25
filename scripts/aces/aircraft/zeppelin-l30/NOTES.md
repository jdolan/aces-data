# zeppelin-l30: where its polishing stands, 25 December 2026

**State:** 1c09a13f on `polish-zeppelin-l30` (worktree `~/Coding/polish-zeppelin-l30`), merged into aces-data main. A plain
cotton hull with a grid of longitudinals and frames, slab-sided blue-grey cars with open windows, a walk-in control cabin
about the eye, broad dark propellers; right at a fighter's distance and by night in a searchlight, rough close up.

**Rebuild:** the ship is wholly procedural; nothing is hand-made and nothing must be kept from a rebuild.
`scripts/aces/aircraft/zeppelin-l30/rebuild.sh`, which runs, in this order: `convert.py` (4 s; OBJs, textures, `.mat`,
`black.skin`, `model.cfg`), then `scripts/aces/acmaps.py`, then `scripts/aces/acocclusion.py zeppelin-l30` (1 min, always
last). A second run changes nothing. `aircraft.json` was never touched. No `acsurfaces`/`acdetail` recipe: don't add one.

**Left to do,** worst first (blind look on 1c09a13f; pictures in `pictures/zeppelin-l30-1c09a13f/`, `-r17` to `-r19`):
1. Cabin from the eye (`lofted()`, `chart == 'forward'`, and the cabin block in `cars()`): toothed spikes on the sill at
   each post (the posts' caps poke through: shorten the posts or drop the caps); the floor's box doesn't reach the walls
   (follow the hull's width at each station); walls wear the outside sheet, stretched (a `cabin` material of wood lining);
   wheels' rims thick and orange (shared `woods/spruce`: use the ship's own `wood`); no telegraph, no instruments.
2. Wing and after cars: a bottle neck at the propeller where Brussels has a smooth tail fairing (`fw`/`fh` floor at
   t < 0 in `lofted()`); exhaust lies along the sill, should hang low on straps; the wing car's window is 4 columns only
   (`WINDOWS`).
3. Struts turn pale to black part-way up (baked occlusion on the shared casting) and end square on the cloth: sink the
   heads into the hull and add a foot plate. The propeller shaft crosses the after car at a slant.
4. Hull: faint pale rectangles (the patches in `fabric()`: lower their strength); a hard light edge along the longitudinal
   where `hull` meets `hull_lower` with bright ticks at the frames (the two materials' normals at the seam); the crosses
   kink over the facets (their UVs are per panel; would need one projection over the 3x3 panels).
5. Bow platform a plain dark box with thick rails, its gun never judged close; fins paper-thin, no rudder break showing;
   a grey ball on the stern's tip. The gun's gunsteel/spruce were never seen close.
6. Audit: 91 texels/m median on the hull (a 200 m ship; the atlas of 16 panels is the cure already, don't upscale).

**Tried, and no good:**
- `box(mesh, 'metal', ...)`: only `cylinder()` maps 'metal'; a box gets a material that doesn't exist and draws near white.
- A `.mat` alone for a material that shares a picture (`hull_lower`): acmaps writes flat maps; copy `_norm`/`_spec` too.
- Black paint over the cloth's own shine reads brown: cut the shine under the paint mask.
- Strut feet inside a one-sided car: the eye sees stubs in open air. The cars with windows are two-sided now.
- A keel pipe under the hull: the R class's keel is inside; it drew a black line on cotton.
- Cars' shine 30: brighter than the hull in a searchlight. 12 with hardness 1.0 is right.
- The horizontal fins' "zigzag" crosses are foreshortening from the stern quarter; from above they are whole. Leave them.

**Decisions that must survive:**
- Jay: plain cotton is the default; the black underside (1917, as L 48/L 49) is the livery `black` (`black.skin`).
- Orchestrator, by night: `COTTON = (112,106,92)`, "keep the tone exactly"; `DOPE = (33,34,36)` (dark grey, not black);
  cars `PAINT = (86,93,98)` after Brussels' car; the radiator's core stays as it is; propellers dark.
- Photographs: flat facets between longitudinals stay (L 49); "L 30" low on the bow flank; no outline to the crosses on
  cotton, a pale outline on black; `.mat` values come from `convert.py`, never from the viewer's Save.

**Outside the repository:** the rebuild reads nothing from outside it. In it, beside the script:
`src/aces/aircraft/zeppelin-l30/parabellum.obj` and `post.obj` (the gun and pillar, copied from the Rumpler's), and the
shared `materials/casting`, `materials/gunsteel`, `materials/radiator`, `woods/spruce`, `mounts/pillar`.
Photographs to look at: `~/Coding/aces-sources/photos/zeppelin-l30/` with `sources.md` (13 Commons files still unfetched).
The Python is `~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B`.
