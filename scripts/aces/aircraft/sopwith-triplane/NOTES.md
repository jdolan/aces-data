# sopwith-triplane: mgg8's model, 27 December 2026

**State.** The aircraft is mgg8's "Sopwith Triplane" (Sketchfab, CC0), in place of the X-Plane model, whose hairline
cracks and seams two passes of welding did not end (Jay, 27 December). It wears the model's own paint: PC10 over clear
linen, a bare cowl, spruce struts, black undercarriage, the serial N5912. The gun is the Camel's Vickers, with a ring
sight; the instruments and controls are the X-Plane model's, as in the Pup and the Dolphin. The liveries keep their
names: the Black Flight's five and `dixie`.

**Triangles: 167,129**, thinned (29 December, below), under Jay's 250,000. 135,286 are drawn for every Triplane in
view; 31,843 are the instruments, drawn for the pilot's own aircraft alone. Before the thinning it was 245,941:
205,678 and 40,263. The model converts to 181,599. The Camel's Vickers is 24,263 as it comes (the model's own gun
was 1,464); its slotted jacket alone is 18,432, every face twice, and both sides show through the slots (looked at
from twelve directions).

**Rebuild** (from the checkout's root, about five minutes, and then about 27 of the GPU for the thinning):
`ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/sopwith-triplane/convert.sh`
Its order: mgg8 -> acwheels, acround -> acsurfaces build -> acdetail classes, build -> acsurfaces mats -> finishes.py ->
acbreak -> acborrow -> sights.py -> acfittings -> acweld -> acmend ->
acocclusion -> acthin.
- Always the whole conversion. `finishes.py` comes before `acbreak.py`, so that a strut or a wire is one piece when it is
  laid. `acborrow.py` sets the gun by the muzzle in `aircraft.json` and cannot move it on a second run. `acfittings.py`
  leaves a cockpit that has the instruments as it is.
- The instruments come from `src/aces/aircraft/sopwith-triplane/cockpit.obj`: 40,263 triangles of the old model's
  86,102, its twins gone and then all but the throttle collapsed by Blender within 0.25 mm. `cockpit.py OLD.obj`
  writes it from the X-Plane model as it shipped before any triangle was taken from it (`git show
  839cb610^:target/aces/models/aircraft/sopwith-triplane/sopwith-triplane.obj`). Run it again when a pilot's eye or a
  fitting in `acfittings.py` moves, or a material of the instruments stops being alpha tested: it drops the twin of
  a two-sided sheet that is turned from every pilot. Then convert the Triplane, the Pup and the Dolphin again.
- The instruments' materials and textures (`board cockpit dash gauges sight sightglass_glass`) are not made by any
  step: they are the X-Plane model's, with the values Jay saved. `board.jpg`'s dials were drawn by that model's
  `fittings.py`, which is in the history (`git show 9b4c8b16:scripts/aces/aircraft/sopwith-triplane/fittings.py`).

**What the conversion does to the model** (`spec.py`, `finishes.py`, `sights.py`):
- Levels it by 16.96 degrees. Cuts the six ailerons from the wings where the paint draws each hinge and inner end
  (`CUTS`, with the pitch as a fourth value, which `mgg8.py` takes for this aircraft).
- The nose's sheet metal is painted on the fuselage's fabric skin: `finishes.py` moves it to `cowl` and cuts the
  fuselage's faces along the paint's edge (`cut()`), or the long triangles that straddle it leave a saw-tooth.
- The lower wing's centre section passes through the fuselage above the cockpit's floor board, so the pilot looked
  down on fabric and rib tapes: `floor()` raises the board to 0.30 m below the centre line and widens it.
- The model's own rudder bar lies ahead of the cockpit's front wall, where nobody can see it; the X-Plane one is set
  inside (`acfittings.py`'s `at`), and the stick stands on the raised floor.
- `acborrow.py` puts the Vickers' jacket 0.0295 above the muzzle that `aircraft.json` gives. `[2.436, 0, 0.466]` sets
  it on the model's own gun line, its breech ahead of the windscreen as the model's own gun's was: higher, or
  farther aft, its loading lever goes through the coaming.
- `sights.py`: the ring is at the eye's height, 0.624. The Camel's gun brings no sight to replace, so the ring's faces
  go with the jacket's (`acsights.ring_sight`'s `like`).

**Checked** (27 December): the conversion twice from nothing, once by `convert.sh`; `checkcredits.py`; `check_aces`,
235 checks, with this checkout as `ACES_DATA`. Offline pictures only (`~/Coding/aces-sources/tools/triplane/look.py`):
each livery's name, cowl and fin, the cockpit from the eye, the sight, the gun, the nose's metal edge. The instruments
from six eye positions beside the full 86,102: a few dozen pixels in 490,000 differ from the pilot's seat. After
the collapse: each group from the eye at 0.2 mm a pixel beside the uncollapsed one, and the conversion's OBJs beside
the commit before, where every face that is not the instruments' is as it was.

**Not tried:** the game itself (no windowed client was allowed), so the materials' shine, the worn skins and the
under surfaces are as the scripts made them, unjudged; a second look at the six ailerons turning; the Flight agent's
proof that it flies to its figures with the new wheels, skid, track and airscrew.

**Tried, and no good:**
- The instruments thinned by `acthin.py` (42,076 faces): a notch at one end of the board and a stub under it, faces
  gone from the throttle's handle and the trim wheel's rim, seen from the pilot's seat.
- Welding the instruments' points that all but touch (0.3 mm): the figures on the throttle's quadrant went to dots.
- Dropping the Vickers jacket's inner faces: its slots show them.
- Blender's collapse of the Vickers: 24,263 to 19,800 within 0.25 mm, 18,400 within 0.5 and 16,700 within 1. The slots
  are holes, whose rims the collapse holds, so there is little to take; and the gun is the Camel's, which would have to
  be collapsed there. Left as it is.
- Blender's collapse of the throttle, at 0.25 and 0.5 mm: the quadrant's figures fade or smear and its ball knob
  goes lumpy (Jay saw the same in the pictures, 27 December). The rest of the instruments show nothing at 0.25 mm in
  pictures at twice the game's sharpness; at 0.5 mm the board loses the strip along its top edge.

**Outside the repository:** the source model `~/Coding/aces-sources/sopwith-triplane/sopwith_triplane.glb`; the X-Plane
archive, which only `cockpit.py`'s `OLD.obj` still comes from, by way of the history.

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py sopwith-triplane` welds them, by its row in `WELDS`: 1,604 vertexes in the airframe, with 60 drawn onto an edge, and 492 in the tail; none moved more than 0.97 mm, and those are at the cowl's front lip;
  no triangle is added. It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (21 of 160 places showed it before, about 5 m of seam, and none of 160 after); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
- **29 December: mended, as the Dolphin and the Pup were (Jay found theirs in the viewer; `../../acmend.py --report`
  then found the same kinds of loose end on every one of mgg8's models).** `../../acmend.py sopwith-triplane` ties
  down, by its row in `MENDS` (legs of `enamel`, wires of `gunsteel` and `cowl` no thicker than 8 mm: the Vickers'
  barrel is of the same steel), what the source leaves hanging in the air; 273 points move, in the airframe and the
  tail, and no triangle is added.
  - The undercarriage's front legs ended in blocks 43 mm under the nose: each goes up and inboard by 52 mm, with
    its block, its plate and the bracing wire made fast there (78 points a side).
  - The elevator's cables: their front ends hung 27 mm outside the fuselage's lower sides, and are led into it;
    their rear ends stopped 5 mm short of the horns, and are made fast. The rudder's cables came 149 mm out of the
    fuselage's end and ended in the air beside the rudder, with no horn to go to: cut back into the fuselage.
  - The tailplane's four bracing wires stopped 25 and 31 mm short of it: carried on. The lower pair came 28 mm out
    of the far side of the skid's post: cut back into it.
  - It runs after `acweld.py` and before `acocclusion.py`, which bakes the changed places afresh, and the thinning.
    Checked offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's
    light), each kind of place before and after. Not seen in the game.
- **29 December: thinned, from the mended models.** `tools/aircraftfu/convert/acthin.py sopwith-triplane`, every part: 245,941
  triangles to 167,129 (the airframe 165,655 to 108,057, of which 28,629 were in front from no direction about the
  aircraft nor from the pilot's eye; the tail 10,391 to 6,275; the wings 18,310 and 18,297 to 13,855 and 13,787).
  No part is dropped and no hinge is closed; each vertex keeps the occlusion that was baked for it.
  - **It took three runs, for the wires.** The cabane's four wires and the tail's four have the cowl's material,
    which `acweld.py` welds, so the thinning read them as skin. A wire is six-sided and 2 mm a side, which is the
    width of the seam that the thinning closes once the unseen have gone, and a wire's end is open by then: its
    cap, inside the wing or the fuselage, is unseen. The first run joined two corners of each end's ring, and each
    wire lost a side and half a face along its whole length (954f9a2a: two corners that an edge joins stay apart).
    The second joined the rings of two wires that are made fast at one place, at the top of each front cabane strut
    and at the fin's top and the skid's post: corners moved up to 1.3 mm, and every long triangle that ends in one
    turned by up to 30 degrees. Either way a line of sky a pixel wide ran down the wire from close by (6,447 pixels
    from the seat the first time, 325 the second). `acthin.py` now leaves a wire that has a skin's material out of
    its joining and its seating (efffde2e, `wires()`), and all eight stand corner for corner as they were read
    (`aces-sources/tools/thin/try/rodsafter.py`). The figures below are the third run's.
  - Checked by `aces-sources/tools/thin/check.py` against the mended models: of 396 million pixels in 573 pictures
    (the whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over
    each way) 16,012 differ, 181 of them in patches; 2,410 show sky where none was, 1 of them through the skin. The
    worst are 21 pixels at the tailplane from one whole view, and 14 and 12 at the end of a dark slot in the cowl's
    front ring, from two eyes ahead of the nose.
  - Checked from the seat by `aces-sources/tools/thin/seat.py`: the eye at rest and 48 other places within 20 cm of
    it, six ways each at 107 pixels a degree, with the control surfaces at rest and hard over: 77 pixels of sky in
    one of 4,050 pictures, none in patches and none from where the eye rests. The 77 are one line a pixel high
    along the tailplane's rear edge, 3.1 m off, seen with the elevator hard over from a head 12 cm low and 17 cm
    to the left: the tailplane's top lies 0.07 mm lower there, where a corner was merged, within the 0.2 mm.
  - The crack survey (`aces-sources/tools/seams`) finds 27.2 m of crack before and 32.1 m after, and sky through none
    of it before and through about 1.4 m after, at 7 of 160 places: 5 in the cowl's metal (2 on the right side
    panel behind the engine, 3 at the lower rim of the front ring) and 1 on each wing. The rise is rims: a sheet whose inner wall went ends in an open edge, and the survey
    counts those, from 6 cm off, where nobody's eye is. Each of the 7 was drawn with the models before and after
    (`aces-sources/tools/mend/cracksheet.py`): the same picture, but for a hairline inside the cowl that the model
    before has and this one has not.
  - The mended ends (the cabane wires' tops, the tail wires at the fin, the undercarriage's front legs, the
    elevator's cables at their horns) were drawn before and after: the same.
  - Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`. A thinned OBJ is marked and is not thinned again: to change
    anything earlier, bring back the OBJs from d0c6b4f0, mended and not thinned.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 4,506 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 167,129 to 171,635. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 43 pixels of new sky through the skin in 5,165 pictures; from the
  seat, 77 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

## 1 January 2027: relief and shine from the structure (Jay: the flat normal maps are why the fleet looks bland)

- `relief.py`, on `../sopwith.py` (which the Pup shares) and `acstructure.py`, draws the normal and specular maps of
  `wings`, `tail` and `fuselage` from where the members lie, and shades their pictures lightly. It is the last step
  of `convert.sh`, on the models as they ship; by itself it takes a minute. Run again it changes nothing: a shaded
  picture says so in its JPEG comment. The whole conversion was not run for it: the pictures it shaded are the
  committed ones. `surfaces/sopwith-triplane.py`'s RIB_LIMIT and ROUGHNESS 2 still make the maps and .mat files
  that `relief.py` then writes over, at roughness 1 and specularity 4.
- **Wings.** The source paints a square grid, a line every 0.29 m from 0.431 m out and two along the span. The
  museum aircraft have twice as many ribs (N5912, N6290), so the thin lines are taken out of the picture (a median,
  island by island) and a rib stands every 0.145 m, with its tape; the spars are where the paint's spanwise lines
  were, 0.16 and 0.62 of the chord, and show with the ribs as faint shadows under the clear linen. The sag is
  0.0012 m, five times over: the Pup's 0.0021 read as corrugated iron from straight above. The knots are drawn
  every 7.5 cm and two texels across, as the skin has only 198 texels a metre.
- **Tail.** Ribs every 0.20 m from 0.118 m, where the paint drew them; the fin's and rudder's at the paint's four
  lines. The rudder reaches below the tailplane, so fin and rudder are what stands within 0.25 m of the centre line.
- **Fuselage.** The painted uprights, every 0.3807 m, and the decking's six painted stringers stay, and the relief
  stands on them. **The square grid that the source paints on each side ahead of 0.36 m is taken out**, in every
  livery: nothing under a Triplane's cloth is like it. Its lines are five texels wide, so the median is 21 across,
  taken only where it is a little paler than the picture: the names' white letters keep their serifs. New: the
  lacing along each side at three quarters of its height and down the upright behind the cockpit, 1.4 times life
  size; castor oil low on the sides; hands at the cockpit.
- **The sides are taut and smooth (Jay, the same day, beside a photograph of a Camel in flight: painted sides show no
  frame).** The plan's `taut` keeps the sides' sag at one and a half times life's, and draws no upright, no tape and
  no band in the gloss or the shade there; the source's painted upright lines are taken out of the sides with the
  grid, in every livery. The belly and the decking keep theirs. A side is also duller than the rest (0.55 of the
  reflectance, 0.6 of the gloss, in `../sopwith.py` for the Pup too): flat, it mirrored the sun all at once and
  turned milky. At "70 -40 0.8" the Triplane's side is still pale in the sun, as it was before this work
  (before-04): after-13 and after-14.
- **The roundel stood out as if embossed**, in the first try: its rings are charts of their own, lying over the
  side, and the blur of the side's sag brought nought in at every chart's edge. `seamless` in the plan carries the
  charts past their edges first. The Pup's plan does not set it, so that its maps stay as they were committed: it
  has the same fault, at its fuselage roundel, and wants the same key.
- **Shine**, by the paint's colour: PC10 about exponent 26, enamel 75, clear dope 95, in clouds; tapes and crests
  1.65 times, hollows 0.55. **The Black Flight's fins** are black paint where the plain machine's is PC10: those five
  tails, which are one picture, wear `tail-black-death_spec`, and share `tail_norm`. The liveries' fuselages share
  `fuselage_spec`: only a name and a serial differ.
- `disc` (the wheel covers: spokes under doped linen, specularity 3) and `propeller` (varnish about 325, dulled at
  the edges, the tips and where it is swung; specularity 4) are `../sopwith.py`'s, as the Pup's. A Black Flight
  machine's covers and cowl are `black`, which is untouched, as `cowl` is.
- **Materials:** `cowl` is bare aluminium and has `surface "metal"` already. `fuselage` holds no metal since
  `finishes.py` moved the nose's panels to `cowl`; `fittings` is the cockpit's wood and leather. Nothing of this
  aircraft's own mixes bare metal with anything, and nothing new gains the flag.
- Pictures: `aces-sources/pictures/relief/sopwith-triplane/` (before-NN and after-NN: the same ten views, and two
  closer ones after).
- **Not good yet:** an aileron's hinge line is a groove three texels wide, and from a metre off it is jagged, with
  blots where it meets the tip; under the wings it crosses the roundels as a dark line. Scuffs show pale on the
  black fins. From behind, the upper wing reads by its tapes more than by its sag. The lacing is larger than life.

### Hinge lines (1 January, later)

`sopwith.hinges` drew a joint from the edge texels near the other part, and this model's wings are unwrapped into
stair-stepped charts, with a fan of charts a few texels each at every tip: the line came out jagged, and ended in a
blot. It now fits straight lines to each part's edge texels (`joint_lines`), keeps the ones that have the other
part's lip across the gap, and draws each by a texel's distance from the line on the model: three texels wide, a
texel soft, and not on a chart of under 200 texels. Under a wing the line is under half as dark, and half that again
across a roundel. The model has the gap itself, so nothing is closed. What is left: a speck where the lower wing's
hinge meets its tip, and the dark double line beside the hinge from above is the shadow of the flying wires.
