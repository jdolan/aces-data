# ansaldo-sva5: where its polishing stands, 25 December 2026

**State:** branch `polish-ansaldo-sva5`, last pass 25 Dec (see `git log`). Amber varnished plywood with pinned joints
and a glossier varnish, clean cream linen with little shade, black struts, bare aluminium nose with open louvres, a
walnut board, sharp roundels on a 4096 sheet, and 11721's Lion of St Mark as the livery `serenissima`. Fixed in this
pass: louvres (dark openings), undersides' mud and grime, the package's lion no longer shows in the plain skin's relief,
the deck's wool, the ribbons' yellow lines rounded, the board all walnut, a propeller painter of its own in finishes.py
(the AEG's changed; propeller.jpg and .mat match main).

**Rebuild:** one command, `scripts/aces/aircraft/ansaldo-sva5/rebuild.sh` (finishes.py, plywood.py, cockpit.py board,
acsurfaces build, acdetail classes and build, cockpit.py glass; the heavy steps go through heavy.sh).
- `finishes.py` moves faces only on OBJs that still wear the skin. To add or change a rule, first
  `git checkout 08c40344 -- 'target/aces/models/aircraft/ansaldo-sva5/*.obj'`, then run rebuild.sh.
- Never edit rebuild.sh while it runs (bash dies half way and acdetail is skipped without a word).
- The second rebuild that proves the first, check_aces and the audit were not run after the last pass; no blind look.

**Left to do, worst first:**
1. Cockpit from the seat (`views.sh` cockpit picture): the coaming and frame are bare grey aluminium and the board is
   walnut with three dials; no leather rim, switches or wiring. Photographs of the cockpit are thin (sources.md).
2. Belly and top deck are smeared from the side charts; free sheet space at 2048 scale: rows 0-110, and x 24-790, y 1690-2040.
3. Upper-wing tank is plain casting; wing and tailplane ribs read as soft bands in the sun; the wings' undersides are a
   little grey-brown (lower `grime`, or SHADE, in `detail/ansaldo-sva5.py`).
4. A glossier amber was done through the class (plywood spec 0.5 in surfaces recipe); Jay may want more.
5. No blind second look was made.

**Tried, and no good:** a bilateral blur for the linen (erased the wings' outlines); `upscale.py` for 4096 (caps at
2048: use `aircraft/upscale4096.py`); ridge 0.33 on the fin and rudder (still banded; 0.12 now); finding the lion's
field as "the largest red pieces" of the whole sheet (they are the wings' red tips: mask to the fuselage first); closing
the field's hole by red alone (the lion's wing touches the yellow edge: fill red | yellow); a grain relief on the plywood class (it broke the deck's highlight into wool: `grain=0.0`); the package's picture as the source of the skin's relief and grime (it carried the lion's stains into the plain skin: classes `ribbed`, `plywood`, `metal` take detail 0 and grime 0).

**Decisions that must survive:** `texture.mat` hardness 1, specularity 3.25; `interior.mat` hardness 1, specularity 1.25
(Jay's, from the viewer). Photographs: struts and undercarriage gloss black, wheel covers cream, plywood amber
(142,84,36), nose bare aluminium, propeller red-brown, S.V.A. in dark blue on the plain machine, rudder ribs as lines.
The lion livery stays, as its own livery, default plain. Its ABOUT names no pilot.

**Outside the repository:**
- `~/Coding/aces-sources/sva5/dl/x/Ansaldo-SVA5/Models/texture.png` (the package's skin; and the package's model, read by acsurfaces)
- `~/Coding/aces-sources/sva5/up/texture_4096.png` (its upscale; rebuild.sh makes it if missing, upscayl-standard-4x)
- `~/Coding/aces-sources/sva5/up/texture_plain.png`, `texture_serenissima.png`, `panel_plain.png` (written by plywood.py and cockpit.py)
- `/System/Library/Fonts/Supplemental/Arial Bold.ttf` (the S.V.A. lettering)
- `~/Coding/aces-sources/photos/ansaldo-sva5/` with `sources.md` (27 photographs; to look at only)

**Relief (Jay, 25 December):** `relief.py`, after acdetail in rebuild.sh, gives the plywood, the nose's aluminium, the
cowl, the cockpit and the airscrew theirs where the maps were flat; the cowl's roughness is 1 (at 0 nothing showed).
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on the
  wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py
  ansaldo-sva5 aileron-left aileron-right` took the walls out (39 and 40 faces) and laid a half-round about each hinge
  (304 faces each), with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges moved
  half a millimetre. Before it, `ailerons.py` gave each aileron the skin that FlightGear's model keeps in the wing's
  object: three triangles of the underside behind the hinge, 46 cm of it, and on the right three of the top's by the
  tip. They stood still in the wing while the aileron turned, and left a hole in it that showed the sky. The occlusion
  is baked again. After a conversion: `ailerons.py`, then `achinge.py`, then `acocclusion.py`. Checked in renders with
  the ailerons held over each way, from above and below, and by `check_aces`; not in the game. The hit boxes are as they
  were.
