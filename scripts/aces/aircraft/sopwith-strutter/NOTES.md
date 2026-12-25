# sopwith-strutter: where its polishing stands, 25 December 2026

**State:** branch `polish-sopwith-strutter`, last pass after `b1c0cb67` (roundels' blue true, cockpit wood dark ply, cream wheel covers, a redder propeller) (worktree `~/Coding/polish-sopwith-strutter`), handed to
Aircraft. Engine, guns, struts, wires, wheels and cockpit wood have materials of their own, the cowling is dull bare
aluminium, the frame lines are soft: clearly better than the old main, not yet the N.28. Pictures:
`~/Coding/aces-sources/pictures/sopwith-strutter-b1c0cb67/`; before: `sopwith-strutter-08c40344/`.

**Rebuild** (about 8 minutes; one command does it all, in order: mgg8.py, seams.py, acsurfaces, acdetail, acweapon,
metals.py, acocclusion):
`ACES_SOURCES=$HOME/Coding/aces-sources ACES_PYTHON=$HOME/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh bash scripts/aces/aircraft/sopwith-strutter/convert.sh`
- Don't run `metals.py` alone after changing how it lays faces: the faces have moved already, so it only rewrites the
  textures. A change of laying needs the whole convert.sh.
- `seams.py` must run once, after mgg8.py and before `acsurfaces.py build`; it keeps a digest in
  `build/aircraft/sopwith-strutter.work/seams.json` and does nothing to skins it softened already.
- The values in `metals.py` FINISH and in `surfaces/sopwith-strutter.py` MATERIALS must stay the same, pair by pair.
- The proving second convert.sh was not run on b1c0cb67; check_aces was not run on it either (both passed on 621005a8,
  check_g_aces on 41bc448b).

**Left to do,** worst first:
1. Cockpit: no instrument shows from the eye: the source's three dials lie at up 0.33 on a board at x 2.5, 0.43 m below
   and 0.42 m ahead of the eye (about 45 degrees down), under the coaming. A board raised to up ~0.52 needs `PANEL` in
   spec.py (mgg8.py `panel()` builds one) and a look from the seat; not tried. The woodwork is now the dark ply `cabin`.
2. Geometry: the Clerget's pushrods are square sticks; one tail control wire ends short of the fuselage skin (view 05,
   near 1568,1174 of 3840x2160). Try `aircraft/fokker-e3/wires.py`.
3. Flying wires read as thick black cord in shade (shared casting); the propeller lacks its tips' brass sheathing.
4. The wings' khaki (80,68,40) is browner than the fuselage's (72,72,56); the upper wing's paint is soft toward the
   leading edge (the source's 110 texels/m); wheel covers are all cream (the RAF Museum's are half red, half white); no second livery.
5. Audit leftovers: 3 engine parts on the fuselage skin (the cowl cheeks' rims), 0.01 m2 of the tail reads white.

**Tried, and no good:** shared `gunsteel` on the Vickers (flat light grey) and on wires (thick black cord); shared
`casting` on the crankcase and undercarriage legs (white in the sun); spruce on the centre-section struts (they are
metal tube); `fabric` detail at 6.0 (a smeared weave: 3.0 now); rib `ridge` at full scale (dark bands: 0.5 wings, 0.33
tail); cowl aluminium at colour 86, hardness 1.5 (white); judging the wing tops' colour from a render (they are dark
khaki in the skin; the sun lightens them).

**Decisions that must survive:** photographs settle these. Cowling and nose panels bare dull aluminium (both originals,
`lebourget-4.jpg`, `brussels-nose.jpg`; only the RAF Museum reproduction paints them: Jay has not said he prefers
paint). Centre-section struts dark painted metal tube; interplane struts varnished wood; propeller red-brown mahogany.
Default serial A.8226 stays. `.mat` values come from the recipes, none saved by Jay in the viewer.

**Outside the repository:** the source model `~/Coding/aces-sources/sopwith-strutter/sopwith_1_12_strutter.glb`
(spec.SOURCE, under ACES_SOURCES); photographs and `sources.md` in `~/Coding/aces-sources/photos/sopwith-strutter/`
(36, read by no script). `metals.py` imports `scripts/aces/aircraft/aeg-g4/metals.py`: a change there changes this.
