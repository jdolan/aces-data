# breguet-14: where its polishing stands, 25 December 2026
**State:** `polish-breguet-14` at fb8ba287, merged to main. French four-colour camouflage over pale grey undersides,
riveted dark-green cowl, blacked gun ring on stanchions, bare wire wheels, rudder lettered "Bre 14 A2 / N° 2016";
audit: 2 of 108 rods on a skin, 199 texels/m, ribs 21 degrees, 18.9 MB.

**Rebuild** (from the repository's root or anywhere; it cds itself):
`~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/breguet-14/rebuild.sh`
It runs skin.py, parts.py, fittings.py, `acsurfaces.py build`, `acdetail.py classes` and `build`, `acocclusion.py`,
`acmaps.py --list`. Afterwards restore Jay's coaming, which the rebuild overwrites:
`git checkout HEAD -- target/aces/models/aircraft/breguet-14/coaming.mat coaming.jpg coaming_spec.png` (full paths).
parts.py and fittings.py work on the OBJs in place and mark what they have done (in the OBJ's head): to redo the
wheels or the ring, first check out the OBJ from before (wheels.obj from a12c848d). `interior.jpg` and
`interior_spec.png` come out a little different each rebuild; harmless.

**Last pass, 25 Dec:** the hub is a round brass plate with eight bolts (hubplate() in fittings.py, materials/brass); the radiator
frame's orange and tan strips are in the strut green (parts.py); RIB_LIMIT 16; OIL 0, DIRT 0.12.

**Left to do**, worst first:
- Cowl louvres are stepped slabs, radiator a grid over honeycomb (views 05, 04): the survivor has pressed slots and
  vertical shutter slats (bourget-1, -2, -6). Cure: new geometry in fittings.py, as wheels() replaced the covers.
- Upper wing ribs read as broad soft bands (07); the trailing edges undulate unevenly (source geometry).
- Speckle under the lower wing's roots (09) remains even at OIL 0 and DIRT 0.12: not the detail pass's; look at
  the clean skin's underside paint in skin.py (UNDER) and the sheet's own noise.
- Brown/green border on the upper wing still faintly saw-toothed close up (07, left): the source's own steps.
- Cockpit walls' grain coarse and earthy; the survivor's is plain plywood (bourget-5): see cockpit() in skin.py.
- Rudder and roundel blue (BLUE in skin.py) is darker than the survivor's; the rudder's weights are left off.
- No livery: no escadrille with a photograph behind it turned up.

**Tried, and no good:**
- Cream undersides: read khaki in the viewer's shade. Neutral pale grey (180,180,172) reads right.
- Blending paints by distance to the source's colours: stepped, muddy edges. Choose a paint, median-filter, then colour.
- Telling the lower wing's dark olive from black brown by lightness: use warmth, (R-B)/light, 0.36 against 0.51.
- Guessing the undersides' rectangles on the sheet: grey strips on the wing tops. Measure on a preview (UNDERSIDES).
- Roundels on the lower wing's top: taken off at the Orchestrator's word (the survivor's tips are out of frame).
- Taking part faces by `part_of` alone: faces made by `cut()` have no part; take them by place (`fuselage()`).
- Changing texture.mat's specularity by hand: what acdetail computes (2.75) stands, by the Orchestrator's ruling.

**Decisions that must survive:** Jay's saved `coaming.mat`, `coaming.jpg`, `coaming_spec.png`. The colours in
skin.py's CAMOUFLAGE and parts.py's PAINT, taken from the Le Bourget survivor (bourget-1..6). RIB_LIMIT 16 in
surfaces/breguet-14.py. Detail: PATCHES 2, DIRT 0.2, FADE_AMOUNT 0.15, OIL 0, DIRT 0.12 (the last pass). Textures at 4096. Wire wheels,
not discs. No `envmap sky` on the side window's two panes. aircraft.json: only the observer's seat, muzzle, hit box
and arcs were moved (first round), to stand him in the ring.

**Outside the repository:**
- `~/Coding/aces-sources/dl-Breguet-14/x/Breguet-14/Models/` (the source; `Liveries/2048x2048/army.png`,
  `Interior/interior.png`), read-only.
- `~/Coding/aces-sources/breguet-14-up/army4k.png`, `interior.png`, `panel.png`: written by skin.py, read by acsurfaces.
- `/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf` (the rudder's lettering; macOS only).
- Photographs, to look at only: `~/Coding/aces-sources/photos/breguet-14/` with `sources.md`.
- Pictures: `~/Coding/aces-sources/pictures/breguet-14-fb8ba287/` (final), `breguet-14-08c40344/` (before).
