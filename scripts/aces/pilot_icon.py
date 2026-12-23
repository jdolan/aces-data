#!/usr/bin/env python3
"""Renders a pilot model's icon, players/<model>/<skin>_i.png: a portrait of its head and shoulders, as
Quetoo's player icons are, 256 pixels square, on a clear background.

The model's head and upper body are drawn, its head.md3 on its upper.md3's tag_head, at ease, in the first frames of
TORSO_STAND1 and LEGS_IDLECR, as pilot_md3.py hangs them, each mesh in the texture of the material that the skin
(<skin>.skin) dresses it in, the diffusemap of that material's .mat in the model's directory,
lit by a warm light from before them and above and a cool one from their right, with OpenGL's fixed
function, at four times the size, what blends, as glass does, over the rest, in a hidden window; and drawn again in white alone, for its
coverage. The colour of the figure and its coverage are filtered down together, so that its edges are
neither dark nor fringed. The camera stands before the figure, 28 degrees to its left and 8 above,
1.75 m from a point on its middle 0.22 m below the top of its head, with a field of view of 17
degrees.

players/pilot/default_i.png was rendered so, on 2026-12-18, and again on 2026-12-22, of the figure that
pilot_figure.py writes, static and then animated.

Usage: python3 scripts/aces/pilot_icon.py [MODEL_DIR [SKIN]]
  MODEL_DIR  the model's directory (default: target/aces/players/pilot)
  SKIN       the skin (default: default)
Needs pygame, PyOpenGL, numpy and Pillow, as quetoo's tools' virtual environment has them
(quetoo/src/tools/.venv, made by `make install-tools`).
"""
import importlib.util, math, os, re, sys
from pathlib import Path

import numpy as np
from PIL import Image

DATA = Path(__file__).resolve().parents[2]
SIZE = 256
SCALE = 4

spec = importlib.util.spec_from_file_location('pilot_md3', Path(__file__).resolve().parent / 'pilot_md3.py')
pilot_md3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot_md3)


def image_path(model, name):
    for ext in ('.jpg', '.png', '.tga'):
        path = model / (name + ext)
        if path.is_file():
            return path
    sys.exit('%s: no texture %s' % (model, name))


def skin_textures(model, skin):
    """Each mesh's texture, by the skin: the diffusemap of the material it is dressed in; and the meshes whose
    material blends, as glass does."""
    textures, blended = {}, set()
    for line in open(model / ('%s.skin' % skin)):
        if ',' not in line:
            continue
        mesh, material = (x.strip() for x in line.split(',', 1))
        mat = model / ('%s.mat' % material.rsplit('/', 1)[-1])
        diffuse = re.search(r'^\s*diffusemap\s+(\S+)', mat.read_text(), re.M) if mat.is_file() else None
        if not diffuse:
            sys.exit('%s: %s has no diffusemap' % (model, mat.name))
        textures[mesh.lower()] = image_path(model, diffuse.group(1).rsplit('/', 1)[-1])
        if re.search(r'^\s*surface\s+"?blend', mat.read_text(), re.M):
            blended.add(mesh.lower())
    return textures, blended


def main():
    model = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / 'target' / 'aces' / 'players' / 'pilot'
    skin = sys.argv[2] if len(sys.argv) > 2 else 'default'
    out = model / ('%s_i.png' % skin)

    import pygame
    from OpenGL import GL
    from OpenGL.GLU import gluLookAt, gluPerspective

    pygame.init()
    w = h = SIZE * SCALE
    pygame.display.set_mode((w, h), pygame.DOUBLEBUF | pygame.OPENGL | pygame.HIDDEN)

    textures = {}
    paths, blended = skin_textures(model, skin)
    for mesh, path in paths.items():
        image = Image.open(path).convert('RGBA')
        textures[mesh] = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, textures[mesh])
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, image.width, image.height, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE,
                        image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())

    meshes = [pilot_md3.figure(model, parts=(part,)) for part in ('head', 'upper')]

    # the head's middle, which the portrait centres a little below, to take in the shoulders
    head = np.array(meshes[0][0])
    top = head[:, 2].max()
    centre = np.array([head[:, 0].mean(), head[:, 1].mean(), top - 0.22])

    def draw(lit):
        GL.glViewport(0, 0, w, h)
        GL.glClearColor(0, 0, 0, 0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        GL.glMatrixMode(GL.GL_PROJECTION)
        GL.glLoadIdentity()
        gluPerspective(17.0, 1.0, 0.1, 10.0)
        GL.glMatrixMode(GL.GL_MODELVIEW)
        GL.glLoadIdentity()
        # before them, a little to their left and above, looking back at them
        yaw, pitch, distance = math.radians(28.0), math.radians(8.0), 1.75
        eye = centre + distance * np.array([math.cos(yaw) * math.cos(pitch), math.sin(yaw) * math.cos(pitch), math.sin(pitch)])
        gluLookAt(*eye, *centre, 0, 0, 1)
        GL.glEnable(GL.GL_DEPTH_TEST)
        if lit:
            GL.glEnable(GL.GL_TEXTURE_2D)
            GL.glTexEnvi(GL.GL_TEXTURE_ENV, GL.GL_TEXTURE_ENV_MODE, GL.GL_MODULATE)
            GL.glEnable(GL.GL_LIGHTING)
            GL.glEnable(GL.GL_NORMALIZE)
            GL.glLightModelfv(GL.GL_LIGHT_MODEL_AMBIENT, (0.32, 0.31, 0.30, 1.0))
            GL.glEnable(GL.GL_LIGHT0)
            GL.glLightfv(GL.GL_LIGHT0, GL.GL_POSITION, (2.0, 1.4, 2.2, 0.0))
            GL.glLightfv(GL.GL_LIGHT0, GL.GL_DIFFUSE, (0.95, 0.9, 0.82, 1.0))
            GL.glEnable(GL.GL_LIGHT1)
            GL.glLightfv(GL.GL_LIGHT1, GL.GL_POSITION, (0.5, -2.0, 0.6, 0.0))
            GL.glLightfv(GL.GL_LIGHT1, GL.GL_DIFFUSE, (0.30, 0.34, 0.42, 1.0))
            GL.glMaterialfv(GL.GL_FRONT_AND_BACK, GL.GL_AMBIENT_AND_DIFFUSE, (1.0, 1.0, 1.0, 1.0))
            GL.glLightModeli(GL.GL_LIGHT_MODEL_TWO_SIDE, GL.GL_TRUE)
        else:
            GL.glDisable(GL.GL_TEXTURE_2D)
            GL.glDisable(GL.GL_LIGHTING)
        GL.glColor3f(1, 1, 1)
        GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
        # what blends is drawn over the rest, and hides nothing
        drawn = [(figure, mesh) for figure in meshes for mesh in sorted(set(figure[4]))]
        for (v, vt, vn, tris, names), mesh in sorted(drawn, key=lambda d: d[1] in blended):
            if lit and mesh in blended:
                GL.glEnable(GL.GL_BLEND)
                GL.glDepthMask(GL.GL_FALSE)
            if mesh not in textures:
                sys.exit('%s: the skin does not dress the mesh %s' % (model, mesh))
            GL.glBindTexture(GL.GL_TEXTURE_2D, textures[mesh])
            GL.glBegin(GL.GL_TRIANGLES)
            for tri, name in zip(tris, names):
                if name != mesh:
                    continue
                for vi, ti, ni in tri:
                    GL.glTexCoord2f(*vt[ti])
                    GL.glNormal3f(*vn[ni])
                    GL.glVertex3f(*v[vi])
            GL.glEnd()
        GL.glDisable(GL.GL_BLEND)
        GL.glDepthMask(GL.GL_TRUE)
        GL.glFinish()
        data = GL.glReadPixels(0, 0, w, h, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
        return np.frombuffer(bytes(data), np.uint8).reshape(h, w, 3)[::-1].astype(np.float64) / 255.0

    rgb = draw(True)
    mask = draw(False)[:, :, 0]
    pygame.quit()

    # filtered down, the colour of the figure alone, and its coverage as alpha
    def down(a):
        return a.reshape(SIZE, SCALE, SIZE, SCALE, *a.shape[2:]).mean(axis=(1, 3))

    alpha = down(mask)
    colour = down(rgb * mask[:, :, None]) / np.maximum(alpha, 1e-6)[:, :, None]
    rgba = np.dstack([np.clip(colour, 0, 1), alpha])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(out)
    print('wrote', out)


if __name__ == '__main__':
    main()
