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

**31 December: laid out afresh (Jay).** charts.py, in rebuild.sh before relief.py: the decking before and behind the
cockpit, which wore the fuselage's side view edge on, has charts of its own at the sheet's bottom right, where the
source's unused woods were; the cut-out's edge is one unrolled strip in the upper surface's dope, in place of what
edges() laid; the tops of the front legs are spruce, which were gunsteel. The far models take the same. Seen in the game
in the default and a8898. The fuselage's belly still wears one row of texels, drawn out across it: plain paint.

**Teeth down the decking's spine** were the sheet's mustard beyond the chart, whose edge the spine lies along:
acbleed.py, in rebuild.sh after the detail build. Photograph f904 has that decking plain PC10.

**Stripes down the headrest fairing** were the same mustard, taken from the edge texels of its spine, which acbleed.py
counts as the face's own, and carried outward: spine.py, in rebuild.sh after acbleed.py, fills the band past both edges.

**Left to do, worst first:**
1. Exhaust front is a flat cap; wheel covers are flat discs with a dot hub: geometry.
2. Two liveries (McCudden, A8898). Texel density 162 a metre: the skin was not laid out again.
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
- Lowering texture_cowl's gloss to make the panels read darker: no visible change.
- Relief raised from the diffuse's own mottle and weave (the skin's maps before relief.py): the weave was 2 cm to
  the thread and read as burlap, and the ribs hardly showed. relief.py draws the maps from the structure instead.
- The cloth's sag at its true depth (6 mm a bay): the aircraft read flatter than before. relief.py's CLOTH draws it
  five times deeper, the gloss runs from rubbed crests to dull hollows, and the diffuse takes paler tapes and
  darker hollows, which is all that shows the ribs with the sun along them.
- A rib as a sharp crest between two sagging bays: from above it drew as clapboard. The cloth turns over the cap.
- `rewood.read_obj/write_obj` for parts.py: they stop at acleather's mark and miss groups after it.
- Covering the fin's bands with paint at 0.92: they are relief.

**Decisions that must survive:**
- The skin's materials are relief.py's: roughness 1, specularity 2.75, for texture, its liveries and texture_cowl,
  one normal map and one specular map for them all (texture_norm.jpg, texture_spec.png). They replace what Jay saved
  under the old lighting (2.75 / 1.56 / 2.18, roughness, hardness, specularity): the maps are made for roughness 1,
  and the gloss is in the specular map's alpha. The MATERIALS rules and detail/raf-se5a.py agree with relief.py.
  Jay's other saved values stand, less their hardness: panel.mat 1.36 / 1.04; the gun's 5.38 / 2.36.
- relief.py takes the weave out of the three diffuse maps, shades them at hinges, seams, soot and rubbed rib crests,
  and stamps each one's sha1 in relief.json so that a second run leaves it alone. To do the diffuse again, restore
  the three .jpg from before relief.py (`git checkout 9b090d7e~1 -- .../texture*.jpg`, or run the build) and delete
  relief.json. Its constants (rib pitches, spars, hinge lines, longerons, panel seams) are measured from the OBJs.
- Every specular map's rgb is a reflectance (paint, dope, varnish 0.04; worn steel 0.42; brass), and its alpha the
  gloss. The engine bay's materials and the exhaust take `surface "metal"`, written by the painters' bare(), so that
  they mirror the sky by their reflectance: without it the enamelled valve covers were dead in the shade.
- engine_bay.py and the blued steel answer Jay's last words (valve covers, radiator, hub, Lewis). Keep them.
- McCudden's livery whole. Stay at 2048.
- From the photographs: wing ribs are real ridges (30 degrees), fin and rudder nearly flat; struts, legs, axle and
  propeller varnished wood; undersides clear-doped cream; rudder blue at the post, white, red.
- Seat 4 cm lower (aircraft.json seats z -0.19015): the pilot's elbows showed through the sides.

**Outside the repository:**
- `~/Coding/aces-sources/se5a/dl/x/RAF-S-E-5/Models/` (the source model and skins; SOURCE in surfaces/raf-se5a.py,
  ACES_SOURCES in aircraft/raf-se5a/jobs.py).
- `~/Coding/aces-sources/photos/raf-se5a/` and its sources.md: to look at only. Pictures: `~/Coding/aces-sources/pictures/raf-se5a-*`.

**Liveries from profile plates (Jay, 26 December 2026).** `a8898` is S.E.5 A8898 of No. 60 Squadron, 1917, painted
after P. Endsleigh Castle's profile, looked at and not copied; one profile is its only source, so it is the scheme as
drawn: the nose red back to x 1.06 above the exhaust and the whole engine bay red; the roundel moved aft to x -0.80
with a white ring; a red band with white edges slanting ahead of the tailplane; the fin white above its base with a
green fern; A8898 in white, 0.155 m, on the fin's base.
- The default's roundel is painted out first (`ROUNDEL_OUT`), and `UNDER` lays the wear from a fuselage without it: a
  faint ring showed through otherwise. The default and mccudden keep their roundels, which are paint, unchanged.
- Not drawn: the red wheel covers (they wear `dope`, which the wings' edges wear too) and the thin white outline of
  the engine bay's panels.
- A rebuild writes wood1.jpg, its maps and brushed_brass2.jpg again, different each time and no better: take them back
  with `git checkout` before a commit.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py raf-se5a`, as rebuild.sh ends now: 47,316 triangles to 32,952 in all its
parts, the airframe's 35,383 to 21,130. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 534 pictures before and after: 45 pixels of 369 million differ, 3 in patches and 3 of sky through
the skin; from 49 places of the seat and the sights, 4 pixels of sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 1,968 triangles: 47,316 to 34,920, where the thinning before left 32,952. Thinned from the OBJs of
462087e0. Looked at old against new from 1,672 places round all that went, 0.5 to 4 m off: 87 pixels of 1,525 million
differ in all the 2,206 pictures, 12 in patches, no pixels of sky through the skin; from the seat, 2 pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.
