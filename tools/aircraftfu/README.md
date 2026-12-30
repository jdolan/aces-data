# aircraftfu: from an original model to a finished aircraft

The tools that build and check an aircraft. The conversion scripts themselves are `scripts/aces/ac*.py`, which each
aircraft's recipe (`scripts/aces/aircraft/<name>/convert.sh` or `rebuild.sh`, with its `NOTES.md`) calls in order.
The tools here are the ones that make and judge them. Run them with Python 3 and numpy, scipy, Pillow, pygame and PyOpenGL (check.py, seat.py, probe.py, compare.py and persp.py draw with OpenGL), as
`PYTHON=... bash tool.sh`. Where they need a scratch folder they use `$ACES_SCRATCH` (default `/tmp/aircraftfu`), and
`$WORKTREE` names the checkout whose models they change (default: this one).

## The steps, in order

| Step | What | Script |
|---|---|---|
| 1 Import | the original (AC3D, FBX, GLB, Blender) to OBJ in our axes | `scripts/aces/ac2obj.py`, `xp2obj.py`, `fbx2obj.py`, `blend2obj.py`; look at it with `convert/acinfo.py`, `convert/render.py` |
| 2 Weld | close cracks in the skin; survey those that remain | `acweld.py`; `seams/fleet.py` finds them, `seams/probe.py` looks at each against a yellow sky, `seams/seams.py`, `seams/cracks.py` |
| 3 Split | control surfaces, wheels, propellers, wings, tail, each its own OBJ | `achinge.py`, `acparts.py`; `convert/hubsplit.py` (hub from blades), `convert/disc.py` and `convert/spindisc.py` (a propeller disc to round blades), `convert/acturn.py` |
| 4 Materials | each part split by material; normal and specular maps | `acsurfaces.py`, `acmaterials.py`; `convert/normalgen.py` with `convert/jobs.py`; `convert/upscale.py`, `convert/halve.py`, `convert/uvraster.py` |
| 5 Hinges | the gap at each hinge, and a surface at the end of its travel | `hinge/gaps.py` measures, `hinge/hold.py` turns a surface, `hinge/aim.py` draws it, `thin/pose.py` |
| 6 Occlusion | bake ambient occlusion into the vertex greys | `acocclusion.py`; `mend/controlbake.sh` says whether a bake is current, `mend/greys.py` and `greysdrawn.py` compare two |
| 7 Thin | delete the triangles that nobody sees | `acthin.py` (see the rules); `thin/again.sh` thins anew from an earlier commit, `thin/putback.py` gives a model what it lost, `thin/superset.py` proves that nothing committed went |
| 8 Check | old against new, from all round, close to, from beside, and from the seat | `thin/check.py`, `thin/seat.py`, run by `thin/alone.sh`; `mend/sheet.sh`, `look.py`, `cracksheet.py`, `side.py` draw the places; `thin/fan.py` fans views at one place |
| 9 Write up | `aircraft.json`, the notes, the figures in docs | `acjson.py`; `thin/again_writeup.py`; the unit tests `check_aces` and `check_g_aces` |

`thin/jay.sh` succeeds, and prints the process, when a game runs that is not an agent's (an agent's has `-w /private/tmp`).
`thin/yield.sh PID` pauses a chain's Python while that is so. `occlusion/` launches a scratch game for before and after
pictures of a bake: it needs a window, so ask first.

## Rules we learned

- **Hinge gaps stay open.** The gap between a control surface and its neighbour is seen and wanted. No lip, no weld
  across a hinge. Cracks in a part's own skin are closed.
- **Thinning only deletes.** `acthin.py` takes triangles out and moves nothing (`--join`, which also moved corners by up
  to 2 mm and shut hairlines, is how the older twelve were done, and is history). A thinned OBJ is marked
  `# acthin.py: thinned` and is never thinned or baked again.
- **Each part is judged alone**, against itself, from 600 directions outside, then from beside it (0.5 to 4 m off) and
  from the pilot's eye and bomb sight for fixed parts. A look from far off alone loses what shows from close by.
- **Thin from the last commit before any thinning**, later occlusion bakes included. `superset.py` finds a mistake.
- **No dropped parts, no decimation** without Jay's say. A duplicate part may go.
- **The seat check.** Sky that shows through the skin from where the pilot's head can be is a fault; `seat.py` counts it.
  Judge by sky through the skin and by patches, not by raw differing pixels.
- **Triangles are counted as corners less two** (`awk '/^f /{n+=NF-3} END{print n}'`): a file may hold quads.
  The ceiling is **250,000 triangles an aircraft, all in**, cockpit faces included; a model has at most 64 `usemtl` blocks an OBJ.
- **Time one item before a batch**, and run checks four at a time. Over 10 minutes is a message to the Orchestrator.
- **Words:** things are damaged, people are wounded. An aircraft's JSON keeps its published figures.
