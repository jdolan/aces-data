# sopwith-pup: where its polishing stands, 25 December 2026
**The seat (25 Dec, Jay):** a ring sight in place of the bare post, which floated 17 mm above the jacket, and the
windscreen's top corners rounded (`sights.py`, after acborrow.py, on `acsights.py`); the cowl pitted, scratched and
scuffed (`finishes.py`, `acrelief.worn`), made for his saved roughness of 1.4.
**State:** polish-sopwith-pup, last pass of 25 Dec (see git log for this folder). It wears the Shuttleworth Collection's 9917:
chocolate PC10 above, clear linen sides, bare aluminium cowl and nose panels, spruce struts, black undercarriage, plywood
behind the cockpit. Clearly better than it was; not yet the N.28's standard (see Left to do).

**Rebuild** (from a clean checkout, about four minutes):
`ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 scripts/aces/tools/heavy.sh bash scripts/aces/aircraft/sopwith-pup/convert.sh`
Its order: mgg8 -> pc10.py (mine: repaints the clean skins) -> acwheels, acround, acbreak -> acsurfaces build -> acdetail
-> acsurfaces mats -> finishes.py (mine: moves faces to their own and shared materials) -> acocclusion.
Always the whole conversion: finishes.py finds nothing on OBJs it has already moved, and pc10.py must come before
acsurfaces. A second conversion to prove the first was never run by me. Textures re-encode by a few bytes each time.

**Left to do, worst first** (25 Dec, after the last pass; everything else on the old list is fixed and was seen fixed):
1. A few pale triangles on the nose's side panel, low, just behind the cowl (wip/j-02.jpg, about x 3400 y 1200-1500 of
   3840): fuselage-skin faces whose texel is not grey enough for `lay_fuselage`. Cure: take them by place, as the top is.
2. The dials are the converter's plain clock faces, 64 texels each: readable, not a Pup's instruments. Cure: paint the
   dials sheet in finishes.py (the Pfalz and Gotha sessions drew theirs by script).
3. The Vickers' breech is plain gun steel with no detail of its own; the pilot sees it through the windscreen.
4. Dropped: the audit's "5 rods show no grain" are the four black undercarriage legs (black by the photographs) and one
   cockpit rod; its "1 grain across" is a cockpit fitting on the fittings skin, under the coaming.
5. Dropped for now, Jay's to ask for: a second livery (none exists; the default wears 9917).
6. Not done: a rebuild to prove the last one, and a blind look at this state.

**How the cockpit was looked at:** the viewer cannot look down, so `board.py`-style: an orthographic, unlit render of the
faces that face the pilot between x 1.0 and 1.6 (see ../POLISHING.md, Cockpit and crew). The dials sat 2 cm BEHIND the board.

**Tried, and no good:** aeg `lay_tile`/wrap on struts with the shared spruce (squeezes the grain twentyfold: use
`lay_wood`); shared casting on the crankcase (reads as fur: gunsteel); aeg.propeller's relief and shine on this
propeller of 113 charts (white flecks: flat normal, low shine); a brown as light as the source's olive (reads tan).

**Decisions that must survive:** PC10 is chocolate brown, by shuttleworth-9917-a/-b/-c.jpg (Aircraft told Jay he may
have the olive back: then drop pc10.py's repaint, keep its fading of the tapes). RIB_LIMIT 3: the photographs show fine
lines, no standing ribs, and at 10 each rib still shaded as a broad dark band. Undercarriage legs black; wheel covers dark dope; cowl bare brushed aluminium, never mirror.
Wheel radius 0.35525 in aircraft.json is what acwheels.py measures now, and is right (Aircraft).

**Outside the repository:** the source model `~/Coding/aces-sources/sopwith-pup/sopwith_pup.glb`; photographs (looked
at only) `~/Coding/aces-sources/photos/sopwith-pup/` with sources.md; pictures `~/Coding/aces-sources/pictures/sopwith-pup-53f4dd36/`
(before), `-f0bba47a/` (round two) and `plans/aircraft-polish/pictures/sopwith-pup/wip/`.
- **Guns (Jay, 25 December: the old ones were bad):** its Vickers is the Sopwith Camel's (muzzle 2.46, 0.67), which also took the rod that stood through the windscreen; the sight post is 5 cm higher for the thicker jacket. `acborrow.py` does it, in convert.sh; the donor's
  materials are worn as they are, so a change to their textures shows here too.

## 26 December

- Jay: the Pup had clock faces and no controls. It now has the Triplane's panel, stick, rudder bar, throttle
  quadrant and trim wheel (`scripts/aces/acfittings.py`, the last step of convert.sh before the occlusion).

## 27 December: converted again, 230,927 triangles (was 276,766)

- The whole conversion, for the instruments' file as `sopwith-triplane/cockpit.py` now writes it: 40,263 triangles
  where the Pup carried 86,102, the twins of its two-sided sheets gone and the rest collapsed within 0.25 mm, but the
  throttle (see sopwith-triplane/NOTES.md). Every other face of every OBJ is where it was, value for value (checked
  against the commit before). `acsurfaces.json` lost its entry for `jacket`, a material that went with the old gun.
- **The panel is shaded now.** Its baked occlusion was 1.0, by accident: a vertex that a face and its twin shared
  had no way to face, and the bake left it lit. With the twins gone the instruments bake as the cockpit about them
  does, 0.44 to 0.50 of the ambient light, as the fleet's do (the Camel's 0.35, the S.E.5a's 0.56). Not seen in the
  game. If Jay finds it too dark, keep the instruments out of the bake; do not put the twins back.

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py sopwith-pup` welds them, by its row in `WELDS`: 1,734 vertexes in the airframe, with 186 drawn onto an edge, and 492 in the tail; none moved more than 0.97 mm, and those are at the cowl's front lip;
  no triangle is added. Its `wings` in the airframe are the centre section's three sheets. It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (52 of 160 places showed it before, about 9.4 m of seam, and 13 of 147 after, about 1 m: the cowl's own panels (0.3 m) and the cowl-painted pieces at the wings (0.6 m), which a weld of 1 mm does not take); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
- **29 December: mended (Jay, in the viewer: the undercarriage did not touch the fuselage, the wing's wires came out
  under the lower wing and ended in the air, and the elevator's and rudder's cables ended in the air outside the
  fuselage).** All of it is in mgg8's model: the .glb, laid on ours, is 0.05 mm from it, and the pictures of the model
  before any thinning (5351c8b7) are the same. `../../acmend.py sopwith-pup` mends it, by its row in `MENDS` (legs of
  `enamel`, wires of `casting`): 354 points moved, in the airframe, the tail and both wings, and no triangle added.
  - The undercarriage's rear legs ended in blocks that hung under the lower wing, 106 mm short of it along the leg:
    each goes up and inboard by 74 mm, with its block, its plate and the bracing wire made fast there (78 points a
    side), 3 cm into the wing. The front legs' blocks lie on the cowl's lower rim, as modelled, and stay.
  - The four flying wires that came out 157 and 169 mm below the lower wing are cut back into it.
  - The elevator's cables, whose front ends hung 63 mm outside the fuselage, are led into it; the rudder's, which came
    106 mm out of the fuselage's end, are cut back into it. The elevator's cables end at the small horns on the
    elevator, as modelled.
  - The cabane's wires: four ends that stopped 19 and 20 mm under the upper wing and two that stopped 57 mm short of
    the cabane's strut are carried on into them.
  - Then `acocclusion.py`, which bakes the changed places afresh, and the thinning below, a third time. Checked
    offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's light):
    the undercarriage and the wing from below, and the tail, before and after. Not seen in the game.
  - Left as modelled: each of the tail's cables is cut lengthwise between the airframe's file and the tail's, by the
    tail's break, so a torn-off tail takes half of each cable with it.
- **29 December: the cowl's edges straightened (the Orchestrator, in its frames from the seat: the edge between the
  orange decking and the grey cowl was a sawtooth).** `finishes.py` gives a face of the fuselage's skin to the cowl's
  aluminium or to the plywood decking whole, by its middle. A ring of faces 22 mm wide, at x = 1.49 to 1.51, lies
  between the decking and the panels ahead of it, each of its quads cut corner to corner: one triangle's middle fell
  behind 1.50 and the other's ahead, so the ring was orange and grey by turns, all round the top. On the fuselage's
  sides, at x = 1.9 to 2.16, a panel's shaded line runs through a row of faces, which `finishes.py` does not take for
  metal: slivers of the source's paint in the aluminium. `mend.py`, this aircraft's own, gives the cowl each face that
  has the cowl on two of its sides and is of the decking's ring, or of the canvas and painted grey over most of
  itself, laid on the aluminium as `finishes.py` lays it: 60 faces of the thinned airframe (30 of the decking, 30 of
  the canvas; 65 of the model before its thinning), 221 cm2. No point moves and no face is added; every vertex, its
  shade and every face's corners were compared with the file before. A canvas face that is painted khaki stays: the
  first try took one, a wedge of aluminium on the linen.
  - The shipped airframe was mended after its thinning, since nothing that is seen or hidden changes. `convert.sh`
    runs `mend.py` before the bake and the thinning, which may then take a few corners of the ring's forward edge.
  - **Later on 29 December: the side panels' upper rear corners.** `../../acteeth.py`'s survey of the fleet (run
    by itself, it lists the edges between two materials that go in steps) left one thing here that is in the open:
    at the upper rear corner of each side panel, (1.86, 0.48, ±0.36) in the OBJ's axes, one face of the canvas
    stood 2 cm up into the aluminium, a pale tooth in the grey. It is painted as canvas, so the rule above kept
    it. `mend.py` takes those two by their place (`CORNER`), under a mark of its own: 2 faces, 4 cm2, laid on the
    aluminium. Drawn square from each side before and after (`aces-sources/tools/mend/side.py`); not seen in the
    game. What the survey still lists for the Pup, 8 steps and 16 cm, is under the nose at the keel (x 2.12,
    y -0.27 to -0.20), and is left.
  - Left: the rear edge of the side panels against the linen is the source's own paint, stepped by its texels.
  - Checked offline, by the processor's pictures (`aces-sources/tools/mend/look.py`): the decking's edge from above
    and both sides, before and after. Not seen in the game.
- **29 December: the aircraft is thinned whole.** It had 230,927 triangles all-in. `tools/aircraftfu/convert/acthin.py sopwith-pup` takes
  out what nobody can see and the corners that a flat area does not need, of every part: it has 158,000. The airframe
  went from 149,865 to 102,026 (25,139 of them unseen), the tail from 11,709 to 7,009, the wings from 20,523 each to
  13,812 and 13,804, the rudder from 1,904 to 1,034, the elevator from 3,784 to 2,428 and the wheels from 6,080 to
  5,150. No lip is laid at a hinge, so no hinge is closed, and no part is dropped. No skin is named for it beyond its
  `WELDS` row's (`fuselage`, `wings`, `cowl`, `deck`): no sheet material has inner faces to speak of (`wings` has 1%
  twins). Every part's surface stays within 0.20 mm of where it was read.
  - Checked by `aces-sources/tools/thin/check.py` against the models before: of 435 million pixels in 630 pictures (the
    whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
    18,926 differ, 324 of them in patches; 3,613 show sky where none was, 31 of them through the skin. The crack survey
    (`aces-sources/tools/seams`) finds 11.1 m of crack before and 14.3 m after, and sky through 1.0 m of it before and
    1.0 m after, at eleven places for thirteen. The crack survey's rise is not sky that anyone sees: a sheet whose inner wall went now ends in an open
    rim, and the survey counts rims. Each place where it finds sky after was drawn with the models before and after
    (`cracklook.py`): it is main's own, the same picture on both, or it is seen from an eye inside the airframe, under
    the cockpit's rim or inside the cowl. One, a fitting at the cockpit's left rim, about (1.22, 0.55, 0.27), was drawn
    from 81 eyes above it as well (`aces-sources/tools/thin/fan.py`): the same before and after from each. The corners
    that its upper wings share with the centre section and with their ailerons stay where main has them: an earlier run
    flattened each part alone, and the sky showed in dots along those joins. The patches are one sliver of shade at the
    tail, about (-2.51, 0.43, -0.006), with no sky. Main's own sky places stay: the cowl's rim and the outer end of an
    aileron. Left as modelled, and still to weld: the cowl's seam, and the join of the upper wing and the centre
    section, 0.1 to 0.2 mm open at the rear. At the third thinning the eleven places were drawn with the mended models,
    with main's and with these (`aces-sources/tools/mend/cracksheet.py`): the same picture on all three, but at the left
    upper aileron's outer end, about (1.47, 1.32, 3.90), where both thinnings show a dotted hairline, under 0.2 mm,
    that the model before does not. The mended places were drawn again, mended and thinned beside mended alone
    (`aces-sources/tools/mend/sheet.sh`): the legs, the wing from below and the tail's cables are as the mends left
    them. Not in the game.
  - **Thinned three times: for the seat, then mended.** The first thinning (in main for some hours) had 153,735 triangles:
    it shut hairlines in the pictures from the pilot's eye, as it does in those from outside, and took 4,631 more
    triangles of the airframe as unseen. Some of them a head that leans in the cockpit sees through an opening: they
    showed as patches of sky, the largest about (1.69, 0.69, -0.06). `acthin.py` shuts no hairline from an eye now, and
    looks from where the eye rests and from some 4,000 places in open air within 20 cm of it (20 of the 26 corners of
    that box are in open air here). Only the airframe differed from the first thinning: the other eleven parts came out
    the same, byte for byte. That second thinning had 158,344. The third is of the mended models (b74fbcb4), and its
    figures are those given here.
  - Checked from the seat by `aces-sources/tools/thin/seat.py` against the models before: from where the eye rests and
    from 48 places in open air about it, 4,050 pictures of 16 million pixels at the scale of the zoom. 7,314 pixels show
    sky where none was near, none of them in a patch (the second thinning: 7,674, 108 of them in one sliver at the
    cockpit's right rim). They are single pixels and lines one pixel wide: in the twelve worst
    pictures, along seams that main has open, the join of the upper wing and the centre section, about
    (1.66, 1.16, +-0.19), and the rudder's hinge line. They fall on other pixels whenever a corner moves within the
    0.20 mm, and 15,564 such pixels of the pictures before are gone by the same count. From where the eye rests: 95,
    none in a patch, and 162 gone. The first thinning showed 10,919, 2,701 of them in patches, and 131 from where the
    eye rests, 11 in patches. Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`: about 38 minutes of the GPU. A thinned OBJ is marked and is not
    thinned again: to change anything earlier, bring back the OBJs from b74fbcb4, the mended models before the thinning.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 3,864 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 158,000 to 161,864. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 133 pixels of new sky through the skin in 5,473 pictures; from
  the seat, 7,314 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

## 1 January 2027: relief and shine from the structure (Jay: the flat normal maps are why it looked bland)

- `relief.py`, on `../sopwith.py` and `acstructure.py`, draws the normal and specular maps of `wings`, `tail` and
  `fuselage` from where the members lie, and shades their pictures lightly. It is in `convert.sh` after
  `finishes.py`; by itself it takes 40 seconds. Run again it changes nothing: a shaded picture says so in its JPEG
  comment. The whole conversion was not run for it: the pictures it shaded are the committed ones.
- **This ends "RIB_LIMIT 3" above.** The old maps were the paint's mottle raised as relief, with the ribs limited to
  3 degrees, and Jay had turned `wings` up to roughness 5.73 to see anything: a weave. Now the materials are at
  roughness 1 and the maps hold the structure, with the cloth's sag five times as deep as life, as the S.E.5a's and
  the others' are: the wings' slopes average 7 degrees, 18 at the 95th percentile. `wings` is out of `acsaved.py`.
  `surfaces/sopwith-pup.py`'s RIB_LIMIT still makes the maps that `relief.py` then writes over.
- The source paints a square grid on the wings and the tailplane, 0.157 m (0.24 m on the tail) each way, and only
  every other line outboard. Ribs do not run along the span: the thin lines are taken out of both pictures (a
  median, island by island), and the ribs are drawn every 0.157 m to the tips. Under the clear linen the ribs and
  the two spars show as faint shadows, in the picture, since no sun reaches an underside.
- The fuselage keeps its painted uprights, every 0.3775 m, and the relief stands on them. New on it: the lacing
  along each side at three quarters of its height, from the stern to the roundel's middle, and down the seam there,
  with eyelets and cord (shuttleworth-9917-b.jpg, -c.jpg); the decking's stringers; castor oil low on the sides.
- Shine: every one of the three is a dielectric (0.04). Gloss by the paint's colour: PC10 26, enamel 75, clear dope
  95, in clouds; tapes and crests 1.65 times, hollows 0.55; scuffs, boots at the lower wing's roots, hands at the
  cockpit. `specularity 4` on all three.
- Smaller materials, in `relief.py` too: `disc` (the wheel covers: twenty spokes show through, dope's shine in
  place of felt's, specularity 3), `deck` (varnish, exponent about 330, rubbed in patches, specularity 4),
  `propeller` (varnish about 380, dulled at the edges and tips and where it is swung; the boss's plates blued
  steel; its normal map stays flat, as above). `cowl` is untouched: Jay's saved finish.
- **Materials:** `fuselage` holds no metal since `finishes.py` moved the panels to `cowl`; `fittings` is the
  cockpit's wood and leather. Nothing here mixes bare metal with anything, and nothing new gains `surface "metal"`.
- Pictures: `aces-sources/pictures/relief/sopwith-pup/` (before-NN and after-NN, the same eight views).
- **Not good yet:** the lacing is thin at 378 texels a metre, and only reads from close by. The wings' skin is 193
  texels a metre, so a stitch is a texel: tapes and ribs read, knots hardly. The cloth turns over the upper
  longeron in a bright line in low sun. The linen's old speckle of grime (acdetail) is still under the wings.
  The cowl's rim against the linen is the source's own stepped paint, as before.
- **The fuselage's sides are duller (1 January, later):** flat, a side mirrored the sun all at once and turned milky,
  roundel and serial too (seen at "70 -40 0.8"). `../sopwith.py`'s shine() gives a side 0.55 of the reflectance and
  0.6 of the gloss. Only `fuselage_spec.png` changed: made from `fuselage.jpg` as it was before the relief.

### Hinge lines and the roundel (1 January, later, with the Triplane)

The joints of the ailerons, elevator and rudder are drawn by `sopwith.hinges`' straight lines (see the Triplane's
notes), so the wings' and tail's three files each differ from before at the joints alone: the ribs' measures are
untouched. The fuselage's plan gained `seamless=True`: its roundel's rings are charts of their own, and the sag's
blur took them for edges of the cloth, which embossed the white ring.
