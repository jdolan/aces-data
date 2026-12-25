# ansaldo-sva5: where its polishing stands, 25 December 2026

**State:** branch `polish-ansaldo-sva5` at `fa6da52c` (worktree `~/Coding/polish-ansaldo-sva5`), handed over. Amber
varnished plywood with pinned joints, cream linen, black struts, bare aluminium nose, sharp roundels on a 4096 sheet,
and 11721's Lion of St Mark as the livery `serenissima`. Pictures: `~/Coding/aces-sources/pictures/ansaldo-sva5-round2/`.

**Rebuild:** one command, `scripts/aces/aircraft/ansaldo-sva5/rebuild.sh` (finishes.py, plywood.py, cockpit.py board,
acsurfaces build, acdetail classes and build, cockpit.py glass; the heavy steps go through heavy.sh).
- `finishes.py` moves faces only on OBJs that still wear the skin. To add or change a rule, first
  `git checkout 08c40344 -- 'target/aces/models/aircraft/ansaldo-sva5/*.obj'`, then run rebuild.sh. On moved OBJs it
  says "the parts have their materials" and changes nothing.
- Never edit rebuild.sh while it runs (bash dies half way and acdetail is skipped without a word).
- The second rebuild that proves the first was never run on the 4096 round. check_aces was last run at the first version.
- The audit was not rerun after round two.

**Left to do, worst first:**
1. Louvres (`louvre` material, the `trous` slats on the nose's top and belly): only a thin dark edge shows. The slat's
   big face does not span the picture's slot; `lay_louvres()` in finishes.py maps v by X over the whole piece. Map v
   per face over the big face's own extent, or shoot close and look at one slat first.
2. Wing undersides: streaky grey grime (round2/a-05). Lower `grime` for the linen in `detail/ansaldo-sva5.py`, or OIL to 0.
3. Glossier amber: not done. Planned: a post-step raising the spec on plywood texels of `texture_spec.png`; Jay's
   `.mat` values stay.
4. Deck aft of the cockpit: a pale scuffed sheen (a-01). Probably wear or specular on the deck's chart.
5. Belly and top deck are smeared from the side charts; free sheet space at 2048 scale: rows 0-110, and x 24-790, y 1690-2040.
6. Ribbons' yellow lines step slightly; the upper-wing tank is plain casting; the cockpit was never looked at from
   the pilot's seat; tailplane and upper wing ribs read as soft bands.
7. No blind second look was made of round two.

**Tried, and no good:** a bilateral blur for the linen (erased the wings' outlines); `upscale.py` for 4096 (caps at
2048: use `aircraft/upscale4096.py`); ridge 0.33 on the fin and rudder (still banded; 0.12 now); finding the lion's
field as "the largest red pieces" of the whole sheet (they are the wings' red tips: mask to the fuselage first); closing
the field's hole by red alone (the lion's wing touches the yellow edge: fill red | yellow).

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
