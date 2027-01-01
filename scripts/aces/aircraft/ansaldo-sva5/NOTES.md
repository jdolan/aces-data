# ansaldo-sva5: where its polishing stands, 25 December 2026

**State:** branch `polish-ansaldo-sva5`, last pass 25 Dec (see `git log`). Amber varnished plywood with pinned joints
and a glossier varnish, clean cream linen with little shade, black struts, bare aluminium nose with open louvres, a
walnut board, sharp roundels on a 4096 sheet, and 11721's Lion of St Mark as the livery `serenissima`. Fixed in this
pass: louvres (dark openings), undersides' mud and grime, the package's lion no longer shows in the plain skin's relief,
the deck's wool, the ribbons' yellow lines rounded, the board all walnut, a propeller painter of its own in finishes.py
(the AEG's changed; propeller.jpg and .mat match main).

**Rebuild:** one command, `scripts/aces/aircraft/ansaldo-sva5/rebuild.sh` (finishes.py, plywood.py, cockpit.py board,
acsurfaces build, acdetail classes and build, cockpit.py glass; the heavy steps go through heavy.sh).
- `finishes.py` moves faces only on OBJs that still wear the skin. To add or change a rule, first
  `git checkout 08c40344 -- 'target/aces/models/aircraft/ansaldo-sva5/*.obj'`, then run rebuild.sh.
- Never edit rebuild.sh while it runs (bash dies half way and acdetail is skipped without a word).
- The second rebuild that proves the first, check_aces and the audit were not run after the last pass; no blind look.

**Left to do, worst first:**
1. Cockpit from the seat (`views.sh` cockpit picture): the coaming and frame are bare grey aluminium and the board is
   walnut with three dials; no leather rim, switches or wiring. Photographs of the cockpit are thin (sources.md).
2. Belly and top deck are smeared from the side charts; free sheet space at 2048 scale: rows 0-110, and x 24-790, y 1690-2040.
3. Upper-wing tank is plain casting; wing and tailplane ribs read as soft bands in the sun; the wings' undersides are a
   little grey-brown (lower `grime`, or SHADE, in `detail/ansaldo-sva5.py`).
4. A glossier amber was done through the class (plywood spec 0.5 in surfaces recipe); Jay may want more.
5. No blind second look was made.

**Tried, and no good:** a bilateral blur for the linen (erased the wings' outlines); `upscale.py` for 4096 (caps at
2048: use `tools/aircraftfu/convert/upscale.py --size 4096`); ridge 0.33 on the fin and rudder (still banded; 0.12 now); finding the lion's
field as "the largest red pieces" of the whole sheet (they are the wings' red tips: mask to the fuselage first); closing
the field's hole by red alone (the lion's wing touches the yellow edge: fill red | yellow); a grain relief on the plywood class (it broke the deck's highlight into wool: `grain=0.0`); the package's picture as the source of the skin's relief and grime (it carried the lion's stains into the plain skin: classes `ribbed`, `plywood`, `metal` take detail 0 and grime 0).

**Decisions that must survive:** `texture.mat` specularity 3.25; `interior.mat` specularity 1.25
(Jay's, from the viewer). Photographs: struts and undercarriage gloss black, wheel covers cream, plywood amber
(142,84,36), nose bare aluminium, propeller red-brown, S.V.A. in dark blue on the plain machine, rudder ribs as lines.
The lion livery stays, as its own livery, default plain. Its ABOUT names no pilot.

**Outside the repository:**
- `~/Coding/aces-sources/sva5/dl/x/Ansaldo-SVA5/Models/texture.png` (the package's skin; and the package's model, read by acsurfaces)
- `~/Coding/aces-sources/sva5/up/texture_4096.png` (its upscale; rebuild.sh makes it if missing, upscayl-standard-4x)
- `~/Coding/aces-sources/sva5/up/texture_plain.png`, `texture_serenissima.png`, `panel_plain.png` (written by plywood.py and cockpit.py)
- `/System/Library/Fonts/Supplemental/Arial Bold.ttf` (the S.V.A. lettering)
- `~/Coding/aces-sources/photos/ansaldo-sva5/` with `sources.md` (27 photographs; to look at only)

**Relief (Jay, 25 December):** `relief.py`, after acdetail in rebuild.sh, gives the plywood, the nose's aluminium, the
cowl, the cockpit and the airscrew theirs where the maps were flat; the cowl's roughness is 1 (at 0 nothing showed).
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on the
  wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py
  ansaldo-sva5 aileron-left aileron-right` took the walls out (39 and 40 faces) and laid a half-round about each hinge
  (304 faces each), with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges moved
  half a millimetre. Before it, `ailerons.py` gave each aileron the skin that FlightGear's model keeps in the wing's
  object: three triangles of the underside behind the hinge, 46 cm of it, and on the right three of the top's by the
  tip. They stood still in the wing while the aileron turned, and left a hole in it that showed the sky. The occlusion
  is baked again. After a conversion: `ailerons.py`, then `achinge.py`, then `acocclusion.py`. Checked in renders with
  the ailerons held over each way, from above and below, and by `check_aces`; not in the game. The hit boxes are as they
  were.
- **28 December: the ailerons' paint lies straight at their leading edges' steps.** In the game the left aileron
  showed a cluster of dashes on its top by the tip and a dash at the hinge's inboard end. FlightGear's model gives the
  two corners of each aileron where its leading edge steps, 2.39 m and 4.18 m out, a second, stray texture coordinate,
  4 cm and 17 cm along the span from the right one, and fourteen triangles wore it (six of the left aileron's, eight
  of the right's, of up to 215 cm2), so their paint was sheared or drawn out: on the left's top by the tip, two texels
  of the sheet over a wedge 19 cm long. `ailerons.py` now gives each of those corners the coordinate that the rest of
  its surface agrees with, before `achinge.py` rounds the edge. The normal map was made through the stray
  coordinates, so it had the ribs askew and rows of dashes where those triangles now lie: `ailerons.py` makes it
  smooth in those eight patches (five needed it), and writes `texture_norm.jpg` once. Rebuilt from the model as it
  was before the rounds (`git checkout b47d019c -- <folder>`), then `ailerons.py`, `achinge.py`, `acocclusion.py`.
  Checked in renders at both steps of both ailerons, from above and below. Not done: the `serenissima` skin has a
  faint paler streak under the right aileron's inboard step, painted through the old coordinates, which is left.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py ansaldo-sva5`, as rebuild.sh ends now: 41,004 triangles to 39,218 in all
its parts, the airframe's 17,832 to 16,158. Triangles are only taken out, those that each part hides itself; no corner
is moved. Looked at in 582 pictures before and after: none of 402 million pixels differs; from 49 places of the seat
and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to change
anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 7 triangles: 41,004 to 39,225, where the thinning before left 39,218. Thinned from the OBJs of 462087e0.
Looked at old against new from 1,954 places round all that went, 0.5 to 4 m off: no pixels of 1,753 million differ in
all the 2,536 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January 2027: the skin as a built thing.** `relief.py` is new, on `acskinbake.py` with the Albatros's tools, and
runs last in `rebuild.sh`; the old one's steps for the cowl, the cockpit and the airscrew are in it unchanged. It draws
`texture_norm.jpg` and `texture_spec.png` from where each texel lies on the model, shades both skins once, and both
liveries now wear the same two maps.

- **The plywood's joints meet at the spine.** `plywood.py` rules its joints down columns of the sheet, 300 texels
  apart, and the two sides' charts lie 111 texels out of step, so the right side's joints stood 0.255 m behind the
  left's and could not meet over the deck. They are taken out of the colour of both skins, and a joint is drawn round
  the fuselage at each of eleven stations along it, 0.688 m apart, where the left side's were; with a row of tacks
  either side, a row at the frame midway, and a row along the lower longeron (the Vigna di Valle machine's rows:
  looked at, nothing copied). The plywood is flat between its joints and has no grain in its relief: the deck's
  highlight is one clean streak, where it was wool. `plywood.py` itself is as it was: it paints the wood, the grain
  and the aluminium well, and only its joints were in the wrong place.
- **Not drawn: the tacks along the upper longeron.** The side's upper edge is not a line on this model, and a row
  that followed it wandered up round the cockpit and across the rear. Nor are there tacks on the deck and the belly,
  whose texels the side's picture sees edge on.
- **Ribs where the model has them.** The trailing edges are scalloped, so each rib is at a scallop's point: 0.215 m
  apart, and every other one on the ailerons. The old ridges stood 0.30 m apart and met few of them. The sag is
  0.0139 of a bay. Fin and rudder have their ribs as lines, a quarter as deep.
- **Hinges are open** at the ailerons, the elevator and the rudder, each a groove with the cloth taut beside it.
- **Finishes.** `texture.mat` goes from roughness 1.19 to 1, as the maps are made for, and keeps Jay's specularity
  3.08; it is out of `acsaved.py`'s list, as the script sets it. `texture-serenissima.mat` had roughness 1.5 and
  specularity 3.25 and the old map found by its name: it now names `texture_spec` and has the plain skin's values.
  `texture-serenissima_spec.png` is no longer read; it is left in place.
- **The metal.** `cowl` and `louvre` are bare aluminium, flagged: their derived maps reflect 0.20 with an exponent of
  58, right for bare sheet, and are left. `exhaust` is burnt steel, brown-black: its flag is gone and its map reflects
  0.04, as the Breguet 14's. `texture` is mixed: the aluminium under the nose is 0.7% of its texels (44,000), bare,
  and reflects 0.2 in the map without the flag.
- Checked: a second run changes no file; 4.6 GB at the peak, 23 s; the normals lean away from every rib (wrong on
  0 to 0.6% of texels, clear of the rims); hue of both skins moves 0.4 degrees in the mean. Seen in `viewModel` in 29
  pictures of both liveries, beside the Albatros D.Va. Not run: the whole of `rebuild.sh`. Not seen in the game.
- Left: a kink 2 cm long in the left aileron's hinge line by the tip, where `ailerons.py` mended the coordinates.
