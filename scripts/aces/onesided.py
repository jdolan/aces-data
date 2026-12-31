#!/usr/bin/env python3
"""Takes the second copy of each leaf out of a model: python3 -I scripts/aces/onesided.py MODEL.obj ...

A model made for an engine that draws a face from its front alone has each leaf twice, a face to either side. Ours draws an alpha-tested
material from both sides, so that both copies were drawn, one over the other, and shaded twice. Of each pair in an alpha-tested material,
which has the same corners at the same places of the picture, the later is kept, as it is the one that was seen.
"""
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'target/aces'


def alpha_tested(path, material):
    """Whether the material's .mat, which lies beside the model or is named by its path, is alpha-tested."""
    for mat in (path.parent / f'{Path(material).name}.mat', DATA / 'models' / f'{material}.mat', DATA / f'{material}.mat'):
        if mat.exists():
            return 'alpha_test' in mat.read_text()
    raise SystemExit(f'{path}: no .mat for {material}')


def one_sided(path):
    """Rewrites the model without its copies, and returns how many faces it had, and has."""
    lines = path.read_text().splitlines(keepends=True)
    v, vt, material, last, drop, faces = [], [], None, {}, set(), 0
    for i, line in enumerate(lines):
        words = line.split()
        if not words:
            continue
        if words[0] == 'v':
            v.append(tuple(words[1:4]))
        elif words[0] == 'vt':
            vt.append(tuple(words[1:3]))
        elif words[0] == 'usemtl':
            material = alpha_tested(path, words[1])
        elif words[0] == 'f':
            faces += 1
            if material is None:
                material = alpha_tested(path, path.stem)
            if not material:
                continue
            corners = [c.split('/') for c in words[1:]]
            key = frozenset((v[int(c[0]) - 1], vt[int(c[1]) - 1]) for c in corners)
            if key in last:
                drop.add(last[key])
            last[key] = i
    if drop:
        path.write_text(''.join(line for i, line in enumerate(lines) if i not in drop))
    return faces, faces - len(drop)


if __name__ == '__main__':
    for name in sys.argv[1:]:
        print(name, *one_sided(Path(name)))
