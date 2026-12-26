#!/usr/bin/env python3
"""
Gives the Sopwith Dolphin a ring sight on its nose between its two Vickers guns (Jay, 26 December), in the shipped OBJ.

    sights.py

The Aldis sight that stood above the windscreen is gone (acfittings.py), and the Dolphin flew with the ring sight too.
Its ring stands on the cowl on the centre line, where the pilot's eye (model.cfg) sees it in the middle of the
windscreen's glass, just above the guns' breeches (Jay, 26 December). It is the Snipe's (acsights.py), on gun steel.

Run it after acfittings.py and before acocclusion.py: run again it changes nothing. Run with Python's -I; needs numpy.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acsights

PATH = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'sopwith-dolphin',
                    'sopwith-dolphin.obj')
MARK = '# sopwith-dolphin/sights.py: the ring sight'
X = 1.97                                      # just beyond the windscreen, on the cowl between the guns
RING_UP = 0.855                               # its middle at the glass's, from the pilot's eye (1.255, 1.272)
POST_FOOT = 0.77                              # within the cowl's top there, 0.79


def main():
    mesh = acsights.Mesh(PATH)
    if MARK in mesh.lines:
        print('the ring sight is on')
        return
    steel = [f for f in mesh.faces if f[0] == 'gunsteel']
    # the new faces join this one's material; nothing of it is dropped
    mesh.drop = lambda faces: None
    n = acsights.ring_sight(mesh, steel[-1:], (X, RING_UP, 0.0), POST_FOOT)
    mesh.lines.append(MARK)
    mesh.write()
    print('%d faces of ring sight' % n)


if __name__ == '__main__':
    main()
