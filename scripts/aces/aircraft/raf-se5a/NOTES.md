# raf-se5a: where its polishing stands, 25 December 2026

**State:** branch `polish-raf-se5a` at aa75f894, merged into aces-data main. It looks like an olive-brown S.E.5a with
varnished wood struts, legs and propeller, cream undersides with crisp roundels, and a pine cockpit; the nose sides
are still fabric tan and the fin still banded.

**Rebuild:** from the worktree's root, `~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/raf-se5a/rebuild.sh`.
Its order: finishes.py, engine_bay.py, cockpit.py, parts.py, `acsurfaces.py build`, `acdetail.py classes`,
`acdetail.py build`, then engine_bay.py, cockpit.py, parts.py again, then `acsurfaces.py mats`.
- cockpit.py and parts.py find their faces by the material worn, and find nothing once run. To change their rules,
  take the OBJs back first: `git checkout 23daed39 -- target/aces/models/aircraft/raf-se5a/*.obj`, then the whole order.
- `acgunmetal.py raf-se5a` was run once by hand and is not in rebuild.sh. Don't run it again without looking.
- The second proving rebuild (same bytes twice) was never run. Nor the audit after round one, nor check_aces after it.

**Left to do, worst first:**
1. Nose sides (fuselage forward of x 1.75) are fabric tan; photographs show dark grey-brown riveted metal. The
   `dope` MARK in surfaces/raf-se5a.py paints PANEL there on parts matching `/fuselage$`, and nothing visible changed:
   the faces are on `texture_cowl` or an object of another name. List the objects with x > 1.75 and widen `parts`.
2. The Vickers' cream-white feed block. `feed()` in parts.py darkened palette.png's white swatch; the block still
   draws pale, so it wears another material (try glass_ffffff, glass_e6e6e6, brushed_alloy). Find it by its place.
3. Fin: horizontal bands and rivet dots, in the relief as well as the paint. Flatten the fin in the clean normal map
   (a rib set of its own with low strength, or a MARK that flattens relief on `/derive$`).
4. Dope lighter and more olive than F904's dark chocolate. PC10 in surfaces/raf-se5a.py, KHAKI in parts.py: both.
5. Undersides blotchy under the cream, with no ribs or spars showing. Raise the cream's cover; ribs want the relief.
6. Exhaust front is a flat cap; wheel covers are flat discs with a dot hub: geometry.
7. No fuselage roundel on the default; one livery only (McCudden). Texel density 162 a metre: the skin was not laid out again.

**Tried, and no good:**
- Lowering `wear` or the engine's `weep` to cure pale flakes on the cowl: they were a gloss overflow in the shared
  acdetail.py, fixed on main (fa21a4f3). weep is back at 1.2.
- `rewood.read_obj/write_obj` for parts.py: they stop at acleather's mark and miss groups after it.
- Covering the fin's bands with paint at 0.92: they are relief.

**Decisions that must survive:**
- Jay saved: texture.mat and texture-mccudden.mat 2.75 / 1.56 / 2.18 (roughness, hardness, specularity);
  panel.mat 1.36 / 1.58 / 1.04; the gun's 5.38 / 3.47 / 2.36. The MATERIALS rules keep them; check `git diff -- '*.mat'`.
- engine_bay.py and the blued steel answer Jay's last words (valve covers, radiator, hub, Lewis). Keep them.
- McCudden's livery whole. Stay at 2048.
- From the photographs: wing ribs are real ridges (30 degrees), fin and rudder nearly flat; struts, legs, axle and
  propeller varnished wood; undersides clear-doped cream; rudder blue at the post, white, red.
- Seat 4 cm lower (aircraft.json seats z -0.19015): the pilot's elbows showed through the sides.

**Outside the repository:**
- `~/Coding/aces-sources/se5a/dl/x/RAF-S-E-5/Models/` (the source model and skins; SOURCE in surfaces/raf-se5a.py,
  ACES_SOURCES in aircraft/raf-se5a/jobs.py).
- `~/Coding/aces-sources/photos/raf-se5a/` and its sources.md: to look at only. Pictures: `~/Coding/aces-sources/pictures/raf-se5a-*`.
