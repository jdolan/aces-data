# gotha-g5: where its polishing stands, 25 December 2026

- **State:** polish-gotha `8b822404`, merged to main. Night lozenge over a clean skin, chipped and oil-wept nacelles, a
  plywood cockpit with a dark board and white-faced German dials, black Mercedes engines. The best it has looked, but
  the engines are flat colour and the cockpit's small dials are copies.
- **Rebuild:** from a clean checkout, `scripts/aces/aircraft/gotha-g5/rebuild.sh`, twice; the second run must leave
  `git status` clean. Then `acmaps.py --list` (silent) and check_aces. NOT proven: the whole rebuild.sh has not been
  run since it began calling engine.py and cockpit.py (each was run twice alone, same output), nor check_aces since
  4a0e1ab5. Must not be rebuilt: `guns.*` and every `.mat` but `texture.mat` (acsurfaces/acdetail remake them
  differently; rebuild.sh puts them back from git: keep that line). cockpit.py and engine.py edit `gotha-g5.obj`
  and the swatch sheets in place and print "0 faces" on a second run.
- **Left to do, worst first:**
  1. The pilot's forearms pass into the board's return (`panel` faces, x 4.15..4.35; board face x 4.346, switch boxes
     x 4.09..4.40, yoke x 4.11..4.17). Aircraft's: cut the return to x 4.30 or move the board 15 cm forward.
  2. Engines (`engine.jpg`, seven flat swatches; faces in wing-left/right.obj): no painted detail, a dark shape in
     shade; curled exhaust stubs where the real G.V has one collector pipe. Cure: unwrap the engine onto its own sheet.
  3. Five Benzin dials and two oil dials share one face each (`selector`, `man`): a gauges sheet and re-pointed UVs.
     The names on the smallest dials are a blur; the switch box and the four-holed disc are flat grey.
  4. Plywood (`PLY` in cockpit.py) is honey-warm; references say a paler birch. No colour photograph of a Gotha's
     inside was found.
  5. A thin pale blue rim on the nose gunner's ring from the pilot's eye; lozenge soft close up (124 texels/m);
     possible shin and coat-hem poke-throughs of the crew, unconfirmed.
- **Tried, and no good:** new UVs laid over the wood or gunsteel swatches of the atlas (struts.py/metals.py pick
  faces by those rects and steal them); the skin recipe without `rewooded=True` (overlap check fails); shared
  aluminium on the wing tank (white noise; casting instead); copper or bright colours on the engine (toy-like, and
  the photographs show none); pale cast-metal camshaft housing (chalky; it is black enamel); white-on-black dials
  (the wartime photograph shows white faces); mirrored weathering on the top deck (`mirror=False` now).
- **Decisions that must survive:** the serpent and chevrons stay sharp on the default livery (Jay). The side
  window's clouds are the glass's reflection, meant. The gun tunnel in the belly and the brown wall seen through it
  stay exactly as they are. The brightness is the viewer's, not the paint's. Dials black on aged white
  (`PAPER`/`INK`, cockpit.py), German names (Umdr., Höhe km, Benzin, Öl, Kompass, km/h); Jay saw the white-faced
  picture and did not object, but never said yes: black is those two constants swapped. Engine colours from the
  photographs: black cylinders, camshaft housing and pipes, browned steel rocker gear, cast aluminium crankcase.
  `aircraft.json` and `model.cfg` untouched by me.
- **Outside the repository:** `~/Coding/aces-sources/gotha-g5/dl/x/Gotha-G-V/Models` (surfaces recipe's
  SOURCE) and `$ACES_SOURCES` = `~/Coding/aces-sources` (repaint.py, jobs.py);
  `~/Coding/aces-sources/tools/pictures/heavy.sh`; `~/Coding/quetoo/src/tools/.venv/bin/python3`.
  The font is in the repository (`target/aces/ui/fonts/LibreFranklin-SemiBold.ttf`). Photographs, looked at only:
  `~/Coding/aces-sources/photos/gotha-g5/` with `sources.md`. Pictures: `pictures/gotha-g5-8b822404/`.

# Handover: gotha
