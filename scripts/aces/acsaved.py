#!/usr/bin/env python3
"""
Puts back the finish that Jay gave a material in the viewer, after a build has written its own over it.

    acsaved.py [NAME ...]

NAME is an aircraft's, or common; with none, all of them. For each .mat file in SAVED, roughness and
specularity are set to what the last commit has, and nothing else in the file is touched. So the committed .mat is
the one record of what he chose: when he saves again, commit it, and add the file here if it is not. To change one of
these by a script, take it out first. Run again it changes nothing. Needs git and the standard library.
"""
import os, re, subprocess, sys

SAVED = {
    'ansaldo-sva5': 'cowl',                # its skin's were for the old maps: aircraft/ansaldo-sva5/relief.py sets them now
    'pfalz-d3': 'cowl exhaust hull iron propeller wings',
    'raf-be12': 'cowl exhaust',
    'siemens-d4': 'cowl engine',  # its hull's and wings' were for the old maps: its relief.py sets them now
    'sopwith-pup': 'cowl',                 # its wings' were for the old maps: aircraft/sopwith-pup/relief.py sets them now
    'sopwith-strutter': 'cowl',
    'spad-s13': 'exhaust strut',    # the cowl's were for the old maps: aircraft/spad-s13/relief.py sets them now
    'spad-s7': 'cowl exhaust propeller wire',   # its skin's were for the old maps: aircraft/spad-s7/relief.py sets them now
    'common': 'brass casting enamel gunbarrelholes gunsteel radiator rubber spandau spruce',
}
KEYS = ('roughness', 'specularity')
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def keep(*names):
    """Sets the values of the named aircraft's saved files, or of every one's, to the committed ones."""
    for name in names or SAVED:
        if name not in SAVED:
            sys.exit('acsaved: nothing is saved for %s' % name)
        folder = 'aircraft/' + name
        for material in SAVED[name].split():
            path = 'target/aces/models/%s/%s.mat' % (folder, material)
            was = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:' + path], check=True, capture_output=True,
                                 text=True).stdout
            with open(os.path.join(ROOT, path)) as f:
                text = out = f.read()
            for key in KEYS:
                at = r'(?m)^(\s*%s\s+)(\S+)' % key
                old, new = re.search(at, was), re.search(at, out)
                if not old:
                    continue
                if not new:
                    out = re.sub(r'\}\s*$', '\t%s %s\n}\n' % (key, old.group(2)), out)
                elif new.group(2) != old.group(2):
                    out = out[:new.start(2)] + old.group(2) + out[new.end(2):]
                else:
                    continue
                print('acsaved: %s/%s %s stays %s' % (name, material, key, old.group(2)))
            if out != text:
                with open(os.path.join(ROOT, path), 'w') as f:
                    f.write(out)


if __name__ == '__main__':
    keep(*sys.argv[1:])
