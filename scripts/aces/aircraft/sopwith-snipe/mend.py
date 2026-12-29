#!/usr/bin/env python3
"""
Straightens two edges of the Sopwith Snipe that were ragged: the rims of the plates at its airscrew, and the metal
nose against the canvas.

finishes.py gives the hub's plates their bright steel, `hub`, face by face and by each face's middle: the plate aft
is what lies 65 to 79 mm behind the airscrew's middle. That plate is 13 mm thick, and of the two triangles of each
face of its rim one's middle falls within that and the other's behind it: the rim was bright and blued by turns, 40
teeth round it, seen behind the airscrew. Two faces of the fore plate's rim stand at 115 mm from the axis, where
finishes.py's reach ends, and stayed blued as well.

A face of the blued steel with the hub's faces on two of its sides goes to the hub (acteeth.py), laid on its tile as
finishes.py lays it. The plate's back, which faces the engine, stays blued.

The nose's metal ends against the canvas all round the fuselage, aslant: 1.41 m ahead at the keel, 1.67 m at the
top. The model's maker gave the metal's part of the skin whole faces, and the rows of faces run upright, so the edge
went down each side in steps, as much as 23 mm to either side of the plane that it follows: grey teeth in the green
and green ones in the grey, in the open on every Snipe. acteeth.level() cuts the faces along that plane, NOSE, and
gives each piece on the wrong side of it to the other material, in the paint of the face beside it.

    mend.py [--report] [directory]

Run it after finishes.py and acnose.py and before acocclusion.py and acthin.py, with Python's -I; needs numpy and
scipy, and what finishes.py needs. A thinned OBJ is mended as well; an OBJ mended once is marked, and isn't mended
again: each of the two mends has a mark of its own.
"""
import glob, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import acteeth

_spec = importlib.util.spec_from_file_location('snipe_finishes', os.path.join(HERE, 'finishes.py'))
finishes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(finishes)

MARK = '# sopwith-snipe/mend.py: the hub\'s rims straightened'
LEVELLED = '# sopwith-snipe/mend.py: the nose\'s edge levelled'

# The plane that the nose's metal ends on, as the model has it: a point of it and its normal, which points ahead, in
# the OBJ's axes (ahead, up, left). Fitted to the edge as the model's maker left it, the same on both sides: on the
# left x = 0.255 y + 1.487, on the right x = 0.253 y + 1.488.
NOSE = ((1.4875, 0.0, 0.0), (1.0, -0.254, 0.0))


def main():
    arguments = [x for x in sys.argv[1:] if not x.startswith('--')]
    directory = arguments[0] if arguments else finishes.FOLDER

    def lay(places):
        return [uv for _, uv in finishes.painters.lay_tile(list(places), finishes.M + 'hub')]

    report = '--report' in sys.argv
    paths = sorted(glob.glob(os.path.join(directory, '*.obj')))
    total = sum(acteeth.straighten(path, 'hub', ('gunsteel',), MARK, None, lay, report) for path in paths)
    print('sopwith-snipe: %d teeth %s' % (total, 'found' if report else 'mended'))
    total = sum(acteeth.level(path, 'nose', 'fuselage', NOSE[1], NOSE[0], LEVELLED, report=report) for path in paths)
    print('sopwith-snipe: %d pieces at the nose\'s edge %s' % (total, 'found' if report else 'given to the other material'))


if __name__ == '__main__':
    main()
