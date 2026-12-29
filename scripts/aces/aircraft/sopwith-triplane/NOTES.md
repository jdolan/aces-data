# sopwith-triplane: mgg8's model, 27 December 2026

**State.** The aircraft is mgg8's "Sopwith Triplane" (Sketchfab, CC0), in place of the X-Plane model, whose hairline
cracks and seams two passes of welding did not end (Jay, 27 December). It wears the model's own paint: PC10 over clear
linen, a bare cowl, spruce struts, black undercarriage, the serial N5912. The gun is the Camel's Vickers, with a ring
sight; the instruments and controls are the X-Plane model's, as in the Pup and the Dolphin. The liveries keep their
names: the Black Flight's five and `dixie`.

**Triangles: 245,941**, under Jay's 250,000. 205,678 are drawn for every Triplane in view; 40,263 are the
instruments, drawn for the pilot's own aircraft alone. The model converts to 181,599. The Camel's Vickers is 24,263
(the model's own gun was 1,464); its slotted jacket alone is 18,432, every face twice, and both sides show through the
slots (looked at from twelve directions).

**Rebuild** (from the checkout's root, about five minutes):
`ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/sopwith-triplane/convert.sh`
Its order: mgg8 -> acwheels, acround -> acsurfaces build -> acdetail classes, build -> acsurfaces mats -> finishes.py ->
acbreak -> acborrow -> sights.py -> acfittings -> acocclusion.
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
