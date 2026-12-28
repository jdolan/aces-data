#!/usr/bin/env python3
"""Checks each map's own manifest, maps/<name>.mf in target/aces/map-<name>.pk3, against the files that aces ships.

    checkmapmanifests.py [--strict] [MAP...]

A client that loads a map asks its server for each file that the map's manifest lists and that it does not have, at
every load. quemap writes the manifest when it zips the map, so a texture renamed or removed after that is left in it,
and every player asks for it each time, in vain: it is in no installation, and on no server. This fails, naming the
map and the files, until the map is baked and zipped again (make).

A file that ships, but not as the manifest has it, is named too. A client warns of it at each load and changes nothing,
so it fails only with --strict: a mapshot or a ground changes far more often than a map is zipped, and each zip adds a
whole pk3 to the history.

What aces ships alone counts: an installed Aces has none of quetoo-data's default/ beneath it.
"""
import argparse
import glob
import hashlib
import os
import sys
import zipfile

ACES = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces'))


def md5(stream):
    digest = hashlib.md5()
    for chunk in iter(lambda: stream.read(1 << 20), b''):
        digest.update(chunk)
    return digest.hexdigest()


def archived(root):
    """Each path that a pk3 of the game directory holds, to the first pk3 that holds it."""
    paths = {}
    for pk3 in sorted(glob.glob(os.path.join(root, '*.pk3'))):
        with zipfile.ZipFile(pk3) as z:
            for name in z.namelist():
                paths.setdefault(name, pk3)
    return paths


def shipped(root, paths, path):
    """The MD5 of the file that aces ships at the path, loose or in a pk3, or None if it ships none."""
    loose = os.path.join(root, path)
    if os.path.isfile(loose):
        with open(loose, 'rb') as f:
            return md5(f)
    if path in paths:
        with zipfile.ZipFile(paths[path]) as z, z.open(path) as f:
            return md5(f)
    return None


def check(root, paths, pk3):
    """The files that the map's manifest lists and aces does not ship, and those that ship changed, or None if the pk3
    holds no manifest."""
    name = os.path.basename(pk3)[len('map-'):-len('.pk3')]
    with zipfile.ZipFile(pk3) as z:
        if f'maps/{name}.mf' not in z.namelist():
            return None
        lines = z.read(f'maps/{name}.mf').decode('utf-8').splitlines()

    missing, changed = [], []
    for line in lines:
        fields = line.split(None, 2)
        if len(fields) != 3:
            continue
        digest, _, path = fields
        actual = shipped(root, paths, path)
        if actual is None:
            missing.append(path)
        elif actual != digest:
            changed.append(path)
    return missing, changed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--strict', action='store_true', help='fail on files that ship changed, too')
    ap.add_argument('maps', nargs='*', help='the maps to check, by name, as cappy: every map by default')
    args = ap.parse_args()

    pk3s = sorted(glob.glob(os.path.join(ACES, 'map-*.pk3')))
    if args.maps:
        unknown = [m for m in args.maps if not os.path.isfile(os.path.join(ACES, f'map-{m}.pk3'))]
        if unknown:
            sys.exit(f'No such map: {", ".join(unknown)}')
        pk3s = [os.path.join(ACES, f'map-{m}.pk3') for m in args.maps]

    paths = archived(ACES)
    failed = []
    for pk3 in pk3s:
        base = os.path.basename(pk3)
        name = base[len('map-'):-len('.pk3')]
        result = check(ACES, paths, pk3)
        if result is None:
            print(f'{base}: holds no maps/{name}.mf')
            failed.append(name)
            continue

        missing, changed = result
        if missing:
            print(f'{base}: maps/{name}.mf lists {len(missing)} file(s) that aces does not ship, which every client asks '
                  f'its server for at each load:')
            print(''.join(f'    {path}\n' for path in missing), end='')
        if changed:
            print(f'{base}: {len(changed)} file(s) ship changed since maps/{name}.mf was written, of which a client '
                  f'warns at each load:')
            print(''.join(f'    {path}\n' for path in changed), end='')
        if not missing and not changed:
            print(f'{base}: as maps/{name}.mf lists it')
        if missing or (changed and args.strict):
            failed.append(name)

    if failed:
        print(f'{len(failed)} of {len(pk3s)} map(s) to bake and zip again, so that each manifest lists what ships: '
              f'{", ".join(failed)}')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
