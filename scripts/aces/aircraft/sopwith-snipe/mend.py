#!/usr/bin/env python3
"""
Straightens the rims of the plates at the Sopwith Snipe's airscrew, which ended in teeth.

finishes.py gives the hub's plates their bright steel, `hub`, face by face and by each face's middle: the plate aft
is what lies 65 to 79 mm behind the airscrew's middle. That plate is 13 mm thick, and of the two triangles of each
face of its rim one's middle falls within that and the other's behind it: the rim was bright and blued by turns, 40
teeth round it, seen behind the airscrew. Two faces of the fore plate's rim stand at 115 mm from the axis, where
finishes.py's reach ends, and stayed blued as well.

A face of the blued steel with the hub's faces on two of its sides goes to the hub (acteeth.py), laid on its tile as
finishes.py lays it. The plate's back, which faces the engine, stays blued.

    mend.py [--report] [directory]

Run it after finishes.py and before acocclusion.py and acthin.py, with Python's -I; needs numpy, and what finishes.py
needs. A thinned OBJ is mended as well; an OBJ mended once is marked, and isn't mended again.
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


def main():
    arguments = [x for x in sys.argv[1:] if not x.startswith('--')]
    directory = arguments[0] if arguments else finishes.FOLDER

    def lay(places):
        return [uv for _, uv in finishes.painters.lay_tile(list(places), finishes.M + 'hub')]

    total = sum(acteeth.straighten(path, 'hub', ('gunsteel',), MARK, None, lay, '--report' in sys.argv)
                for path in sorted(glob.glob(os.path.join(directory, '*.obj'))))
    print('sopwith-snipe: %d teeth %s' % (total, 'found' if '--report' in sys.argv else 'mended'))


if __name__ == '__main__':
    main()
