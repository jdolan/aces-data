# albatros-d5: where its polishing stands, 25 December 2026

**State:** `polish-dva` at b54de515, merged to aces-data main by the Orchestrator; nothing unmerged. Clean varnished
plywood, grey-green nose metal, lozenge wings at 4096, crosses whole, no line through the rudder's cross. check_aces
228 of 228. acaudit was last run at c8491b2f, not after; checkcredits and acaxes were never run by me.

**Rebuild** (10 to 20 min; it takes the heavy-job lock itself; run twice, it changes nothing):
`cd <worktree> && ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-d5/rebuild.sh`
Order inside: runup.sh (plywood, upscale, seam, tapes), finishes, level_wheels, tailplane, rudder_seam, lozenge,
`acsurfaces.py build`, `acdetail.py classes` and `build`, varnish, `centreline.py`, then `acocclusion.py albatros-d5`,
which MUST stay
last: rudder_seam.py rewrites points in tail.obj, and check_aces refuses an unbaked point. Don't run the steps singly
out of order, and don't edit a recipe while it runs. Never edit `manifest.mf`.

**The line down the upper wing** (25 Dec) was the centre section, both halves of which wear `wings_right`: the rib tape
and the relief's rib on the centre line, split between two charts, and the unpainted texels between the charts.
lozenge.py lays no tape or bolt's join there, and centreline.py flattens the relief about the line and fills the texels.
A rebuild also moves a few texels of the fuselage's sheets and a point of rudder.obj each time: keep what you meant to
change and `git checkout` the rest.

**Left to do,** worst first (last pass, 25 Dec, fixed: the fin in the fuselage's own panels, `plywood.py`; the data plate
painted out of the plain skin, `STENCIL` box widened; item 3 below not touched):
1. Rib tapes still read as short bright streaks (07, 10), even with `NEAR` 42 in `tapes.py` (was 34): they need to be
   found across the whole chord, not only where a run is under `WIDEST`; try drawing them from the rib positions.
2. A small pink triangle under the upper wing's leading edge by the cut-out (10), and a pale chip at the cut-out's
   right corner (03): a few folded faces in a small panel; place them by hand in `lozenge.py`'s small-panel rule.
3. The tail skid's black shoe and band are still black: `skid()` in `finishes.py` (dark parts-skin faces aft of
   x = -2.4) did not catch them, so they are not on the parts skin; find which skin and material they take.
4. A faint pale mark remains low on the right flank where the data plate was.
5. Wingtips smear edge-on; the audit counts 92 rods, 1 engine part and 23 gun parts on the parts skin, 5 parts white.
6. The rudder panel's 19 mm step shows as a thin shadow line from the right. It is the model's: left by decision.

**Tried, and no good:**
- Finding folded lozenge texels by rasterising in reverse order: finds none. The rasteriser's pick among folded faces
  differs between runs; decide by panel (majority), never by the winning face.
- Spilling the nose paint from all "metal" texels: the sheet's ground has specks that pass for metal; seam.py then
  recut 521k texels (about 200k is right) and the tailplane's black rectangles returned. Spill from big panels only.
- Curing the rudder's line in the texture: the cause was the fin's coplanar rear edge in tail.obj (now 6 mm a side).
- GRIME above 0.2: brown clouds on the plywood. RIB_LIMIT 30: dark rib bars on the upper wing; 16 is right here.

**Decisions that must survive:** `GRIME = 0.2`, `OIL = 0.2`, fuselage `wear=0.35, scratches=0.2, relief=0.5`
(`detail/albatros-d5.py`); `RIB_LIMIT = 16` (`surfaces/albatros-d5.py`); the engine in the shared black enamel; the
three liveries and their colours as `liveries/albatros-d5.py` has them; the `.mat` values as committed (don't press
Save in the viewer). Brightness is not to be tuned to the viewer: its light is Jay's.

**Outside the repository** (`ACES_SOURCES`, default `~/Coding/aces-sources`):
- `~/Coding/aces-sources/albatros-d5a/x/Albatros_DVa/` : the package's original sheets, `objects/Parts.png` among them;
- `~/Coding/aces-sources/albatros-d5a/up/` : the upscaled sheets, written by runup.sh and read by the later steps;
Pictures of each build: `~/Coding/aces-sources/pictures/albatros-d5-{d58eaf7e,c8491b2f,b54de515}`.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py albatros-d5`, as rebuild.sh ends now: 107,480 triangles to 88,704 in all
its parts, the airframe's 60,019 to 43,122. Triangles are only taken out, those that each part hides itself; no corner
is moved. Looked at in 573 pictures before and after: 87 pixels of 396 million differ, none in patches and none of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 3,164 triangles: 107,480 to 91,868, where the thinning before left 88,704. Thinned from the OBJs of
462087e0. Looked at old against new from 5,192 places round all that went, 0.5 to 4 m off: 73 pixels of 3,985 million
differ in all the 5,765 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.

## Relief and gloss (relief.py, 1 January 2027)

`relief.py` runs last and writes, from the model as drawn (acskinbake.py): `fuselage_norm.jpg` and `fuselage_spec.png`
(shared by the liveries), both wings' normal and specular maps, `parts_spec.png`, and the .mat files of the fuselage,
its three liveries, the wings, `parts` and `cockpit`. It shades the four fuselage skins and the wings' skins lightly,
once: `relief.json` holds each shaded skin's digest, and a second run changes nothing. rebuild.sh removes the stamp,
since the steps before it paint the skins afresh. What the Albatros family shares is in `../albatros.py`.

- **Fuselage:** a shell of plywood panels over formers (`HULL`), brick-jointed, each pinned along its edges (pitch
  35 mm), with its own tone, and grain in the colour; the nose's metal panels lap and are screwed
  (`src/.../fuselage_metal.png` is their mask, made once from the default's grey-green). No stringers and no sag.
  Varnish is exponent 120, paint 70.
- **The highlight's squares and speckle** (the full account is in `../albatros.py`, `save_normals`): under varnish one
  step of an 8-bit normal map shows. So `fuselage_norm.png` is a PNG, dead flat between seams and pins, whose slopes
  stop at 1.7 degrees, with no dither and no grain or facet in it; the gloss is one value a panel; and since the
  game's BC7 (mode 6 alone) keeps a texel only if its four values are all odd or all even, the normal map's values
  are all odd and the specular map's all even. Before that, each block of 4 by 4 texels that held a pin came out a
  step off. `r_textureCompression 0` tells the two causes apart. The rebuild's `fuselage_norm.jpg` is removed.
- **Wings and tail's cloth:** ribs at the trailing edge's cusps, as modelled (`UPPER`, `LOWER`). lozenge.py paints its
  tapes every 0.34 m, at no rib: relief.py takes that blend out and shades tapes at the ribs. Sag is 2.2 mm before the
  fleet's exaggeration; deeper read as corrugated iron from above. Dope is exponent 28 above, 42 below.
- **parts and cockpit:** one sheet of swatches, each of one stuff (`PARTS`, by eye). Bare metal is 41% of the faces,
  26% of their area and 42% of the texels drawn, so neither material takes `surface "metal"`; the specular map holds
  each texel's reflectance instead. cockpit.mat names the parts maps; `cockpit_norm.jpg` and `cockpit_spec.png`,
  which acsurfaces.py writes for the alias, are removed.
- **.mat values that changed from the saved ones:** fuselage and liveries `roughness` 2 to 1, `specularity` 3.25 to 3
  (default), 2.4 (Kissenberth, Schleich), 2.5 (Richthofen); wings `roughness` 2 to 1, `specularity` 1.25 and 2.75 to
  2.75 both. parts, cockpit, propeller and wheels keep theirs.
- **Not good yet:** a few blocks still show above the cross, in the highlight of the painted liveries, from very
  near. The fuselage no longer shows its facets from former to former in the relief. The propeller, the wheels and
  the common materials are as they were.

**1 January 2027: the rings go over the deck and the belly.** The sheet is drawn from the side, and `albatros.shell`
fades every joint where a texel is long round the hull: each ring stopped at the shoulder, and from above the fuselage
was one bare board. `relief.py` lays the rings over (`albatros.laid`, in the rows of panels each is in) to the spine
and the keel, and draws the longerons there as wide round the hull as elsewhere. Where a texel is true, which is all
that shows from the side, the maps are as they were. `albatros_joints.py albatros-d5`: 61 ends, 0 loose (it said 34;
some of those were its own, from a sheet baked with the stern's end cap over the belly, which relief.py leaves out).
- Between the rings at -2.08 and -1.64 the upper longeron is left out (`UPPER_GAP`): it is a level about the section,
  the fin's root lifts the section there, and the line dipped to the spine and back as two lines in pieces.
- No pins beside the rings on the deck or under the belly: a texel there is 1 to 2 cm round the hull.
- The skins were not painted again: each took the new joints' shade alone, over the shade it had (relief.json's
  `deck`), and Richthofen's red.json follows. A rebuild from the sources shades them whole. The four skins of
  6f499d79^ no longer give the committed ones through relief.py (they differ by 2 in 255 on average, all over), so
  nothing here was made from them.
- Not good: the deck's grain, which the source drew from the side, is smeared across the spine as before.

**1 January 2027: the bare metal of `parts` and `cockpit` has materials of its own** (`metal.py`, last in rebuild.sh).
`parts-metal` and `cockpit-metal` take the faces whose middle lies in a bare swatch of the sheet (relief.py's `PARTS`
and `STUFF`: aluminium, steel, blued steel, the stained sheet): of `parts` 7,448 of 16,386 faces (45.5 %) and 6.78 of
26.44 m2 (25.6 %); of `cockpit` 1,542 of 5,699 faces (27.1 %) and 0.10 of 0.42 m2 (23.7 %); together relief.py's
41 % and 26 %. No face has corners in both a bare and a covered swatch. Only the `usemtl` above a face changes. The
two .mat files are the old ones' lines and `surface "metal"`, with the same three pictures; the specularmap is
relief.py's, which already holds each metal's reflectance (aluminium 0.62, steel 0.50, blued 0.30, sheet 0.33).
`cockpit-metal` is listed with `cockpit` among the internal faces of model.cfg. The `-lod` models keep `parts` and
`cockpit`. relief.py counts the two new names as the sheet's, and run after metal.py it changes no file.
Seen: the wires and turnbuckles catch the sky; the ammunition boxes beside the guns go pale in shade, since their
picture is a pale grey (131 to 169 of 255, where the shared aluminium is 95) and the sky now lies on top of it. No
more pixels are blown than before. A darker picture in the bare swatches would cure it, and is a change of colour.
Not seen from the seat: the viewer has no such view, so the cockpit was looked at from above and behind, pilot in.
Pictures: `~/Coding/aces-sources/pictures/split-metal/albatros-d5/`.
