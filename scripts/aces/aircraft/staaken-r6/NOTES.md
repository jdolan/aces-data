# staaken-r6: where its polishing stands, 28 December 2026

**State:** the cabin was built anew on 28 Dec (`staaken-cabin`, #1364); the rest is the last polishing pass, 25 Dec,
on `polish-staaken-r6`. A dark night bomber in large hand-painted polygons, satin-black strapped nacelles,
laminated propellers, steel-tube struts; sheets of 4096 for wings and fuselage (96 texels a metre, from 48). Its
ribs are faint. 248,665 triangles all-in (the ceiling is 250,000): the airframe 61,184, of which the cabin 12,236
and the gunners' stations' mending 492.

**The cabin** (cabin.py; Jay, 28 Dec: "many deformed faces/floating triangles/gaps", "flat painted clocks"): a
closed room within the hull, after `sdasm-16-004631-cockpit.jpg`. Everything of the source's cabin goes; see
cabin.py's first lines for what is built. What to know before changing it:
- The hull's skin has 5,244 open edges (its seams), so the skin can't be the room's wall: the lining is a surface
  of its own 3 cm inside, built from the hull's sections (`Hull.outline`), and no sky shows through it. Prove that
  after any change: swap the glass for an opaque material and count sky from inside, six ways from three places.
- The panes stand in the plane of the skin's openings: the source's side panes were upright where the hull leans
  in, and its outer windscreen panes reached past the hull's corners. Each frame reaches from outside the skin to
  inside the lining and hides both cut edges. Frames wear the source's frame paint (`PAINT`, on the fittings' sheet).
- The seats and the eye are 17 cm under the source's (aircraft.json's seats and pilot hit boxes, model.cfg's eye):
  the source's eye was level with the windows' heads. The floor is 14 cm lower to make room.
- The wheels, compass and six instruments are the Gotha's faces, in the Gotha's materials (`aircraft/gotha-g5/…`),
  and are model.cfg's `internal` faces. The Gotha's `airtemp` is its altimeter (it reads "Höhe km"); its `bank` is a
  red switch, not used. A change to the Gotha's model moves them: run cabin.py again on a file without its mark.
- Faces wind by their normals in the OBJ's own coordinates (nose x, up y, left z), though aircraft.json is
  (ahead, left, up).
- The whole aircraft is thinned by acthin.py (29 December, below): 252,813 triangles to 187,534. Before that only
  the wheels' two parts were (32,768 to 28,620), which kept it just under the ceiling; Blender's decimate takes
  almost nothing more from them.
- **Light** (the Orchestrator's flight of 28 Dec: 95% of the view down under 16 of 255). The game draws the shade
  deep: a shaded face gets the ambient light alone, times its baked grey, and that light is weak from the sky
  (a floor) and stronger from the ground (a roof). The Gotha's shaded panel is as dark, patch for patch; its cockpit
  is open, so little of it is in the shade. All of the cabin is. What is done for it: (1) daylight.py, which
  acocclusion.py runs after its bake, bakes the room's vertexes again with only the furniture casting, so they
  stand at 76% lit, from 36%, the bake's floor; (2) the room's paints are a third lighter than a photograph
  would have them (cabin.py's colours); (3) nothing else can be done in the model. More light than that is the
  renderer's to give: grey can't pass 1, and an unlit or emissive stage would glow at night.
- **Glass.** One face a pane: the game draws a blending face from both sides, so a pane of two faces had twice the
  veil and twice the sky's reflection. Its picture's alpha is 10 of 255 (spec.py's GLASS). If it still greys the
  view, the next lever is the sky stage's strength (`color 1 1 1 0.5` in the stage; untried).
- The tubes across the side windows wear the frames' paint: in `aircraft/common/steel` they shone white in the sun.
- The instruments' row is judged from model.cfg's eye, not straight on: the sill's edge stands 2 cm before the
  panel and hid the tachometers' tops, and the wheel's rim their feet. Now the tachometers (15 cm across) have 2 cm
  of panel above them and 3 cm between their feet and the rim (WHEEL, DIALS, the sill's edge of 1.5 cm).

**The gunners' stations** (stations.py; the Orchestrator, 28 Dec: "whether the gunners' stations have the same
faults"). Looked at offline from within each ring, every way down, and from under the hatch, every way up, against a
yellow sky. They are the source's, and lined: each ring stands over a well, the hull's own section with a floor and
two bulkheads. Three faults, all small, and stations.py mends them:
- Each ring's opening in the deck is a rectangle with stepped corners, 4 to 5 cm outside the round pad at eight
  places: dark notches, with the sky in them from some bearings. The deck is filled in to under the pad, in the
  skin's paint (each face of the skin carries its picture on across its edge).
- The lining's top lies 5 cm under the deck, and the slit between them is open all round: sky under the far rim,
  from behind and above. A throat hangs from the pad's inner edge to 16 cm under the deck, in the lining's paint.
  The opening's corners that lay within the ring (2 cm on the back's) are drawn out to behind it.
- The hatch beneath is a box of six sheets, 2 to 7 mm apart at their edges, in an opening of the belly's skin that
  is 1.3 cm wider each side and up to 19 cm lower: a line of sky along each edge and a wedge at each side. The
  sheets' edges are brought to the box's planes, and a skirt of two faces joins the opening to the box's rim.
- It runs after cabin.py and writes after its own mark. daylight.py bakes the cabin's block alone, as far as the
  next mark, so the stations keep the bake's own light: they are wells, and dark.
- The gunners are never the player (the README: "the gunners are always AI"), so nobody sees a station from
  within: what matters is the view into it from outside, and from the pilots' windscreen.

**The hull's seams and the rear guns** (the Orchestrator's frames of 1f61836a in the game, 28 Dec: both rings
clean with their gunners in, "the hull's chine shows sky, and the twin rear guns don't match").
- The hull's skin is three sheets, a middle (its top and belly, 14,762 faces) and two flanks (7,459 each), whose
  edges lay 0.1 to 2 mm apart along its four corners and up its nose: 82 m of crack, a pixel wide from 3 m at 4K.
  It is the source's, or the first conversion's: d726a9a0 has the same gaps.
- `acweld.py staaken-r6` (its `WELDS`: weld and onto 2 mm) welds them: 1,784 vertexes welded, 10 drawn onto an
  edge, and the three sheets are one piece of 29,680 faces. No vertex moved 2 mm; the triangles are the same.
- The hull's last 3.7 m is in tail.obj, in three sheets as well: 436 vertexes welded there, one piece of 6,624
  faces. The first weld (f3659cad) left it, and the Orchestrator's cameras looked at the nose and the belly: a
  look from 6 cm at every crack in the fleet's meshes found the sky along it (8 of 18 places; none after).
- `least=3.0` keeps the weld to those sheets: a piece of the skin under 3 m long is left. Without it (tried on a
  copy) 600 corners of the crosses moved too: they are forty small pieces that stand proud of their white, and
  welding draws them together. The wells' linings and bulkheads are left as well. `least` was a count of faces
  at first (5000), which left the tail's sheets (1,474 faces) with the crosses' fields (1,792).
- Proved offline, not in the game: the seams looked at straight on from 6 cm, at 80 places along them, against
  a yellow sky: sky at 39 before, at none after. Of the skin's open edges, 164 m lay within 4 mm of another
  before, and 8.6 m after, all at the rings' openings and the cabin's windows, where stations.py and cabin.py
  join their faces to the skin's edges: the stations' 141 views and the cabin's leak test are still clean.
- acpainters.py's `lay_gun` took the Parabellum's butt for the one part farthest aft, and its jacket for the one
  longest part, so the twin mount's second gun kept a steel butt and the first a plain jacket. Now each part
  within `TWIN` (a twentieth of the gun's length) of those is one. The single guns it lays (the AEG's two, the
  Rumpler's, this nose's) come out face for face as they were.
- rear-gun.obj was laid again from its first conversion (d726a9a0: all `parabellum`, the same vertexes), by
  `acpainters.move` as metals.py calls it. The nose's gun laid that way comes out byte for byte as it ships.
- A grip is walnut if it "hangs", twice as tall as it is long in its file. The rear guns' pass (2.05) and the
  nose gun's does not (1.36): the same grip at another pitch. Left: it is under the gunner's hand.
- The nose gunner's coat does not show through the skin below the ring: the Orchestrator looked from 3 m, from
  below and ahead, twice. The old note of it is gone from the list below.

**Rebuild** (about 25 minutes; from the checkout's root):
1. `ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 scripts/aces/tools/heavy.sh scripts/aces/aircraft/staaken-r6/convert.sh`
2. `git checkout -- target/aces/docs/models-staaken-r6.txt` (the conversion drops the pillars' line; not ours to change).
- convert.sh runs night.py (mgg8 with a painter of its own), then the shared steps, metals.py (its own propeller
  painter, the AEG's woods of 24 Dec), cabin.py (which calls windows.py to open the skin), stations.py,
  acweld, acmend, acocclusion (which runs daylight.py), acthin, and last restores `wings.mat` and
  `fittings.mat` from git: Jay saved them in the viewer.
- cabin.py leaves a file that has its mark as it is (proved: a second run writes nothing), and the conversion
  writes the OBJ afresh in any case. What ships was made on the shipped files, not by a whole rebuild: cabin.py,
  acthin on the two wheels' parts, then acocclusion; stations.py on that, then acocclusion again; and acweld on
  that, then acocclusion a third time. Neither stations.py nor acweld has been run on a fresh conversion:
  stations.py finds the rings, the openings and the hatch by their shapes, and stops with a word if it finds
  other than two rings, one opening each and six sheets.
- A whole rebuild was run on 28 Dec, in a scratch worktree. It stopped at `acsurfaces.py mats`, which had no rule
  for the cabin's materials (nor had main's, for `cabin.mat`, since 25 Dec: the rebuild was broken there). With
  the rule added, the rest was run by hand on that conversion: cabin.py opened the skin (710 faces cut round nine
  panes), removed 5,868 faces and built the same room, with no sky from inside. The conversion writes model.cfg's
  eye from spec.py, which is why EYE and SEATS there are the lowered ones, and why cabin.py adds the `internal`
  block. aircraft.json's seats and hit boxes are written by hand: the conversion only prints the seats. The bake,
  daylight.py and the wheels' thinning then ran to the end: 248,312 triangles, 139 more than what ships, in the
  airframe. That rebuild's `fuselage.mat` (specularity 1, no map lines) and `tail.mat` (no map lines) differ
  from what ships (fuselage specularity 2.5): convert.sh restores only `wings.mat` and `fittings.mat`. Not looked
  into: after a whole rebuild, restore those two from git as well.
- The surfaces' and the detail's recipes still name `dials`: the source's dials are there when those steps run,
  and cabin.py removes them and their pictures after.
- aircraft.json: the wheels' radius became 0.47129 (acwheels' result of 24 Dec); nothing else of it moved.

**Left to do, worst first:**
1. The cabin has not been seen in the game: the pictures are offline renders. Look for the pilot figures against
   the new seats and wheels, the frames' weight from the pilot's eye, and the glass.
2. Ribs: at `RIB_LIMIT = 14` the bands across the upper wing's top are softer but still show in a low light (view
   01). Next: 8, or a narrower ridge in `RIBS`; try it on a scratch copy first (../POLISHING.md, Ribs and relief).
3. The gunners' stations, left after stations.py (above): the nose wheels' legs' tops stand 3 cm through the
   floor of the nose's well, two pale tips; the belly gun's butt comes through the rear well's aft wall; the nose
   ring's pad lacks eight triangles underneath, behind its throat now. None shows from outside the ring, and the
   Orchestrator, having seen the rings in the game: "Leave the nose wheels' legs and the belly gun's butt".
4. Tailplane and lower wing tips are stepped. Not checked against `three-view-1919-typ-r6.jpg`: do that first.
5. Audit: "the nose wears the wings' picture over 10.3 m2", never looked into. 6 "white" parts are the crosses' fields.
6. The fuselage's polygons break at each of its corners: each face takes the flat field of the axis it faces most.
   night.py's `hull()` and `unrolled()` lay them round the fuselage instead, but are off (`UNROLL = False`): on the
   cabin's sides they came out as tall slivers, so the sections hull() measures there are wrong (too deep or too
   wide: wing roots or the cabin's floor counted in). Round two's build began before that code, so main never had it.
7. No second livery. R.30 flew in fine printed fabric, an even dark tone: a livery with a photograph behind it.
8. No blind second look since the first version; no full views.sh set since then either.

**Tried, and no good:**
- A 4096 atlas of the source's paint: the paint itself is 48 texels a metre. Paint afresh by position (night.py).
- Hexagons by the corners' smoothed normals: drawn out 5x along leading edges. Use each face's own normal (`flat`).
- Hexagons of 0.34 m with dark seams (SEAM_DARK 0.80): read as leaded glass, and are too small for the photographs.
- acdetail wear and oil on the nacelles and struts: white flecks and rust streaks. Keep `wear=0, scratches=0`.
- Clearing the cabin glass by its colour, its specularity or its sky stage: the panes were pale because the skin
  ran on behind them. windows.py cuts it away within each pane's outline (the source's glass's nine pieces),
  splitting the faces along it.
- Lining the cabin with the skin's own faces turned in (25 Dec): the skin's seams showed the sky, the lining stopped
  a metre behind the seats, and ply reveals read bright orange from outside. Replaced by the room, 28 Dec.
- Finding the window openings by walking the skin's open edges: the seams join them all into one net. The openings
  come from the source's panes and the hull's sections instead.
- Window frames 9 cm wide and 6.5 cm deep: grey slabs round every pane from inside. Now 3 to 4.5 cm.
- `from_surfaces(interior='linen')`: a TypeError. Extra rules are positional: `('linen', dict(surf='interior'))`.

**Decisions that must survive:**
- Polygons about 0.75 m, three to the fuselage's depth, soft contrast, no outlines (`r25-16-tail-fuselage-hexagons.jpg`,
  `r27-16-nacelle-wheels-wing-underside.jpg`); colours as night.py `COLOURS`, of the Ottawa AEG's cloth.
- Nacelles black, never blue, with strap hoops and fasteners (`krakow-nacelle-r36-16.jpg`).
- Jay's `.mat` values: wings specularity 1, fittings specularity 2.5. Propeller roughness 0.35 (Orchestrator's word).
- Propellers dark walnut and ash (`r27-16-nacelle-wheels-wing-underside.jpg`, Krakow's broken blade), not the AEG's
  orange brown: metals.py `WALNUT, ASH`. Ribs faint fine lines: `RIB_LIMIT = 14` in surfaces/staaken-r6.py.
- Dark is right for a night bomber: don't lighten it for the viewer.

**Outside the repository:** the rebuild reads the source model named in `scripts/aces/aircraft/staaken-r6/spec.py`
(under `~/Coding/aces-sources/`), and `scripts/aces/acpainters.py` in the repository. Photographs, looked
at only: `~/Coding/aces-sources/photos/staaken-r6/` with `sources.md`. Pictures: `~/Coding/aces-sources/pictures/`
`staaken-r6-53f4dd36/` (main before), `staaken-r6-cdfab0d3/` (first version), `staaken-r6-round2/`,
`staaken-r6-last/` (the last pass).

- **29 December: mended, as the Dolphin and the Pup were (Jay found theirs in the viewer; `../../acmend.py --report`
  then found the same kinds of loose end on every one of mgg8's models).** `../../acmend.py staaken-r6` ties down, by
  its row in `MENDS` (wires of `fittings` no thicker than 12 mm, carried as far as 30 cm; no legs), what the source
  leaves hanging in the air; 154 points move, in the airframe and both wings, and no triangle is added.
  - Beside the fuselage, at the two stations of the inner struts and on both sides, three wires ended in the air
    within 6 cm of each other and 11 cm from anything: the one that comes down from the upper wing is led to the
    fuselage's side at the strut's foot, and the two that come in from the nacelles are carried on 28 cm into the
    strut. Twelve wires in all.
  - The wires to the upper wing's tips ended 79 mm ahead of the wing: led into its leading edge. Five undercarriage
    wires came 10 to 32 mm out of the far side of their fittings: cut back.
  - No legs: the nacelles' struts and the undercarriage's tubes read as some centimetres short of the skins, and
    look made fast in the pictures; carrying them skewed the short ones, so they stay as modelled.
  - It runs after `acweld.py` and before `acocclusion.py`, which bakes the changed places afresh, and the thinning.
    Checked offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's
    light), each kind of place before and after. Not seen in the game.
- **29 December: the aircraft is thinned whole.** It had 252,813 triangles all-in, its wheels not thinned (250,057
  without the two gunners' guns and posts, which `check.py` leaves out). `tools/aircraftfu/convert/acthin.py staaken-r6` takes out what
  nobody can see and the corners that a flat area does not need, of every part: it has 187,534 (184,786). The
  airframe went from 61,184 to 47,519, the wings from 44,958 and 44,945 to 29,443 and 29,792 (11,064 and 10,740 of
  them unseen: the sheets' inner faces), the tail from 16,316 to 14,724, the rudders from 8,420 each to 4,753 and
  4,658, the elevators from 3,576 and 3,500 to 1,834 and 1,858, the ailerons from 4,613 and 4,627 to 2,794 and
  2,753, the wheels from 16,384 each to 14,314 and 14,326, the four airscrews from 16,730 to 16,018, and the guns
  and posts from 2,756 to 2,748, each thinned alone, in its own axes. No lip is laid at a hinge, so no hinge is
  closed, and no part is dropped. Every part's surface stays within 0.20 mm of where it was read. Thinned from the
  mended models (d0c6b4f0), by acthin with the occlusion measured at a merged corner (71210376).
  - The eyes: 600 ways from outside, each part alone and in its company; the pilot's eye where it rests, the 26
    corners of its box and 4,096 places in it; the bomb sight, from 128 places. The gunners' own eyes are not looked
    from: nobody plays them. What they see of the hull from their rings is not held to.
  - Checked by `aces-sources/tools/thin/check.py` against the mended models: of 1,252 million pixels in 1,812
    pictures 58,627 differ, 49,185 of them in patches; 10,462 show sky where none was, 7,695 of them through the skin.
    **Nearly all of that is the check's own:** its close eyes stand 1.6 m from each part, and this hull is 1.9 m
    deep and 1.8 m wide, so some stand inside it, clear of every skin by more than the 25 cm at which the check
    steps an eye back. The three worst places (53,922, 7,148 and 5,044 by its score) are from eyes at (2.20, -1.26,
    0.57), (3.61, -1.26, 0.57) and (6.44, -1.26, 0.57), inside the hull beneath the rear gunner's ring and the
    wings' spars: they see the ring from below, against the sky, and the undersides of the spars' fittings under
    the decking, which went as unseen, and are. Rays cast from those eyes meet the hull's skin every way. Each of
    those faces is in front from none of acthin's 600 ways (counted: the hull's skin is before it every time).
    From outside, the worst is 2,433 pixels at the tail, about (-10.59, 0.03, -2.68), an edge between two shades a
    part of a pixel over; then 245 and less. The whole aircraft: 82 pixels, none in patches; the pilot's eye: 81,
    none; into the stations from outside: 279, none.
  - From the seat (`seat.py`: 58 eyes, the bomb sight's 9 among them, 5,508 pictures): 3 pixels of sky, none in
    patches, none from where the eye rests.
  - The crack survey (`aces-sources/tools/seams`): 57.5 m of open rim before and 68.2 m after; sky through 4.3 m at
    12 places before (the wings' sheets, 3.6 m) and through 0.4 m at one after, under the hull at (-0.08, -1.78,
    -0.19), which the model before has as well.
  - The mended ends drawn before and after the thinning (`aces-sources/tools/mend/sheet.sh`: the wires at the inner
    struts' feet on both sides, a wing tip's wire, an undercarriage wire): the same. The wires' ends that were led
    into the hull went, inside it.
  - `check.py` now leaves out an eye that stands inside the structure (every axis blocked, and nine tenths of 64
    ways). Run again, it leaves out 3 of this aircraft's eyes: 12,718 pixels differ, 3,243 of them in patches; 1,474
    show sky where none was, 75 of them through the skin. The worst is the tail's 2,433, as above, then 245, 126
    and less; the whole aircraft, the pilot's eye and the stations read as they did.
  - Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`: about 50 minutes of the GPU. A thinned OBJ is marked and is not
    thinned again, and `daylight.py` cannot find the cabin in one (acthin writes the file whole): to change anything
    earlier, bring back the OBJs from d0c6b4f0.

- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 14,636 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py` (15 mm step): 187,534 to 202,170. Nothing else is changed, and the cracks that
  were closed stay closed. From the seat, 3 pixels of sky, none in patches (5,508 pictures). The check from close by and
  from beside was stopped after 20 minutes without a result, so it is not done: the put-back only adds the original's
  own triangles. Not seen in the game.

- **1 January: the skins as built things (`relief.py`).** New normal and specular maps for `wings`, `tail` and
  `fuselage` (which the nacelles wear too), drawn from where each texel lies; `convert.sh` runs it last. No R.VI
  survives, so each choice rests on this:
  - Ribs 0.45 m apart from 0.225 m either side of the middle, on both wings and the tailplanes: the pitch of the
    skin's recipe (`surfaces/staaken-r6.py`) and of the normal map before (measured: 0.446 m). No drawing with the
    ribs was to hand. The rudders' and fins' ribs are assumed (0.45 m, a quarter as deep).
  - The sag is 0.4 of the fighters' (`SAG`), with a tape over each rib. The photographs (r27-16 from beneath, r25-16
    the tail, r33-16 the whole) show the cloth smooth under the polygons, ribs hardly seen. At the AEG's 0.5 the upper
    wing from "215 60 0.6" read a bright and a dark stripe to each bay; at 0.4 the tapes are crisp and the cloth soft,
    from there and from "215 60 1.5".
  - Fuselage: cloth over a girder. The photographs show no frame at their size and the paint has none; the uprights
    every metre are assumed, the longerons lie at the sides' edges, and the cloth hangs 0.18 of a wing's sag between
    (`FRAMES`). This rests on how such a girder is built, not on a picture: set `FRAMES` to 0 to take it out. The
    nose ahead of x 9.6 is a hard smooth box, as r26-16 shows its front; no joint is drawn, as none is known.
  - Nacelles: painted sheet aluminium (the Krakow relic), hard, a fine groove at each joint that the paint has.
  - `stack`, the exhaust stacks: burnt steel is not bare metal. The `surface "metal"` flag is gone and the shine is
    0.04 (metals.py wrote 0.12); in the viewer the stacks are a little duller, otherwise as before.
  - `wings.mat`, `tail.mat`, `fuselage.mat`: roughness 2 to 1, which the maps are made for; specularity as it was (1,
    1, 2.5). `wings.mat` was as Jay saved it: only its roughness changes. `fittings.mat` is untouched.
  - Checks: a second run changes no file; 47 s, 4.2 GB at most (one band: 8 s, 2.2 GB on the wings, 4 s, 3.4 GB on
    the fuselage). Normals that lean the wrong way beside a rib: under 0.1% on every wing, tailplane, aileron,
    elevator, rudder and fin. Paint against the paint before: hue 0.5 to 1.0 degree mean, value -0.8 to -1.0 of 255
    mean, -7 at the 1st percentile. Contrast (3-24 px and 3-60 px): upper wing near 9.4 to 7.7 and 12.6 to 11.8 (the
    map before had deeper, softer bands and no tapes); from above 7.9 to 7.4; beneath and from the side the same.
  - Not good: the uprights' stations are assumed; the undersides are nearly black at ten o'clock and show little;
    the fuselage's belly and top have fine painted lines that the relief does not follow. Not put beside the D.Va.
    Not flown.

- **1 January, later: each texel is drawn by its place, not by its piece.** Two faults of the first relief: the upper
  ailerons read as brickwork, and the ribs stopped at the wing crosses. The cause was in the sheets: an aileron's top
  lies on `wings` in three strips, and each cross (on the wings, the rudders and the hull) is a set of small pieces of
  its own that lie over the cloth. `relief.py` drew each piece as a surface, taut at its own edge, and left a small
  one flat. Now `placed()` says which surface each texel is part of from its part and its place, and `outline()`
  measures the surface's edge with the surface laid flat, whatever pieces it lies in; this is done on the whole sheet
  before it is cut in bands. The ribs run under a cross as beside it, and the hull's uprights too.
  - `relief.py --check` reads the normal maps back, turns each texel's slope to the aircraft's axes and says, of
    every wing and tail surface, whether the ridges stand at the stations meant and no others, and of every piece,
    whether it follows its surface and has no slope along the chord. On the first relief's maps it finds 181 faults
    (108 of the upper wing's 112 pieces, 10 of the ailerons' 12, 63 of the rudders' 67); on these, none. The sign
    check before passed on both faults: it looked only beside a rib, on pieces of 20,000 texels.
  - A second run changes no file; 42 s, 4.7 GB at most. The white rims of the crosses are now shaded as the cloth
    is (the paint's value at the 1st percentile: -17 of 255, from -7).
  - `albatros.ribbed` takes a surface's own `edge` and `chord`; without them it does as before.
