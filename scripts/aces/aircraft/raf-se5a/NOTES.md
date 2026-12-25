# raf-se5a: where its polishing stands, 25 December 2026

**State:** branch `polish-raf-se5a` at aa75f894, merged into aces-data main. It looks like an olive-brown S.E.5a with
varnished wood struts, legs and propeller, cream undersides with crisp roundels, and a pine cockpit; the nose sides
are still fabric tan and the fin still banded.

**Rebuild:** from the worktree's root, `scripts/aces/tools/heavy.sh scripts/aces/aircraft/raf-se5a/rebuild.sh`.
Its order: finishes.py, engine_bay.py, cockpit.py, parts.py, `acsurfaces.py build`, `acdetail.py classes`,
`acdetail.py build`, then engine_bay.py, cockpit.py, parts.py again, then `acsurfaces.py mats`.
- cockpit.py and parts.py find their faces by the material worn, and find nothing once run. To change their rules,
  take the OBJs back first: `git checkout 23daed39 -- target/aces/models/aircraft/raf-se5a/*.obj`, then the whole order.
- `acgunmetal.py raf-se5a` was run once by hand and is not in rebuild.sh. Don't run it again without looking.
- The second proving rebuild (same bytes twice) was never run. Nor the audit after round one, nor check_aces after it.

**The cut-out's edge** (Jay: striped from the pilot's seat) is laid flat on the underside's cloth by finishes.py's edges(); it is
safe to run again.

**Teeth down the decking's spine** were the sheet's mustard beyond the chart, whose edge the spine lies along:
acbleed.py, in rebuild.sh after the detail build. Photograph f904 has that decking plain PC10.

**Stripes down the headrest fairing** were the same mustard, taken from the edge texels of its spine, which acbleed.py
counts as the face's own, and carried outward: spine.py, in rebuild.sh after acbleed.py, fills the band past both edges.

**Left to do, worst first:**
1. Exhaust front is a flat cap; wheel covers are flat discs with a dot hub: geometry.
2. One livery only (McCudden). Texel density 162 a metre: the skin was not laid out again.
3. The mottle under the wings is faint now; ribs and spars show as soft shadows. Fine.
4. Never run: the proving rebuild (same bytes twice), the audit since round one, the blind look (Jay dropped it).
5. Dope colour is ONE value: `PC10` in surfaces/raf-se5a.py (parts.py reads it). Jay may want it lighter: change PC10
   (and PANEL beside it), run rebuild.sh. (43,33,24) draws as a dark chocolate; the first try (62,52,36) was olive-tan.

**Fixed, 25 Dec, and seen fixed:**
- Fuselage roundel on the default (dope() in surfaces/raf-se5a.py); ribs and spars as shadows under the cream.
- Nose sides: the panels' paint had landed, but (56,53,47) beside a dope of (62,52,36) reads as one colour. Dope is now
  (43,33,24), panels (36,35,33): chocolate fabric, dark grey metal. Colours draw far lighter than their texels.
- The Vickers' pale block: brushed_brass2, a box at x 2.05 to 2.17, its brass near white. feed() scales it to BRASS.
- Fin: rib strength 0.8, paint cover 0.97. Its ribs are faint horizontal lines, as a fin's are.
- Airscrew: parts.py has its own painter, propeller(), and varnish() scales the wood to MAHOGANY. It does not call the
  AEG's painter, whose woods changed under it and turned the airscrew orange.

**Tried, and no good:**
- Lowering `wear` or the engine's `weep` to cure pale flakes on the cowl: they were a gloss overflow in the shared
  acdetail.py, fixed on main (fa21a4f3). weep is back at 1.2.
- Lowering texture_cowl's hardness to make the panels read darker: no visible change.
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
