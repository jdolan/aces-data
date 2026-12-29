#!/usr/bin/env python3
"""
Straightens a material's edge that ends in teeth.

An aircraft's finishes give each face of a part to one material or another whole: by its middle, or by the paint
there. Where a row of the model's faces straddles the place where a material ends, a face is in and the next is out,
and the edge between the two is a sawtooth as deep as the row is wide: the Sopwith Pup's plywood decking against its
cowl, the rim of the plate behind the Snipe's airscrew.

A face with the material's faces on two of its sides is a tooth. It goes to the material, and that is done again until
no tooth is left. No point moves and no face is added: only the faces' material changes, and their texture coordinates
where the material is laid otherwise.

This is a module. An aircraft's own mend.py says which material, which faces may go to it and how they are laid there:

    acteeth.straighten(path, to, of, mark, may=None, lay=None, report=False)

Run it after the aircraft's finishes and before acocclusion.py and acthin.py. A thinned OBJ is mended as well, and
stays marked as thinned: nothing is seen or hidden that was not. An OBJ mended once is marked, and isn't mended again.
"""
import os
import numpy as np

import acthin, acmend


def sides(mesh):
    """Each triangle's neighbours across its three edges: the triangles that share both of an edge's points."""
    points = mesh.points()
    key = np.sort(np.stack([points, np.roll(points, -1, axis=1)], axis=2), axis=2).reshape(-1, 2)
    triangle = np.repeat(np.arange(len(points)), 3)
    order = np.lexsort((key[:, 1], key[:, 0]))
    key, triangle = key[order], triangle[order]
    same = np.nonzero((key[1:] == key[:-1]).all(axis=1))[0]
    return triangle[same], triangle[same + 1]


def straighten(path, to, of, mark, may=None, lay=None, report=False):
    """Gives the material `to` each face of the materials `of` that has its faces on two sides, and returns how many.
    Materials go by the last part of their names. `may(mesh, material)` says which faces may go, given each face's
    material: all, without it. `lay(places)` gives the texture coordinates of the faces at those places, three corners
    each: without it they keep their own, as on a skin that both materials draw."""
    mesh = acthin.Mesh(path)
    if mark in mesh.head or not len(mesh.f):
        return 0
    material = np.array([mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))])
    goal = np.nonzero(material == to)[0]
    if not len(goal):
        return 0
    a, b = sides(mesh)
    group = mesh.group.copy()
    allowed = np.isin(material[group], of) & (True if may is None else may(mesh, material[group]))
    teeth = []
    for _ in range(16):
        now = material[group]
        beside = np.zeros(len(group), int)                      # the material's faces on each face's sides
        np.add.at(beside, a[now[b] == to], 1)
        np.add.at(beside, b[now[a] == to], 1)
        more = np.nonzero(allowed & (now != to) & (beside >= 2))[0]
        if not len(more):
            break
        group[more] = goal[0]
        teeth += list(more)
    if not teeth:
        return 0
    was = material[mesh.group[teeth]]
    places = mesh.v[mesh.points()[teeth]]
    print('%s: %d teeth to the %s (%s), %.0f cm2, x %.2f to %.2f' % (
        os.path.basename(path), len(teeth), to, ', '.join('%d of the %s' % ((was == t).sum(), t) for t in of if (was == t).any()),
        mesh.normals()[1][teeth].sum() / 2 * 1e4, places[:, :, 0].min(), places[:, :, 0].max()))
    if report:
        return len(teeth)
    if lay is not None:
        start = len(mesh.vt)
        mesh.vt = np.concatenate([mesh.vt, np.array(lay(places), float).reshape(-1, 2)])
        mesh.f[teeth, :, 1] = start + np.arange(3 * len(teeth)).reshape(-1, 3)
    mesh.group = group
    if acthin.thinned(path):
        mesh.head.append(mark)
        mesh.write()
    else:
        acmend.write(mesh, mark)
    return len(teeth)
