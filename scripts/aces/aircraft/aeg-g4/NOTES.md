# aeg-g4: where its polishing stands, 25 December 2026

**State:** polish-aeg 1483a84a, merged to main. A blue-black night bomber with a sheen, thin crisp rib tapes, clean
open-ended crosses, black struts and covers, ivory radiators, orange propellers; the Orchestrator called it finished.

**Rebuild** (from a clean aces-data checkout; about ten minutes; a second run changes nothing):
`ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 scripts/aces/tools/heavy.sh bash scripts/aces/aircraft/aeg-g4/convert.sh`
Order inside it: mgg8.py (spec.py) → struts.py → nose.py → night.py → crosses.py → acwheels, acround, acbreak,
acleather → acsurfaces build → acdetail → acsurfaces mats → acweapon → metals.py → darn.py → acocclusion → the
listing's note (notes.txt). Never run nose.py, night.py or crosses.py alone and leave it: each rewrites the clean
skin AND overwrites the shipped, weathered one with it; rebuild fully afterwards. OBJ edits belong in metals.py,
just before acocclusion; any step that writes an OBJ after that drops the baked occlusion. Don't edit convert.sh
while it runs. model.cfg holds only the eye; aircraft.json is not rebuilt.

**Left to do**, worst first:
1. Shade is near black everywhere under the wings (04, 09): the dark finish under the game's light; a livery or the light, not the model.
2. Bombs under the lower wing root are the source's 24 stair-stepped slabs; the survivor carries racks. Cure: model racks, or drop the slabs (spec.py PLACES 'strut' rule finds them).
3. Tail outlines faceted and a crease and ring line on the nose cap: the source's mesh; acround on the tail's edge, or leave.
4. Upper-wing crosses: a dark slit on the aft arm at the aileron's inboard edge (both marking layers have a hole). Tried, 25 Dec, and no good: crosses.py painting the fabric under each arm black (alpha[tone <= BLACK] = 0 instead of < 85) closes the slit but also blackens a strip 0.04 m past each arm's end, and a second run still repaints ~5000 wing texels (a FABRIC threshold at 28 did not help). Next try: limit the fabric to the black's own length, measured before any painting; or add black faces over the hole in metals.py.
6. One grey pinhole on the left fuselage cross's upright; arm ends stair-step a texel; the caps' black is flat.
7. Crankcase is the shared casting's grey; the survivor's is bright aluminium.
8. Rear gun's stalk may end short of the coaming (picture 08 at 1370,585 of 2576): never examined.
9. Aileron horns and both cockpits never checked against a photograph (none shows them); museum pages and Flickr never searched.

**Tried, and no good:** DARK 0.68 in night.py (too dark, hue off; 0.85 with HUE (0.90,0.98,1.12) stands); struts
(33,35,38) (lose their form; 42,44,47 stands); grey-green wheel covers and bare ash skid (both black on the
survivor); cream radiator below (128,122,104) reads khaki; detail PATCHES = 0 does not remove the nose patch (it is
in the clean skin: nose.py); rib strength past RIB_LIMIT changes nothing; a brightness guard for night.py's second
run (use the hue guard); painting only the crosses' end caps (ticks remain: paint the whole arm, any facing).

**Decisions that must survive:** night finish DARK 0.85 and bluer; specularity at least 0.8 on fuselage, wings, tail (SHEEN in
metals.py, since acdetail writes 1); RIB_LIMIT 15; TAPES 0.8 and 2 cm crisp tapes; struts (42,44,47); black wheel
covers and skid; ivory radiators; honey-orange propellers (72,39,15)/(78,43,17), roughness 0.3; no windscreen;
crosses' white open at the arms' ends; fuselage wear 0.45, PATCHES 0. All by the Ottawa survivor's photographs.

**Outside the repository:** the source model under `~/Coding/aces-sources` (ACES_SOURCES; mgg8.py reads the AEG's
originals there); the photographs and
`sources.md` in `~/Coding/aces-sources/photos/aeg-g4/`; python at `~/Coding/quetoo/src/tools/.venv/bin/python3`;
the parts lister `~/Coding/aces-sources/plans/aircraft-polish/pictures/aeg-g4/wip/parts.py`; the crosses'
renderer `scripts/aces/aircraft/aeg-g4/render_crosses.py`. Pictures: `~/Coding/aces-sources/pictures/aeg-g4-1483a84a/`.

# Handover: aeg

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py aeg-g4` welds them, by its row in `WELDS`: 1,364 vertexes in the airframe and 452 in the tail, none moved more than 0.42 mm;
  no triangle is added. `least` is 1.5 m, which takes the tail's sheets (1.74 m) and leaves the crosses on the flanks (0.96 m): they are pieces of their own, proud of the skin. It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (63 of 160 places showed it before, about 13 m of seam, and none of the 25 left to look at after); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
- **29 December: mended, as the Dolphin and the Pup were (Jay found theirs in the viewer; `../../acmend.py --report`
  then found the same kinds of loose end on every one of mgg8's models).** `../../acmend.py aeg-g4` ties down, by its
  row in `MENDS` (legs and wires of `fittings`, the wires no thicker than 8 mm), what the source leaves hanging in the
  air; 46 points move, in both wings' files, which hold the nacelles and their stays, and no triangle is added.
  - The four stay tubes that run from the engines to the fuselage's upper sides stopped 50 and 64 mm short of it:
    their ends are carried on to the skin, the rear pair in two steps.
  - Three bracing wires ended 17 to 19 mm outside the fuselage's lower sides: led into it. One came 22 mm out of
    the far side of a fitting: cut back.
  - Left: the axles, which come 20 mm out of the wheels' hubs as they should, and a few ends that `acmend.py` reads
    as a few millimetres short at one run and on the skin at the next; it lists them at every run.
  - It runs after `acweld.py` and before `acocclusion.py`, which bakes the changed places afresh, and the thinning.
    Checked offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's
    light), each kind of place before and after. Not seen in the game.
- **29 December: thinned.** It had 134,218 triangles all-in (131,594 without the two gunners' guns and posts, which
  `check.py` leaves out). `tools/aircraftfu/convert/acthin.py aeg-g4` takes out what nobody can see and the corners that a flat area
  does not need: it has 105,817 (103,201). The airframe went from 28,086 to 23,453, the wings, which hold the
  nacelles, from 30,572 and 30,764 to 21,816 and 22,007 (3,982 and 3,948 of them unseen), the tail from 11,280 to
  8,835, the ailerons from 2,507 and 2,505 to 1,899 and 1,889, the elevator from 3,332 to 3,044, the rudder from
  2,540 to 2,018, the wheels' three parts from 11,904 to 10,896, the two airscrews from 8,104 to 7,344; the guns
  keep their 588 and the posts have 2,028 of 2,036. No lip is laid at a hinge, so no hinge is closed, and no part is
  dropped. Every part's surface stays within 0.20 mm of where it was read. Thinned from the mended models
  (d0c6b4f0), by acthin at 954f9a2a.
  - Checked by `aces-sources/tools/thin/check.py` against the mended models (852 pictures, the close eyes that stand
    inside the structure left out): of 589 million pixels 4,043 differ, 3 of them in patches; 972 show sky where
    none was, 3 of them through the skin, in one picture from the pilot's eye.
  - From the seat and the bomb sight (`seat.py`: 58 eyes, 5,508 pictures): 4 pixels of sky, none in patches, none
    from where the eye rests.
  - The crack survey (`aces-sources/tools/seams`): 0.2 m of open rim before and 6.0 m after, the rims that the
    unseen faces left; sky through none before and at one place after, under the pilot's coaming at (2.90, 0.42,
    0.46), which reads no length and looks the same in the pictures before and after.
  - The mended ends drawn before and after the thinning (`aces-sources/tools/mend/sheet.sh`: two stay tubes at the
    fuselage, a bracing wire at its lower side): the same.
  - `convert.sh` runs it last, after `acocclusion.py`: about 37 minutes of the GPU. A thinned OBJ is marked and is
    not thinned again. Not seen in the game.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 875 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 105,817 to 106,692. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 21 pixels of new sky through the skin in 6,842 pictures; from the
  seat, 3 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

# Relief, 1 January 2027

`relief.py` runs last in convert.sh and draws the normal and specular maps of `wings`, `tail` and `fuselage` from
where each texel lies on the aircraft (its docstring says what, and from what). It shades each skin once, lightly,
and stamps it in `relief.json`; a second run changes nothing.

- **The sag is half the fighters' (SAG 0.5), not the Gotha's 1.4.** Tried at 1.4, 0.8 and 0.5 from "215 60 0.6": on
  near-black paint the sheen is most of what the eye gets, and a deeper bay cuts it into a bright and a black stripe
  a bay: corrugated iron at 1.4, banded at 0.8. At 0.5 each bay has one soft gradient. The survivor's cloth hardly
  sags at all. The tapes keep the Gotha's step (1.4).
- Ribs are where the paint has its tapes: 0.34 m on the wings and ailerons, 0.249 m on the tailplane and elevators,
  0.27 m across the rudder and fin. RIB_LIMIT and TAPES above are the paint's, and stand.
- The fuselage is cloth, taut and smooth, with no frames drawn; plywood ahead of x 1.60, where the paint goes from
  plain to lozenge, with a fine groove at each joint that the paint has (three round it, two along each side).
- `roughness` goes from 2 to 1 on the three skins, as the maps are made for 1. Every specularity stands (1, 1, 1.25).
- Not touched: `fittings`, `bulkhead`, `propeller`, `radiator`, every part and every `-lod` file.
