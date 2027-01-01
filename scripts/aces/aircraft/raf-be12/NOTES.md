# raf-be12: where its polishing stands, 25 December 2026
**State:** branch polish-raf-be12. Struts in spruce, wires in gunsteel, a riveted grey cowl, black cylinders, steel
Lewis guns, even khaki and cream fabric with faint ribs, a plain khaki fin, a honey plywood instrument board.

**Rebuild** (from the worktree's root; `convert.sh` holds the same steps but was NEVER run end to end: prove it first):
1. `scripts/aces/aircraft/raf-be12/convert.sh` up to acleather (it makes the OBJs from the source model), or take the
   unsplit OBJs with `git checkout 08c40344 -- 'target/aces/models/aircraft/raf-be12/*.obj'`.
2. `python3 -I scripts/aces/aircraft/raf-be12/finishes.py` (moves parts to their materials; a second run says "the
   parts have their materials"). It needs the UNSPLIT OBJs: on split ones it finds nothing to move, and the panels keep
   the UVs of the fuselage sheet, which a re-laid cowl face has lost. After it, `acocclusion.py raf-be12` once more.
3. `python3 -I scripts/aces/aircraft/raf-be12/paint.py` (writes build/aircraft/raf-be12.paint/*.png, git-ignored; it
   reads the shipped OBJs to know which way each texel faces, so it runs after step 2).
4. `heavy.sh python3 -I scripts/aces/acsurfaces.py build scripts/aces/surfaces/raf-be12.py`
5. `python3 -I scripts/aces/acdetail.py classes scripts/aces/detail/raf-be12.py`, then `heavy.sh ... acdetail.py build`
   the same recipe (one skin alone: add its name, e.g. `be12_wings`).
6. `python3 -I scripts/aces/acsurfaces.py mats scripts/aces/surfaces/raf-be12.py`, then `acocclusion.py raf-be12`, then
   `acsaved.py raf-be12`, which puts back the finishes Jay saved. Run it after finishes.py alone too.
Do NOT let the recipe's DROPS reach finishes.py (it resets them itself), and do not hand-edit cowl/panels/exhaust/
cover/propeller .mat or textures: finishes.py writes them, the recipe's empty rule leaves them alone.

**Left to do** (none that a player sees at once; from the blind look of 25 Dec):
1. The dials read as white noise in aircraftfu's cockpit picture: not checked in the game itself.
2. Weathering still a little cloudy on the fuselage's decking (DIRT is 0.3 in detail/raf-be12.py; lower it further).
3. The proving rebuild from convert.sh has never been run end to end.

**Fixed, and seen fixed:** the wings' dark bands (they were the rib ridges at the fleet's RIB_LIMIT of 30 degrees:
`RIB_LIMIT = 16.0` in surfaces/raf-be12.py; a rib set's `scale=` cannot do it); the fin's planks and stain (paint.py
flattens all of the fin); the upper wing's grey leading edge (paint.py pads the sheet's ground with the nearest paint);
the cowl's white specks (panels() clips at 1.08); LIFT HERE (EDGE 25 on the fuselage keeps the stencil whole); the
instrument board (paint.py BOARD, HONEY); the undersides, which read khaki (paint.py CREAM, with a thin dark line a
rib, and DIRT 0.3); the fuselage roundels' missing white (paint.py roundels()); mustard wheel covers (pale grey);
barcode stripes on the walls about the wings' edges (finishes.py edge(), lay_edge() lay them on plain fabric); the
airscrew (finishes.py has its own propeller(), the Albatros C.III's word for word, in DARK_PLY and LIGHT_PLY).

**Dropped:**
- The decking's UVs are not re-laid: with the fabric evened it no longer smears; what streaks remain are the weathering's.
- The windscreen's pale blue: the glass is the fleet's own (the S.E.5a's .mat is the same); not this aircraft's to change.
- Faceted rudder and tailplane tips, the two-bladed propeller where the B.E.12 wore four blades, side exhausts where
  it had upright stacks, twin Lewis guns: the source's shape, and modelling that the polish does not do.
- 4096 sheets: at 197 texels a metre nothing reads soft from the distances a player sees it at since the fabric is plain.
- A white-outlined serial on the fin, a second livery: none asked for; Jay's to ask.
- Undercarriage legs in light paint (the period photograph) against the replicas' varnish: the varnish stays.

**Tried, and no good:** shared `engine` on the cylinder block (rust camouflage) and `casting` (concrete): `enamel` is
right. Cowl grey (72,76,78) reads white, (46,49,50) too dark: (60,64,66) stays. New levels in the guns' clean skin
(acdetail's charcoal replaces it: use BLUED and `blacken`). Classing fabric by lightness (a stain on cream becomes a
hard-edged shape: class by facing). `scale=0.5` on the ridges and KEPT 0.25 -> 0.12 against the bands: no visible change (acsurfaces softens
every rib set to RIB_LIMIT whatever its strength). RIB_LIMIT 12: the ribs all but vanish.

**Decisions that must survive:** PC10 khaki above (the wings' own (70,60,44), the fin brought to it), cream below;
cowl in blue-grey paint as the B.E.2e replicas (not bare aluminium as the R.E.8); black cylinders, dull burnt exhaust,
khaki wheel covers, varnished spruce struts. The skins' specularity (1.5, 1.25) is acdetail's own; cowl.mat and
exhaust.mat are as Jay saved them (acsaved.py). aircraft.json was never touched.

**Outside the repository:** ~/Coding/aces-sources/raf-be12/ (the source model, and `up/be12_fuse.png`, `up/be12_wings.png`,
`up/cockpit_1.png`, `up/cockpit_2.png`, `up/Lewis3.png`: the upscaled sheets that finishes.py, paint.py and the recipe
read); ~/Coding/aces-sources/photos/raf-be12/ (22 photographs and sources.md: look only); the audit,
~/Coding/aces-data-polish/scripts/aces/acaudit.py; scripts/aces/acpainters.py, imported by both scripts.

**Jay, 25 December (the nose zippered into the fuselage; the radiators were on the fabric's material):** finishes.py
cuts the decking's triangles at the paint's joint (JOINT), mirrors the right side's panel from the left, and lays the
two radiator cores on the shared radiator with `cowl` about them. Proven: the unsplit OBJs of 08c40344, run through
finishes.py before this change, gave the shipped OBJs face for face. Step 2 of the rebuild above is all it takes.

**Jay, 26 December:** windscreen.py (after aclewis.py in convert.sh) rounds the windscreen and takes off the ring
sight's card, which hung under the top wing fixed to nothing. The Lewis guns are 30 degrees up, turned about the
stand's cross bar (aircraft.json); aclewis.py finds the model's own by its `source` pose.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py raf-be12`, as convert.sh ends now: 53,929 triangles to 39,428 in all its
parts, the airframe's 45,616 to 31,939. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 780 pictures before and after: 55 pixels of 539 million differ, 12 in patches and none of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 2,157 triangles: 53,929 to 41,585, where the thinning before left 39,428. Thinned from the OBJs of
462087e0. Looked at old against new from 3,319 places round all that went, 0.5 to 4 m off: 314 pixels of 2,833 million
differ in all the 4,099 pictures, 1 in patches, 1 pixel of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January: the cloth has depth** (`relief.py`, last in convert.sh; the fleet's pass,
`aces-sources/plans/relief-brief.md`). This sets aside `RIB_LIMIT = 16.0` for the wings' sheet: the fleet's measure is
the Pfalz D.III's, 2.2 mm of sag in a bay of 0.28 m, scaled to each surface's bay. Both wings and their four ailerons
2.6 mm (ribs 0.3285 m apart from 0.32 m, where the old map had them), tailplane and elevator 2.6 mm (0.33 m), rudder
1.6 mm (0.207 m by the height, near the old map's uneven ones); hinges open; the fin as it was. The rear fuselage has
half a millimetre of sag between uprights 0.45 m apart on the sides and underneath, behind x = -1.1: by eye, no drawing
at hand. Whatever else is on the two sheets keeps its old relief, doubled for roughness 1. `be12_wings` is at roughness
1, specularity 2.75; `be12_fuse` at roughness 1 with its 1.5 and its specular map as they were. The wings' colour takes
the hollows' shade once, by a stamp (`relief.json`); `achue.py --against` the shipped sheets: no texel's hue moved
(greatest 0.05). The rib stations were not checked against a photograph.

The sheet's charts lie on one another: a stretch of each wing on the next, the middle of the upper wing on the lower,
the elevator's top on the tailplane's (its whole top: the elevator has no texels of its own above). The first run took
the last face baked for each texel and stamped one part's outline on another's cloth. `worn.py` (beside the recipes)
keeps every wearer: a texel's ribs are those of the wearer with the largest chart, a rim is drawn only where every
wearer has one, and the rim's distance is measured on the model, 2 mm a cell. `relief.py --check` says what that
costs: the wearers' ribs are not the same ones on 153,276 of the upper wing's texels and 131,125 of the lower's, so
those stretches show their neighbour's ribs, a bay narrower or wider where the charts meet, as the old map did; the
elevator's top has the tailplane's ribs (the same stations) and no rim of its own.

`cowl` and `panels` are paint by the decision above, yet were flagged `surface "metal"` and mirrored the sky as bare
metal. relief.py takes the flag off and gives their specular maps a paint's reflectance (0.04; they held 0.198); the
gloss, roughness and specularity are as they were (cowl.mat's are Jay's, acsaved.py).
