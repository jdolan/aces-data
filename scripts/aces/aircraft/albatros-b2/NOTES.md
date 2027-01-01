# albatros-b2: where its polishing stands, 25 December 2026

- **State:** `polish-b2` @ `180201de` (worktree `~/Coding/aces-data-b2`), merged to main by the Orchestrator. Clean cream
  linen with faint ribs, plain varnished plywood, a grey riveted nose, pale radiator slats, an engine by part; a blind
  reviewer still calls it "far" from the N.28. Pictures: `~/Coding/aces-sources/pictures/albatros-b2-3037bb2b+/`.
- **Rebuild:** `scripts/aces/tools/heavy.sh scripts/aces/aircraft/albatros-b2/rebuild.sh` from the
  worktree's root (about ten minutes: run it in the background). It is idempotent: a second run changes nothing. It
  works on the SHIPPED OBJs in place, so never start again from the source model: `finishes.py`, `shared.py`,
  `smooth.py`, `nose.py` and `propeller.py` only move faces that are still on their old materials. `propeller-hub.obj`
  is written from nothing by `propeller.py`. The instrument and glass `.mat` and the interior's maps are restored from
  git at the end, on purpose: acsurfaces would overwrite them.
- **Left to do**, worst first (a last pass on 25 Dec fixed the underside's ticks, the leading edges, the crosses, the
  camshaft cover's white and the blue windscreen, each seen in a picture):
  1. Louvres: two pale and two dark ticks each side of the nose. They are the scoops' top and bottom end caps (faces
     about x 2.72..2.86, up -0.16 and 0.08, |z| 0.43), not holes. Cure: remodel the scoops as pressed ovals. Dropped
     for now: modelling, and small at a game's distances.
  2. Small pale dabs along the lower wing's leading edge underneath, from close: the top rows of the under side's part
     of the sheet still hold short bars. Cure: plain cloth over the part's last dozen rows in `crosses.py tint()`.
  3. Cowl hatch is a drawn circle, joints hairlines; radiator reads as a roller blind; brass carburettors mottled;
     exhaust stubs fuzzy (the copper's maps).
  4. Cockpit: board blurred, dials small (they are the model's own faces at their real size), coaming speckled. Tyres
     polygonal. No second livery. The windscreen still takes a pale sheen from the sky at its foot.
  5. A cloth part lies on the sheet's wood swatch (a boomerang shape, lower middle of the sheet): which part, unknown.
  6. Not mine: struts varnished orange; Malmen's Sk 1 has grey ones. Jay's to decide; kept varnished.
  The dark wavy lines on the lower wing's upper side are the bracing wires' shadows, not paint.
- **Tried, and no good:** a rib set's `strength=` past the limit (byte-identical maps: `RIB_LIMIT` is the control);
  `oil=` and `exhausts=None` against the underside ticks (they were acdetail's MUD, thrown up by the wheels: `WHEELS = []`); painting the sheet's ground to cure the ragged leading edge alone (the roll was on three rows of texels: `leading.py`); blending the sheet to cure cloudy linen (the cause was
  acdetail's grime: `GRIME = 0.2`); painting the belly on the sheet (its faces have no area there: it has its own
  material `belly`); moving the "louvre" faces of `texture` low on the nose to the cowl (they are the wing-root strip);
  closing the scoops' "gaps" (a rounding crack, 0.1 mm); shared aluminium, casting or copper for a new part without a
  `pick` (the "as it was once" lines in `shared.py main()` swallow them on the next run).
- **Decisions that must survive:** `texture.mat` roughness 2, specularity 3.25 (Jay's). `RIB_LIMIT = 16`,
  `GRIME = 0.2`, `PATCHES = 0`, `WHEELS = []`. Colours after Malmen's Sk 1 "04", Vienna's HGM machine and Krakow's B.IIa
  (`~/Coding/aces-sources/photos/albatros-b2/sources.md`): cream linen, plain plywood, pale grey nose, mid grey legs and
  wheel covers, rust-brown stubs, pale radiator. Observer's seat origin x 0.70622 in `aircraft.json`.
- **Outside the repository:** `~/Coding/aces-sources/albatros-b2-up/texture.png` (the upscaled sheet, read by
  `crosses.py`), `interior-orig.jpg` and `panel-orig.jpg` there (read by `interior.py`); Python at
  `~/Coding/quetoo/src/tools/.venv/bin/python3`. `nose.py` imports `scripts/aces/acpainters.py`.

# Handover: albatros-b2 (paused 24 Dec by the Orchestrator)

Worktree `~/Coding/aces-data-b2`, branch `polish-b2` (main merged in, WIP commit on top). Not reviewed, not pushed.
- Done: `aircraft/albatros-b2/finishes.py` (parts to materials) then `shared.py` (shared metals, wrapped cowl, spruce struts), before acleather's mark; the sheet upscaled to 4096 (`upscale4096.py ... remacri-4x` into `~/Coding/aces-sources/albatros-b2-up/texture.png`) and `crosses.py` (redraws the crosses, seeds the 4096 diffuse); maps rebuilt at 4096 with the shared rib strength.
- Rebuild order: finishes, shared, upscale, crosses, `acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`, then `git checkout` the instrument and glass `.mat` and interior files that it resets.
- Half done: the last rebuild (cross windows no longer take the metal's colour) is not yet looked at. Check the grey patch above the tail cross is gone (`shot.sh ... "45 20 0.3"`).
- Still wrong: cowl too bright and furred; radiator honeycomb unchecked from close; ~385 wood faces still red; hub blur; saw-toothed trailing edges (smooth curves rib to rib); cockpit board and bulkhead; fabric is smoothed by the upscale; wheels tyre/cover split; no audit "after", no `check_aces`, no MB figure yet.

**30 December: baked afresh and thinned.** The shipped occlusion was older than the model, so `tools/aircraftfu/convert/acocclusion.py`
ran first; from a few metres it looks as it did. Then `tools/aircraftfu/convert/acthin.py albatros-b2`, as rebuild.sh ends now: 66,667
triangles to 60,843 in all its parts, the airframe's 35,592 to 29,874. Triangles are only taken out, those that each
part hides itself; no corner is moved. Looked at in 684 pictures before and after: 15 pixels of 473 million differ,
none in patches and none of sky through the skin; from 49 places of the seat and the sights, 3 pixels of sky in 4050
pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to change anything earlier, bring back the
OBJs from 718e1778. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 767 triangles: 66,667 to 61,610, where the thinning before left 60,843. Thinned from the OBJs of 718e1778.
Looked at old against new from 2,026 places round all that went, 0.5 to 4 m off: 1 pixel of 1,873 million differ in all
the 2,710 pictures, none in patches, no pixels of sky through the skin; from the seat, 3 pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January 2027: relief and gloss.** `relief.py`, last in rebuild.sh (its docstring says what it draws), on
`aircraft/albatros.py` as the other Albatroses and on `aircraft/worn.py` for the cloth's rims. Not run through the
whole rebuild.sh; seen in the viewer alone, not in a game.
- **Fuselage:** six rings, one at each whole metre along x (`RINGS`), each right round: sides, deck and underside.
  The author ruled the left side's joints there (within 2 cm) and the right side's 0.39 m out of step, so the two
  could not meet over the deck; all of his are taken out of the colour (`HIS`) and the rings drawn anew, softer over
  the crosses. Krakow's B.IIa has butt joints about that far apart (0.7 to 1 m, judged from one photograph taken at
  an angle: no station is measured from it), nailed either side, and nails along the longerons: so a joint with its
  pins where the deck meets each side, and a row of pins along the lower longeron. The plywood between joints is
  flat, one gloss a panel by its place (the deck's two halves are one board), the grain in the colour alone.
  `albatros_joints.py albatros-b2`: 38 ends, 4 "loose", all on the longerons' joint at x -2.65 and -2.86, where the
  tail's pieces of the sheet begin; looked at there in the maps, the line runs on unbroken.
- **Underside:** `belly` is a tile of a metre (u is x): 512 now, with the ring at its edge and its pins, so the rings
  go right round. Its pins are 1/28 m apart, the sides' 35 mm by the arc: they do not meet pin for pin at the chine.
- **Wings:** ribs where the model has them (its upper sides are modelled with the sag, 13 mm from crest to trough, a
  rib each 0.4065 m from 0.394 m out; fitted, `RIBS`), where acsurfaces' comb stood every 0.30 m at no rib. The sag is
  the D.III's by the bay's width; on the wings' upper sides behind the front spar the map adds a third of it
  (`MODELLED`) to what the model has. Spars and the tail's ribs are by eye; no photograph shows the tail's.
- **.mat values that changed from the saved ones:** `texture`, `texture_fuselage`: `roughness` 2 to 1, which the
  decision above ("roughness 2, Jay's") forbids: the fleet's brief asks for maps that are right at roughness 1, and
  these are made for it. `specularity` stays 3.25 on all three. `belly` as it was. `texture_wood.mat` wears no face
  and is left alone.
- **The sheet's maps are 2048** (the brief's most), under a diffuse of 4096: `texture_norm.png` (was a 4096 JPEG),
  `texture_spec.png` (was 4096).
- **Metal, judged:** `nose` stays bare (`surface "metal"`): Malmen's Sk 1, which the colours follow, has a bare
  aluminium nose bowl and dull bare decking; Krakow's painted bowl is a later repaint. `alloy` stays bare: radiator
  slats (84% of its area; Vienna's are bare aluminium), crankcase and castings. `cowl` is mixed and keeps its flag
  for now, to be decided: the tank and pipe over the centre section are bare (1408 of 1786 faces, 0.54 of 1.27 m2,
  43% of its area), but 158 faces, 0.55 m2 (43%), are the end faces of the tailplane, the fin and the wings inside the
  hinge gaps, which are cloth or painted tube, and 220 faces, 0.18 m2, small covers on the fuselage.
- **To tune again:** bring back `texture.jpg` from main's parent of this change and delete `relief.json`, or the skin
  is shaded twice.
