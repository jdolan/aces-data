# bristol-scout: where its polishing stands, 25 December 2026
- **State:** branch `polish-bristol-scout`, worktree `~/Coding/polish-bristol-scout`. 2f7dc9da is the last built hand-over (rounds 1, 2a, 2b are in main; check that 2f7dc9da is). 1081460a on top adds one helper script only. It looks: even pale cream linen with faint ribs, a riveted satin cowl, honey struts with black sockets, cane wing skids, steel-and-walnut Lewis guns; liveries default (A1789), khaki, 1264 (RNAS, Union flags).
- **Rebuild:** `bash scripts/aces/aircraft/bristol-scout/rebuild.sh` from the worktree's root: finishes.py, panels.py, acsurfaces build, acdetail classes, acdetail build, acsurfaces mats, then it puts back every `.mat` that changed (Jay's saved values). The whole rebuild was never run twice end to end to prove it idempotent; finishes.py alone was (second run: "the parts have their materials").
  - finishes.py moves faces by the SOURCE's texels, so it changes nothing once the parts are moved. To change a rule in it, first restore the OBJs of 08c40344 (`git checkout 08c40344 -- 'target/aces/models/aircraft/bristol-scout/*.obj'`), or use `oncopy.py` beside it while a build is queued.
  - Do NOT rebuild or delete `lewis3.*` in the Scout's folder: no part of the Scout wears it now, but the Breguet 14's and the O/400's guns wear `aircraft/bristol-scout/lewis3` by name. It has a `{}` MATERIALS rule so that `acsurfaces mats` passes.
  - `acweapon.py` (shared, Aircraft's) cuts guns from the Scout by material `bristol-scout/lewis3`; the Scout's guns now wear gunsteel and walnut, so a rerun finds no faces. Aircraft has noted it; not fixed.
- **Left to do, worst first:**
  1. Lower wings' undersides near the roots: grey mottle in shade. It is acdetail's rotary oil and down-facing grime (detail/bristol-scout.py: oil=0.2, GRIME=0.2); try oil=0.1 or `grime` per region.
  2. Aluminium fuselage panels still a little clouded, and read paler than the cowl in sun: panels.py METAL (112) and acdetail's wear on the `aluminium` class; the cowl's own tile is (92,94,95).
  3. The side Lewis and its mounting are retextured only. Hawker's 1611 (photos: raf100.jpg, period-hawker-1611.jpg) has a tube strut near the muzzle and a bracket on the upper longeron; the model has a blocky bracket. Needs geometry. The gun is on the port side slanting outward, as Hawker's: keep it (1264's is starboard, straight ahead).
  4. Lewis pans smooth (no flutes), guns near black in shade: shared `materials/gunsteel`; an own gun picture would cure it.
  5. Wheel covers: a small square facet low on each (geometry from acround.py's re-mesh or the source's valve patch).
  6. propeller-hub.obj: round parts 1.6 and 2.4 mm off axis (the audit's shape line); acaxes.py untried.
  7. Pilot's torso ends in a cut edge above the decking: the shared pilot, not the Scout's files.
  8. The audit counts 22 rods with no grain: they are wires and steel, rightly.
- **Tried, and no good:** lowering GRIME, WEAR, FADE, DIRT and oil to cure the linen's yellow-brown clouds (they were painted in the source; `linen()` in panels.py cures them); a per-file scale for the propeller's picture (hub and blades fought over it); deleting lewis3 (others wear it); zoom 0.22 in shot.sh for the nose (too close).
- **Decisions that must survive:** `.mat` values Jay saved (bristol1 roughness 2, hardness 1, specularity 3.25; bscoutcp 2/1/2.75; lerhone-9c 2/1/3.25; glass, dial, brass and ringsight roughness 0): rebuild.sh restores them. From the photographs (photos/bristol-scout/sources.md): ribs hardly stand (RIBS * 0.5 on wings and tail, * 0.4 on the rudder; fabric detail 2.5); linen a pale cream (226,216,186); cockpit wood pale, not red; struts honey with black sockets; skids cream cane; cowl bare satin aluminium with a lap joint and rivets. Orchestrator: "1264 is a delight".
- **Outside the repository:** `~/Coding/aces-sources/bristol-scout/up/` (Bristol1.png, Bristol2.png, BScoutCp.png, Lerhone-9C.png and the other upscaled source textures); `~/Coding/aces-sources/bristol-scout/dl/Bristol-Scout/Models/` (the .ac model, and `Liveries/Bristol1_late.png`, `Bristol2_late.png` for khaki); panels.py writes `build/aircraft/bristol-scout.work/` (git-ignored) which the surfaces and liveries recipes read; photographs in `~/Coding/aces-sources/photos/bristol-scout/`; pictures in `~/Coding/aces-sources/pictures/bristol-scout-2f7dc9da/` (before: `bristol-scout-08c40344/`).

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py bristol-scout`, as rebuild.sh ends now: 41,696 triangles to 36,235 in all
its parts, the airframe's 28,476 to 24,009. Triangles are only taken out, those that each part hides itself; no corner
is moved. Looked at in 561 pictures before and after: 3 pixels of 388 million differ, none in patches and none of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 542 triangles: 41,696 to 36,777, where the thinning before left 36,235. Thinned from the OBJs of 462087e0.
Looked at old against new from 3,570 places round all that went, 0.5 to 4 m off: 6 pixels of 2,855 million differ in all
the 4,131 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.
