# siemens-schuckert-d4: where its polishing stands, 25 December 2026

**State:** branch `polish-siemens-schuckert-d4`, worktree `~/Coding/polish-siemens-schuckert-d4`, last handed over at
`30166596`. Dark varnished plywood hull, gloss-black cowl, five-colour lozenge above and (paler) below with pale blue
rib tapes, white rudder, laminated propeller, cockpit in birch and brown. Pictures:
`~/Coding/aces-sources/pictures/siemens-schuckert-d4-30166596/`; the source as found: `...-08c40344/`.

**Rebuild:** one script makes everything, about 25 s, and a second run changes nothing:
    cd target/aces/models/aircraft/siemens-schuckert-d4
    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B ../../../../../scripts/aces/aircraft/siemens-schuckert-d4/finishes.py
It prints "the parts have their materials" when no face moves. Do NOT run `scripts/aces/surfaces/siemens-schuckert-d4.py`
or `detail/siemens-schuckert-d4.py` (acsurfaces/acdetail build): they are the old recipes, stale, and would lay the
old skins back over this. The script reads the .obj files as they are, not the source's: it lays out only what still
wears an old material, so from the source's files it does more than from main's, to the same end. `fuselage.png` (the
old palette sheet) must stay: `paint_interior` reads it.

**The last pass (25 Dec):** the cockpit's front wall (36 faces at x 1.10) is the instrument board, on a picture
of its own (`board`, `paint_board`, `DIALS`): tachometer between the guns, two small gauges below, altimeter and fuel
pressure outboard behind the breeches. The eye was at x 0.40, 0.41 m behind the seat, as if on the headrest; it is
now at 0.74, 0.12 m behind it as on the D.VII and N.28 (`model.cfg`), and the seat 5 cm forward (0.8604 in
`aircraft.json`), which clears the head from the headrest. The headrest's cap left the palette sheet for the hull's
plywood (`cap`). The spinner and cowl are smooth (`smooth`, a 53 degree crease). The eye and seat are hand edits,
not the script's.

**The slit down the upper wing** (25 Dec) was 3 mm between the halves: `close` in finishes.py puts their inner edges'
points on the centre line, with their occlusion.

**Left to do, worst first:**
1. The guns fill the pilot's view, 13 cm from the eye; the board shows at the foot of the view, its middle alone
   between the guns. Looking down shows it; a lower or further-aft eye would put the head back in the headrest.
2. The board's plywood is a mottle rather than a figure; its small gauges' names are small.
3. Engine and guns' surround still on the source's `engine.png` (max slope 53 degrees in `engine_norm`).
4. Hairlines at the rudder's panel joins: real gaps between panels, seen through from abeam.
5. A ledge at the elevator hinge beside the fuselage: a step between two bays in the geometry.
6. Slight kink in the hull cross's border at the hull station x=-0.471; saw-toothed lozenge fringe at trailing
   edges and tips from below; 6 small wing parts read white (1.35 m2), not traced; 23 rods without wood grain.
7. `check_aces` last run at `18bb84bd` (228 passed); `check_g_aces` 162 passed after the seat moved.

**Tried, and no good:**
- Dropping the rudder's thin strips as "proud strips": they cover real slots. Shade them instead (`one_sheet`).
- Telling a wing's underside by winding or by a plane fitted to each piece: every face has a twin of the other
  winding, and the under-panels are thin and cambered. Use the wing's thickness nearby (`wing_faces`).
- Counting sloping faces as underside: brings saw-teeth back along the leading edge.
- Propeller plies from rasterised depth: the blades share texels; they came out blotched. Plies run along the chord.
- A softer-than-a-texel edge on the hull cross: its border came out toothed. `soft=2.2 / HSCALE`.

**Decisions that must survive:**
- Jay, 24 Dec: the undersides wear lozenge (paler set of the same five colours, `LOZ_UNDER`), not off-white.
- Orchestrator, on omaka-01.jpg: keep the pale blue rib tapes; rudder white with a plain black cross; cowl gloss black.
- Plywood `PLY = (54, 32, 23)`: lightened for the game's light, don't darken it again. The `.mat` values come from the script, but for
  cowl, engine, hull and wings, as Jay saved them: finishes.py puts those back at its end (acsaved.py).
- No liveries: no named pilot or photograph supported one. The source's blue and white scheme was let go.

**Outside the repository:** the rebuild reads nothing outside the worktree (it imports
`scripts/aces/aircraft/handley-page-o400/finishes.py` and `wartime.py`, `scripts/aces/acmaps.py`, `acjson.py`).
Photographs to look at only: `~/Coding/aces-sources/photos/siemens-schuckert-d4/` (omaka-01.jpg settles the finish);
its `sources.md` was never written by the subagent that fetched them.

**Relief (Jay, 25 December: the normal maps had next to none):** finishes.py paints the hull's joints and pins, the
cowl's seams and rivets, and a grain on the paint, iron and cockpit, with `../../acrelief.py`. The plain tiles had none.
