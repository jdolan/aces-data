# pfalz-d3: where its polishing stands, 25 December 2026
**Relief (25 Dec):** skin.py gives the hull the wound strips' edges, the cloth's weave and its unevenness, made for
Jay's roughness of 2.5; `acrelief.py pfalz-d3` (in rebuild.sh, after the last skin.py) pits the exhaust. The cowl's
own seams and rivets are enough: sheet-metal relief over them looked like crumpled foil.
**State.** The last hand-over is the commit that holds this note (the last pass, 25 Dec): needles on the cockpit's
dials, the propeller's hub off the cowl's shell sheet. Before it: db8efa33 (model and liveries), merged into main. It
looks like a plain grey-hulled D.III in muted printed lozenge with a white rudder, laminated propeller, blue-black
Mercedes; liveries `silver` and `berthold`. Last pictures: ~/Coding/aces-sources/pictures/pfalz-d3-74d79c6b/.
**Rebuild.** From the repository's root: `scripts/aces/aircraft/pfalz-d3/rebuild.sh`. It checks the source model out of
`6b726550^` (the OBJ files, propeller.png, propeller.mat, panel.jpg), removes the made sheets and skins, and runs
finishes.py, skin.py, finishes.py, skin.py; the second passes must say "the parts have their materials" and "the skins
wear their own". Do NOT start from main's files: finishes.py classifies only the source's two groups, so from polished
files a changed rule does nothing, silently. rebuild.sh as saved made the last pass's build, and its second passes
changed nothing. The propeller is painted by skin.py's own woods (it borrows only the AEG's raster and bump), and a
rebuild leaves its sheets as on main. check_aces was last run at b8e3f000 (228, 0 failures);
not since, by tonight.md's leave.
**Left to do, worst first.**
1. Front cabane struts: a wooden strut ends in a black tapered foot whose tip hangs in the air over the cowl's
   shoulder (seen from yaw 20, pitch 10, zoom 0.3, at about 2800,1150 of 3840x2160). Not cured. Measured with a ray
   to the hull's and cowl's faces: the strut of 306 faces (lower end 2.051, 0.491, 0.347) is 1 cm INSIDE the skin, so
   it is not that one. The strut of 936 faces ends at 2.213, 0.568, -0.027, on the centre line over the open engine
   bay, 0.64 m from any skin along its axis: likely the one, and there is no skin under it to move it to. It needs a
   fitting or a bearer modelled, or the foot identified by painting it a test colour first.
2. Cockpit: the atlas (panel.jpg) is still the source's, recoloured; its six dials are the source's faces, which are
   good German ones with makers' names, so they were NOT redrawn: skin.py only draws a needle at rest on five
   (NEEDLES). The fuel gauge ("Liter") has none: its pivot lies under the maker's name. The faces are white, as German
   dials were; the pilot's view was seen only in aircraftfu's small picture.
3. Berthold: red and blue meet in a hard line; no winged sword; the cowl's red a shade brighter than the hull's.
4. The cowl's joints and fasteners are placed by me, not from a drawing (COWL_JOINTS, COWL_LINES in skin.py).
5. Fuselage facets show from the nose; a dotted cable shadow by the tail in view 10; no bottom seam on the hull.
**Tried, and no good.**
- Darkening the lozenge's texture alone: it still rendered pastel. The D.VII's finish values did it (below).
- Lifting the elevator rods and drawing in the lining and bulkhead, for the chip under the belly: not the cause (still
  in finishes.py, harmless). The cause was fuselage stations with too few vertices (Section in skin.py).
- Fasteners on the cowl's repeating tile: a grid. It has a sheet of its own now.
- Two rules taking wires for fuselage faces, for Berthold's red wires: wrong, removed. See wires.py.
- Telling cowl shell from wire by bounding box alone: a diagonal wire fills its box. It needs the face count too.
**Decisions that must survive.**
- Jay, by the Orchestrator: lozenge a fifth less saturated, the ochre most; no pale tape streaks; rudder flat and matt,
  no ribs, no white border; never darken a finish only for the viewer's light.
- Jay saved cowl, exhaust, hull, iron, propeller and wings.mat since: rebuild.sh puts his values back (acsaved.py).
  After skin.py alone, run `acsaved.py pfalz-d3`. What skin.py writes, for the rest:
- .mat values, written by skin.py: wings (8.0, 1.0, 1.25), the D.VII's; hull (1.0, 1.3, 2.25); cowl and iron
  (1.0, 1.3, 1.5); propeller (3.0, 1.0, 1.5); jacket (1.5, 1.0, 1.25); exhaust (2.0, 1.0, 1.0).
- Berthold: the photograph shows dark nose, pale rear, white rudder, no fuselage cross; red and blue are from later
  profiles (film of 1917 shows red dark, blue pale). The sword stays undrawn until a clear photograph is found.
**Outside the repository.** The rebuild reads nothing outside it. Inside it, it imports other aircraft's scripts:
aircraft/handley-page-o400/finishes.py, aircraft/gotha-g5/repaint.py, acpainters.py, acmaps.py: a change
there changes the Pfalz. Photographs (never into the repository): ~/Coding/aces-sources/photos/pfalz-d3/ with
sources.md; Berthold's is commons-berthold-pfalz-d3-jasta18.png.
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on
  the wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py
  pfalz-d3 aileron-left aileron-right` took the walls out (2 faces each) and laid a half-round about each hinge (32
  faces each), with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges moved 24
  mm forward, onto the walls: they lay behind them, in the ailerons. The occlusion is baked again. After a conversion:
  then `achinge.py`, then `acocclusion.py`. Checked in renders with the ailerons held over each way, from above and
  below, and by `check_aces`; not in the game. The hit boxes are as they were.
- **28 December: the aircraft is thinned whole, and is under the ceiling.** It had 353,265 triangles all-in, 319,683
  of them in `pfalz-d3.obj` and 219,023 of those on `jacket`, the engine and the guns. `tools/aircraftfu/convert/acthin.py pfalz-d3`
  takes out what nobody can see and the corners that a flat area does not need, of every part: the aircraft has
  211,414, the airframe 186,689, the wings 6,818 and 7,593 (of 9,854 and 11,675), the tail 2,629 (of 3,049). No lip
  is laid at a hinge, and no part is dropped. It keeps its greys: `acocclusion.py` leaves a thinned model as it was
  baked. Its fabric, `wings`, is named in acthin's `SKIN`: 41% of it is inner faces, upon sheets with 3.7 m of
  hairline between them.
  - The airframe alone was thinned first, that morning (185,812, the aircraft 219,394), by the acthin of that hour,
    which let a flattened sheet drift. This is from the models before that, `2ba88a36^`.
  - Checked by `aces-sources/tools/thin/check.py` against the models before any thinning: of 427 million pixels in
    618 pictures (the whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest
    and hard over each way) 739 differ, 8 of them in patches, and 8 show sky where none was. `check_aces` 235 of
    235. Not in the game.
  - After a conversion: `achinge.py`, `acocclusion.py`, then `acthin.py pfalz-d3`, last: about 26 minutes of the
    GPU. To change anything earlier, bring back the OBJs of `2ba88a36^`.
  - Not done: `acdecimate.py` on `jacket`, which would bring it nearer 200,000. It changes what is seen, a little,
    so its limit is Jay's to pick from pictures.

- **29 December: the elevator is thinned anew.** The thinning of the 28th lit a triangle of its underside, long and thin,
  up to 7 degrees off: 1,995 cm2 of it over 2 degrees. It is again the elevator of 15ebff9b, less the 8 triangles that it
  hides itself, by `tools/aircraftfu/convert/acthin.py pfalz-d3 elevator.obj`: 220 of 228, and the aircraft has 211,416. Every other part
  is as it was, and rebuild.sh thins it with `--join`, as it shipped. Not seen in the game.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 8,048 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 211,416 to 219,464. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 42 pixels of new sky through the skin in 5,628 pictures; from the
  seat, 489 pixels of sky, 27 in patches. The figures above are from before this. Not seen in the game.
- **1 January: the shell, the wings and the tail have relief of their own** (`relief.py`, last of the maps in
  rebuild.sh; the fleet's pass, `aces-sources/plans/relief-brief.md`).
  - The shell was skin.py's ripples, weave and strip edges in one normal map, made for roughness 2.55: the light showed
    a crumpled skin. It is smooth now: the strips' edges 0.12 mm deep, on the faint lines that the paint has of them
    already, a tape over the halves' joint along the spine and the keel, the painted hatches a groove, one gloss a
    strip and a satin paint (an exponent of 62). A PNG, flat between the edges. `hull` and `hull-berthold` share the
    maps; both are at roughness 1, specularity 2.25, in place of the finish Jay saved for `hull` (2.55 and 1.95),
    which was made for the old relief.
  - No photograph or drawing of an original's strips is in `aces-sources/photos/pfalz-d3`, and none was fetched. The
    layout is skin.py's: edges 9 cm apart along the fuselage, at 45 degrees, leaning back from the spine. The two
    sides wear one chart, whose top rim is the spine and whose bottom rim is the keel, so the strips meet there in a
    chevron. `relief.py --check`: the rims lie within 2.4 mm of the aircraft's middle (95 in 100 texels; 19.7 mm at
    most, at the sternpost and the nose), 65 runs of edges and none that ends short of a rim. Behind x = -1.55 the
    chart is stretched round the section, up to 2.2 times at the sternpost: the strips lean further back there.
  - Wings, tailplane and elevator: the normal map was flat. Ribs now stand where the paint has its rib lines (0.2785
    m apart on the wings, 0.221 on the tail), the cloth sags 2.2 mm between them as on the Albatros D.Va
    (albatros.flying), the spars show underneath, the ailerons' and the elevator's hinges are open. The rudder is
    flat and matt, as Jay decided. The three liveries share the maps; all at roughness 1, specularity 2.75, in place
    of the saved 4.03 and 8 with 1.25.
  - The wings' colour is shaded once by the hollows (`relief.json` is the stamp): the printed cloth takes no pale
    tape, the plain silver and Berthold's blue half as much again of the hollows. `achue.py --against` the shipped
    sheets: no texel's hue moved in any of the three (greatest 0.06, 0.01 and 0.08).
  - The wings' sheet is 4096 by 2800, and its maps with it: over the brief's 2048. Not changed here.
  - Not touched: `cowl`, `exhaust`, `iron`, `jacket`, `panel`, `pfalz`, `propeller`, with the finishes Jay saved.
    The hull's colour still has skin.py's faint weave and streaks in it.
- **1 January: the radiators have a material of their own** (`radiator.py`, last in rebuild.sh). The two slabs let into
  the top wing wore `exhaust`, the pipes' pitted steel, repeated every half metre: from above they read as hammered
  rock. Their faces (136 in `pfalz-d3.obj`, 42 and 41 in the wings' files, which hold them too) are now
  `aircraft/pfalz-d3/radiator`, laid out from above: a frame of dark painted sheet, the header tank ahead as plain
  sheet, and a core of round tubes 8 mm apart. Not metal-flagged: painted sheet and a matt core. The shutter's slats,
  the filler's pipe and the hoses stay `exhaust`. No photograph at hand shows an original's radiator from near; the
  cells' size and the frame's width are by eye. The low-detail models are not changed. Seen in the viewer:
  `pictures/relief/pfalz-d3/radiator-01.jpg` and `-02.jpg`.
