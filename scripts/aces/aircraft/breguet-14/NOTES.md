# breguet-14: where its polishing stands, 25 December 2026
**State:** `polish-breguet-14` at fb8ba287, merged to main. French four-colour camouflage over pale grey undersides,
riveted dark-green cowl, blacked gun ring on stanchions, bare wire wheels, rudder lettered "Bre 14 A2 / N° 2016";
audit: 2 of 108 rods on a skin, 199 texels/m, ribs 21 degrees, 18.9 MB.

**Rebuild** (from the repository's root or anywhere; it cds itself):
`scripts/aces/tools/heavy.sh scripts/aces/aircraft/breguet-14/rebuild.sh`
It runs skin.py, parts.py, fittings.py, `acsurfaces.py build`, `acdetail.py classes` and `build`, `acocclusion.py`,
`acmaps.py --list`. Afterwards restore Jay's coaming, which the rebuild overwrites:
`git checkout HEAD -- target/aces/models/aircraft/breguet-14/coaming.mat coaming.jpg coaming_spec.png` (full paths).
parts.py and fittings.py work on the OBJs in place and mark what they have done (in the OBJ's head): to redo the
wheels or the ring, first check out the OBJ from before (wheels.obj from a12c848d). `interior.jpg` and
`interior_spec.png` come out a little different each rebuild; harmless.

**Last pass, 25 Dec:** the hub is a round brass plate with eight bolts (hubplate() in fittings.py, aircraft/common/brass); the radiator
frame's orange and tan strips are in the strut green (parts.py); RIB_LIMIT 16; OIL 0, DIRT 0.12.

**Left to do**, worst first:
- Cowl louvres are stepped slabs, radiator a grid over honeycomb (views 05, 04): the survivor has pressed slots and
  vertical shutter slats (bourget-1, -2, -6). Cure: new geometry in fittings.py, as wheels() replaced the covers.
- Upper wing ribs read as broad soft bands (07); the trailing edges undulate unevenly (source geometry).
- (Speckle under the lower wing's roots: gone, it was the wheels' mud; WHEELS = [] in detail/breguet-14.py.)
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

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py breguet-14`, as rebuild.sh ends now: 73,867 triangles to 70,372 in all its
parts, the airframe's 36,669 to 33,250. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 720 pictures before and after: none of 498 million pixels differs; from 58 places of the seat and
the sights, no sky in 5508 pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to change
anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 1,690 triangles: 73,867 to 72,062, where the thinning before left 70,372. Thinned from the OBJs of
462087e0. Looked at old against new from 2,985 places round all that went, 0.5 to 4 m off: no pixels of 2,561 million
differ in all the 3,705 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
5,508 pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January 2027: relief and gloss.** `relief.py`, last in rebuild.sh (its head says what is drawn and why). The skin's
normal and specular maps are drawn from where each texel lies: ribs 0.345 m apart from the middle on both wings and the
tail, 4.8 mm of sag (the fleet's 0.0139 of the bay), tapes, open hinges as whole lines, the fin and the rudder flat in
their hem, the fuselage's cloth taut and flat. `texture.mat` is `roughness 1`, specularity 2.75 as before; RIB_LIMIT and
ROUGHNESS in surfaces/breguet-14.py still make acsurfaces' map, which relief.py then replaces.
- No two places share a texel of the skin but on the root box and the fittings' squares (2 in 1000).
- `cowl`: painted sheet, no metal flag (no. 2016 wears dark green over it now; bourget-1.jpg shows it part bare in the
  older display). Its gloss went from an exponent of 14 to an enamel's 70. `belly` and `deck`: the dope's gloss (42 and
  28, from 2.8), specularity 2.75. `exhaust`: burnt black, so no `surface "metal"`, and a reflectance of 0.04 for 0.2:
  flagged, it mirrored the sky in pale grey.
- Tried, and no good: stringers under the decking behind the gunner (they show on the original): the decking's texels
  are drawn out along the fuselage, and the facets came out as scales. The whole sheet in one piece at 4096: 11 GB;
  it is worked in three bands of rows, 4.3 GB.
- Not good still: each aileron stands some centimetres outboard of its place in the viewer, more toward the tip, so
  its ribs and the roundel's rim step at the hinge (the paint did before this, too). From below and abeam the cowl's
  sunlit side goes white, before and after alike. The cowl's louvres are still slabs, and its riveted joints a
  painter's grid, not the original's panels.
- Pictures: `~/Coding/aces-sources/pictures/relief/breguet-14/` (before-NN, after-NN, beside-dva-13).
