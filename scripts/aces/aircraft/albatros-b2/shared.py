#!/usr/bin/env python3
"""
Moves the Albatros B.II's metal and wooden parts, which finishes.py gave materials of their own, onto the shared
materials (materials.py, woods.py): the engine's castings, the radiators' honeycomb, the steel fittings, the
cowl and tank in aluminium, the wires in blued steel, and the struts and skid in varnished spruce, wrapped
along their length.

    shared.py

Run it after finishes.py, with Python's -I; needs numpy and Pillow. Run again it moves nothing.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import materials, rewood

AIRCRAFT = 'albatros-b2'
SKIN = 'aircraft/albatros-b2/texture'
ASSIGN = [('engine', 'engine'), ('radiator', 'radiator'), ('fittings', 'steel'), ('cowl', 'aluminium'),
          ('wires', 'gunsteel')]


def reddish(skin, uv):
    """The struts' paint on the source's sheet is a red, not a wood's colour: all of it is the wood to replace."""
    return rewood.np.ones(len(uv), bool)


def main():
    for part, name in ASSIGN:
        materials.assign(AIRCRAFT, SKIN + '_' + part, name)
    rewood.RECIPES[AIRCRAFT] = [dict(material=SKIN + '_wood', to='woods/spruce', wood='spruce', struts=True)]
    rewood.wood_at = reddish
    opened = rewood.Image.open
    # the faces' material is an alias of the skin, which has no picture of its own: read the skin's
    rewood.Image.open = lambda path, *a: opened(path.replace('texture_wood', 'texture'), *a)
    sys.argv[1:] = [AIRCRAFT]
    rewood.main()


if __name__ == '__main__':
    main()
