# spad-s13: where its polishing stands, 25 December 2026

- **State:** branch `polish-spad-s13` (worktree `~/Coding/polish-spad-s13`); 9495ff24 is merged in main (round one
  b6aca39d, round two after it). A plain French default with no ghost markings, amber taped struts, cream legs and
  wheel covers, a cowl in camouflage brown, metal parts on shared materials, linen cockpit walls. One later commit,
  `pieces.py` (a lister, changes no asset), is on the branch only.
- **Rebuild:** `scripts/aces/aircraft/spad-s13/rebuild.sh` from the worktree, nothing else: it runs `plain.py`,
  `cockpit.py`, `finishes.py`, `exhaust_normals.py` (turns the long pipes' inward faces; idempotent), `hinge.py` (sets the elevator back from its hinge behind a groove; idempotent), then through `heavy.sh` `acsurfaces.py build surfaces/spad-s13.py` and
  `acdetail.py build detail/spad-s13.py`, then `acmaps.py --list` (must print nothing). Never edit it while it runs.
  - `finishes.py` classifies only from the ORIGINAL OBJs: on shipped OBJs it says "the parts have their materials"
    and moves nothing. To re-classify after changing `kind()`:
    `git checkout 08c40344 -- 'target/aces/models/aircraft/spad-s13/*.obj'`, then the whole rebuild.
  - Do NOT rerun the 4x upscales of the package skins; `plain.py` and `cockpit.py` only repaint them.
  - The second proving rebuild and `check_aces` were NOT run for round two, nor the audit (round one: 228 checks, 0
    failures; rods on a skin 64 to 7, engine 49 to 5, guns 76 to 4, ribs 38 to 21 degrees, stretched 12% to 7%).
- **27 December: the elevator's leading edge is round** (`hinge.py`, in `rebuild.sh`, which now ends with
  `acocclusion.py spad-s13`). Jay saw a long thin strip along the hinge that stayed put as the elevator moved. The
  package's elevator ended square, in a flat wall lying on the tailplane's own: deflected, its corner swung clear and
  the tailplane's wall stood in the gap. The wall is out of `elevator.obj` (60 faces) and a half-round about the hinge
  is in (256), with its own points, so that the skin's greys stay as they were; the elevator's pivot went up 5.6 mm,
  onto the line midway between the skins, so that the round turns in place. The tailplane keeps its wall, hidden.
  - Tried, and no good: taking the tailplane's wall out alone (the gap then shows the inside of the tailplane's lower
    skin, a pale line); sharing the round's points with the skin's edge or with the caps (the bake leaves the
    two-faced skin unshaded, and a shared point carries the round's shade onto it, 0.57 at the root).
  - The bake that follows also lit the long exhaust pipes, 167 vertexes: their greys were of before
    `exhaust_normals.py` turned them, 0.34 where 0.95 is right.
  - Not run: the whole `rebuild.sh`. `hinge.py` and the bake were each run twice, the second changing nothing.
  - Not looked at: the S.VII's tail, which is the package's too and square at the hinge in the same way. A check of
    every aircraft for faces of a fixed part that lie on its moving part's names, after this elevator, the ailerons
    of the Nieuport 17, the SVA, the Pfalz D.III and the Albatros D.I.
- **28 December: the elevator stands off its hinge, behind a groove** (`hinge.py`, rewritten). The round of
  27 December was as large as the skins are apart, so the elevator's skins ran on into the tailplane's at any angle,
  and Jay saw one sheet that bends where a hinged panel should turn. Now both skins are cut back 10 mm from the hinge
  line, each along its own slope with its paint where it was, and the elevator is closed there by a dark nose
  (`aircraft/common/rubber`): a shoulder down from each skin's edge, a flat forward to the hinge and a half-round about it,
  12 mm in radius at the root and 2 mm at the tip. The tailplane keeps its outline; its wall at the hinge, 20 faces of
  `tail.obj`, is on `aircraft/common/rubber` too, as the groove's other side. The pivot stays where the round put it.
  - Level, the groove is 10 mm wide at the skin above and below, and 6 mm deep at the root, 2.4 mm at the tip. Held
    full over (25 degrees) it closes to 1.5 mm at the root and 7 mm at the tip on one side, where the skin's edge
    stands 3 mm proud, and opens to 16.6 mm and 11 mm on the other. Renders from above, below, ahead and behind, and
    close at the root and the tip, each level and full over both ways: no sky and no inside of the tailplane in it.
  - `elevator.obj` has 848 triangles (564 as converted, 760 with the round): the wall of 60 and 24 slivers along the
    cut are out, a nose of 368 is in, in a second block. `tail.obj` has its 1,844, in a fourth block. The bake after
    it changed 8 greys of the tail and 1 of the rudder, each by 0.01. `check_aces` 235 of 235.
  - At the tip the tailplane's lower corner is cut away, so the round would stand out past it (the round of
    27 December did, by 2 mm): the nose ends flat there, in the hinge's plane.
  - `hinge.py` reads the elevator as converted and refuses one that holds the round:
    `git show 34d19764^:target/aces/models/aircraft/spad-s13/elevator.obj` is the converted one.
  - Not run: the whole `rebuild.sh`. `hinge.py` and the bake were each run twice, the second changing nothing.
    Not seen in the game. Not changed: the ailerons and the rudder, whose skins stop 5 mm and 7 mm from the wings
    and the fin as modelled.
- **Left to do, worst first:**
  2. Manifold bends faceted: the mesh is coarse (normals are already shared); needs subdivision, not smoothing.
  3. Underside still a little grey of the photographs' cream (GRIME is now 0.3; lift `PALE`/`LINEN` in `plain.py`).
  4. Dark flecks on the belly behind the legs, and a dark smudge by the exhaust on the fuselage side: package paint;
     paint out in `plain.py`'s `fuso()`.
  5. Strut bindings every 32 cm (`BANDS` in `finishes.py`); real struts have 3 to 5. Tape still reads rather white.
  6. Tailplane trailing edge irregular; upper-wing roundels soft (package resolution).
  7. Cockpit walls still faintly blotched in the tan floor and wall islands (dentro now lays `linen` wear, not `wood`).
  8. Propeller not yet compared with the photographs (dark brown, satin). No close photograph of the instrument board.
- **Tried, and no good:** inpainting the wing stripe and number by box (smears the camouflage: mask the markings' own
  colours only); recolouring all white to blue in the cockades (blue rim on the white underside: centres only);
  wheel mud at the default reach and amount (covers and legs speckle like concrete: keep `reach=1.0, amount=0.45`);
  smoothing the manifold's normals (already shared); mid-grey tape (reads white in the viewer's sun).
- **Decisions that must survive:** default is a plain French machine; `rickenbacker` keeps the 94th's hat, 1, serial
  and wheel star whole; `luke` keeps American roundels (its no-op `AMERICAN_WINGS` step stops it wearing the
  default's); `guynemer`, `fonck` as before. Cowl painted in camouflage, never pale yellow or orange (all five
  photographed machines). `fuso_glass.mat` roughness 0 as Jay saved it (a MATERIALS rule keeps it). No `ai.lst` or
  `aircraft.json` change. Nothing made for this aircraft goes into another: ask Aircraft why.
- **Outside the repository:** `~/Coding/aces-sources/spad13/up/`: the package upscales, and what the rebuild writes
  and reads there: `FUSO_bare.png`, `ALI_bare.png`, `FUSO_bare_ultrasharp-4x.png`, `ALI_bare_ultrasharp-4x.png`,
  `DENTRO_plain.png`, `DENTRO_plain_ultrasharp-4x.png`. Shared `aircraft/common/` in the repository.
  Photographs (to look at only): `~/Coding/aces-sources/photos/spad-s13/` with `sources.md`. Pictures:
  `~/Coding/aces-sources/pictures/spad-s13-08c40344/` (before), `spad-s13-fe27a129/` (round two).
- **Metal and canvas (Jay, 25 December):** `acnose.py` puts the fuselage sheet's cowling, panels and radiator ring on
  `nose`, a material of their own (rebuild.sh runs it last); `fuso` is the canvas. Tune `nose.mat` and its liveries'.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py spad-s13`, as rebuild.sh ends now: 112,105 triangles to 85,439 in all its
parts, the airframe's 73,537 to 52,227. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 570 pictures before and after: 129 pixels of 394 million differ, none in patches and none of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 5,033 triangles: 112,105 to 90,472, where the thinning before left 85,439. Thinned from the OBJs of
462087e0. Looked at old against new from 2,583 places round all that went, 0.5 to 4 m off: 286 pixels of 2,179 million
differ in all the 3,153 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January: relief and gloss.** `relief.py`, which rebuild.sh runs last, makes `ali_norm`, `fuso_norm` and `stab_norm`
(PNG, 2048, right at `roughness 1`), the four specularmaps (reflectance 0.04, gloss in alpha) and the materials of all
five schemes, and shades each scheme's skin once (`relief.json` is its stamp). A second run writes the same bytes.
- **Wings:** 25 ribs a side above and 21 below, two spars, sag by the fleet's measure (3.6 mm in a 0.38 m bay, by bay
  width: 1.5 mm here), ailerons on the upper wing alone, their hinge lines left open. Texels that two surfaces wear
  take only what is true of both (`worn.py`): no rib differs and no rim is left out on any of the four surfaces.
- **Tail:** six ribs a side on the tailplane and elevator, four on the rudder, whose tapes stand at 0.35 of the
  wings', as the photographs show them faint. The old tail map was read at `roughness 2.5`, deeper than the measure:
  the tail's contrast falls a little for it (10.1 to 9.5 from near), where the wings' rises (7.2 to 9.4).
- **Fuselage:** sides taut and dead smooth. Above the upper longeron the decking has its flats, two a side where the
  sheet draws them without steps, and the tacks under the longeron; none on the headrest fairing. The sun's highlight
  along the decking now stands in bands on the flats: in a side view they cross the top of Luke's 26.
- **Cowl:** every panel is painted (photographs: none bare), so no `surface "metal"`. The five `nose` materials share
  `fuso_norm` and one `nose_spec`: gloss 100 under a broad cloud, half at the joints, no fine noise. The joints and
  rivets are read from the unshaded skin and kept in `cowl.png` beside the script, as a shaded skin reads otherwise.
  `nose-fonck_spec` and `nose-guynemer_spec` are gone.
- **One dope, one value:** `ali`, `fuso` and `stab` at specularity 3.25 (`stab` was 1.25); `nose` at Jay's 2.79 in all
  five. His saved `nose` (roughness 3.15) and `nose-fonck` (2.75, specularity 2.65) were for the old maps: `acsaved.py`
  no longer keeps them, as the new maps are right at roughness 1. `exhaust` and `strut` stay as he saved them.
- **Not done:** three of the five flats a side; wheel covers, legs and the stern panel wear plain paint with no
  relief of their own; the painted panel by the cockpit ends with the `nose` material; a pebbled patch in the cowl's
  paint, seen in shade, was there before. Looked at in 33 pictures before and after, each at native size; not flown.
