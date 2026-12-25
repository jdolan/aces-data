# fokker-d8: where its polishing stands, 25 December 2026
- **State:** branch `polish-fokker-d8` (worktree `~/Coding/polish-fokker-d8`), last handed over at `fda29552`; `0470812e` was
  merged before it. Dark printed fabric in bolts, narrow full-depth fuselage cross, even olive cowl, grey-green steel tubes,
  honey propeller and skid, Spandaus in gun steel, pilot inside the coaming. Only one close view of `fda29552` was looked at.
- **Rebuild:** `ACES_PYTHON=<python> heavy.sh bash scripts/aces/aircraft/fokker-d8/rebuild.sh` gives the tree at `fda29552`
  (finishes.py, acsurfaces build, acdetail classes, acdetail build, acsurfaces mats, acborrow.py, `finishes.py --guns`,
  acocclusion.py). **Do NOT run `convert.sh`:** it stops at `fokker-dr1/casting.mat` not found, after it has already rewritten
  the OBJs, the `.mat`s and `aircraft.json`. If it is run, `git checkout -- target src`. A conversion also drops the Spandau
  paragraph from `target/aces/docs/models-fokker-d8.txt`: restore that file from git afterwards.
- **Tree and scripts disagree:** convert.py holds three changes that were never built: skins softened by a texel
  (`gaussian_filter` after `bake`), the rudder's cross at 0.86 of its depth, and the clean paint's mottle at 0.025.
- **Left to do, worst first:**
  1. convert.py `copy_materials()` and the Dr.I reader (line ~389) strip a material's path and expect a `.mat` in the Dr.I's
     folder. Keep a donor's shared material (`materials/...`, `aircraft/albatros-d3/...`) under its full name, or skip it.
     Then reconvert, which builds the three changes above; look at the rudder's cross and the lozenge's edges.
  2. Cockpit (#1342): only the alloy wall was dulled (`finishes.py bulkhead()`), not looked at from the seat. Firewall,
     frame not centred, the wall strip are untouched.
  3. Guns read near-black from the seat; the jackets keep the D.III's flat cut-out (the audit's "4 of the guns'").
  4. Propeller: plies regular stripes; the new finer, paler ones (PLY 0.017) were not looked at.
  5. A pale glint patch on the cowl's top near the nose (view 05 of `fokker-d8-0470812e`, right of the strut's foot): cause
     not found; look in `fuselage_spec.png` there.
  6. A second `rebuild.sh` changed occlusion shades by 0.01 and the skins' JPEGs by a few bytes; not proven to settle.
  7. Audit lines left: spring and tail read white (rudder is white by its marking); 29 rods without grain (painted steel);
     propeller-hub 4.2 mm off its axis (untouched).
- **Tried, and no good:** the AEG propeller's grain relief on this propeller (pale flecks along the blades: its charts are
  slivers; the normal map is flat on purpose); `acdetail` wear or relief on the cowl (white chips, stone); gun steel lighter
  than (30, 31, 33) (reads as grey casting); the wing's underside in olive from the replicas (Jay said no); editing a
  recipe's MATERIALS while a build runs.
- **Decisions that must survive:** the wing is **pale blue underneath, Jay's choice** (24 Dec), though replicas are olive
  there: `WING_UNDER` in convert.py. The wing was plywood: **no ribs**. Hardness 1.0 on the skins is Jay's saved value; a
  skin's `specularity` is computed by acdetail, not saved. Tubes dark grey-green as Trento's; cowl painted olive, glossy;
  fuselage cross narrow-armed and the side's whole depth, as E.V 138/18. Liveries (`jasta6`) kept whole.
- **Outside the repository:** `$ACES_SOURCES/fokker-d8/fokker-d8.zip` (`~/Coding/aces-sources/fokker-d8/fokker-d8.zip`), which
  convert.py reads; photographs and their `sources.md` in `~/Coding/aces-sources/photos/fokker-d8/`; pictures in
  `~/Coding/aces-sources/pictures/fokker-d8-{08c40344,3d5ecad6,0470812e,fda29552}/`. Inside the repository but not its own:
  the Dr.I's built folder (cockpit), `aircraft/aeg-g4/metals.py` (propeller, skid), `acgunmetal.py`, `acborrow.py`.
