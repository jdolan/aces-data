#!/usr/bin/env python3
"""
Adds to each of the Halberstadt D.III's liveries' .skin files the materials that the livery swaps whole, which
acdetail.py does not write: it makes a .skin's lines from the skins a livery paints, and the nose's panels are
no skin but a paint of the aircraft's own (convert.py's PAINTS), made once for each livery that wants its own.
The liveries recipe names them: SWAPS = {livery: [material, ...]}, each for its <material>-<livery>.

Usage: python3 skins.py AIRCRAFT_DIR LIVERIES_RECIPE
  Run after the last acdetail.py build, which writes each .skin whole. A line already there is left.
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import acsurfaces

NAME = 'halberstadt-d3'


def main():
    directory, recipe = sys.argv[1], acsurfaces.load_recipe(sys.argv[2])
    for livery, names in sorted(recipe.SWAPS.items()):
        path = os.path.join(directory, livery + '.skin')
        lines = open(path).read().rstrip('\n').split('\n')
        for name in names:
            if not os.path.exists(os.path.join(directory, '%s-%s.mat' % (name, livery))):
                sys.exit('skins.py: no %s-%s.mat in %s' % (name, livery, directory))
            line = 'aircraft/%s/%s,aircraft/%s/%s-%s' % (NAME, name, NAME, name, livery)
            if line not in lines:
                lines.append(line)
        open(path, 'w').write('\n'.join(lines) + '\n')
        print('%s: %d lines' % (path, len(lines)))


if __name__ == '__main__':
    main()
