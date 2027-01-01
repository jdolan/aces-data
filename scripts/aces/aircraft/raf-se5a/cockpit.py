#!/usr/bin/env python3
"""
The S.E.5a's cockpit walls onto the shared pine (woods.py), by rewood.py: one picture of a plank was stretched over
every wall, in orange swirls.

    cockpit.py

rewood.py holds each aircraft's rules in its own table; the S.E.5a's are given to it here, so that the shared script is
not changed. It reads what is wood from the clean skin, src/aces/aircraft/raf-se5a/, which a rebuild leaves as it is
(aircraft/caudron-g3/struts.py). Run with Python's -I, before parts.py. Run again it moves nothing.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import rewood

rewood.RECIPES['raf-se5a'] = [dict(material='aircraft/raf-se5a/interior', to='aircraft/common/pine', wood='pine', painted=True)]


class Clean:
    """PIL's Image for rewood.py, but that the aircraft's shipped skin opens as its clean one."""
    def __getattr__(self, key):
        return getattr(rewood_image, key)

    @staticmethod
    def open(path):
        folder, file = os.path.split(os.path.normpath(path))
        clean = os.path.join(rewood.ROOT, 'src', 'aces', 'aircraft', os.path.basename(folder), file)
        return rewood_image.open(clean if os.path.dirname(folder).endswith('aircraft') else path)


rewood_image, rewood.Image = rewood.Image, Clean()

if __name__ == '__main__':
    sys.argv[1:] = ['raf-se5a']
    rewood.main()
