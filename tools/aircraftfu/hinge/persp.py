"""persp.py OUT.png X Y Z YAW PITCH HFOV PART.obj ...: the parts drawn offline as look.py draws them, but in
perspective from an eye at (X, Y, Z) in the OBJ's axes (nose, up, left), looking YAW degrees to the left of the nose
and PITCH degrees up, HFOV degrees across. PERSP_SIZE=WxH is the picture's size. Not mirrored: left is left."""
import os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin
out = sys.argv[1]
import math
at = np.array([float(a) for a in sys.argv[2:5]])
yaw, pitch, hfov = (math.radians(float(a)) for a in sys.argv[5:8])
d = np.array([math.cos(pitch) * math.cos(yaw), math.sin(pitch), math.cos(pitch) * math.sin(yaw)])
WIDE, HIGH = (int(a) for a in os.environ.get('PERSP_SIZE', '1600x900').split('x'))
OVER = 2
side = np.cross(d, (0, 1, 0)); side /= np.linalg.norm(side)
up = np.cross(side, d)
light = os.environ.get('LOOK_LIGHT')
light = np.array([float(x) for x in light.split(',')]) if light else -d * 0.55 + up * 0.6 + side * 0.6
light = light / np.linalg.norm(light)
sky = (1.0, 0.95, 0.3) if os.environ.get('LOOK_SKY') == 'yellow' else (0.56, 0.66, 0.80)


# the materials and their pictures come from the tree that the first part is in, if it is in one: a part in another
# worktree is drawn in that worktree's paint
first = os.path.abspath(next(a for a in sys.argv[8:] if a.endswith('.obj')))
if '/models/' in first:
    acthin.MODELS = first[:first.index('/models/') + len('/models')]


def picture(name, kind):
    """The file of a material's map, by its .mat."""
    here = [os.path.join(acthin.MODELS, name + '.mat')]
    text = next((open(q).read() for q in here if os.path.exists(q)), '')
    found = re.search(r'^\s*%s\s+(\S+)' % kind, text, re.M)
    base = found[1] if found else (name if kind == 'diffusemap' else name + '_norm')
    return next((os.path.join(acthin.MODELS, base + e) for e in ('.jpg', '.png', '.tga')
                 if os.path.exists(os.path.join(acthin.MODELS, base + e))), None)


batches = []
count = 0
for path in sys.argv[8:]:
    try:
        mesh = acthin.Mesh(path)
        casts, both = acthin.materials(mesh)
    except Exception as e:
        sys.stderr.write('%s: left out (%s)\n' % (os.path.basename(path), e))
        continue
    for g in range(len(mesh.groups)):
        f = mesh.f[(mesh.group == g) & casts]
        if not len(f):
            continue
        f = np.concatenate([f, f[np.isin(np.nonzero((mesh.group == g) & casts)[0], np.nonzero(both)[0])][:, ::-1]])
        p = mesh.v[f[:, :, 0]]
        grey = mesh.grey[f[:, :, 3]]
        lift = float(os.environ.get('PERSP_LIFT', '0'))
        grey = lift + (1 - lift) * grey
        batches.append((mesh.material(g), p.reshape(-1, 3).astype(np.float32), mesh.vn[f[:, :, 2]].reshape(-1, 3).astype(np.float32),
                        mesh.vt[f[:, :, 1]].reshape(-1, 2).astype(np.float32),
                        np.repeat(grey.reshape(-1, 1), 3, axis=1).astype(np.float32)))
        count += len(f)

os.environ.setdefault('SDL_MAC_BACKGROUND_APP', '1')   # never to the front
import pygame
from OpenGL import GL
from OpenGL.GL import shaders
pygame.init()
if os.environ.get('LOOK_CPU'):                          # draw on the processor, and leave the GPU to a game
    pygame.display.gl_set_attribute(pygame.GL_ACCELERATED_VISUAL, 0)
pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)
NX, NY = WIDE * OVER, HIGH * OVER
buffer = GL.glGenFramebuffers(1)
GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, buffer)
colour, depth = GL.glGenTextures(1), GL.glGenRenderbuffers(1)
GL.glBindTexture(GL.GL_TEXTURE_2D, colour)
GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, NX, NY, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, colour, 0)
GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, depth)
GL.glRenderbufferStorage(GL.GL_RENDERBUFFER, GL.GL_DEPTH_COMPONENT24, NX, NY)
GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_RENDERBUFFER, depth)
assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
GL.glViewport(0, 0, NX, NY)
GL.glEnable(GL.GL_DEPTH_TEST); GL.glDepthFunc(GL.GL_LESS)
GL.glFrontFace(GL.GL_CCW); GL.glCullFace(GL.GL_BACK); GL.glEnable(GL.GL_CULL_FACE)
GL.glClearColor(*sky, 1)
GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1); GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT, 1)
program = shaders.compileProgram(shaders.compileShader('''
varying vec3 place, normal; varying vec2 paint; varying float grey;
void main() { place = gl_Vertex.xyz; normal = gl_Normal; paint = gl_MultiTexCoord0.xy; grey = gl_Color.r;
  gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex; }''', GL.GL_VERTEX_SHADER), shaders.compileShader('''
varying vec3 place, normal; varying vec2 paint; varying float grey;
uniform sampler2D diffuse, bump; uniform vec3 light, tint; uniform float bumped, painted;
void main() {
  vec3 n = normalize(normal);
  if (bumped > 0.5) {
    vec3 dp1 = dFdx(place), dp2 = dFdy(place); vec2 d1 = dFdx(paint), d2 = dFdy(paint);
    vec3 a = cross(dp2, n), b = cross(n, dp1);
    vec3 t = a * d1.x + b * d2.x, s = a * d1.y + b * d2.y;
    float most = max(dot(t, t), dot(s, s));
    if (most > 0.0) { float k = inversesqrt(most); vec3 m = texture2D(bump, paint).xyz * 2.0 - 1.0;
      n = normalize(t * k * m.x + s * k * m.y + n * m.z); }
  }
  vec3 c = painted > 0.5 ? texture2D(diffuse, paint).rgb : tint;
  gl_FragColor = vec4(c * grey * (0.42 + 0.78 * max(dot(n, light), 0.0)), 1.0);
}''', GL.GL_FRAGMENT_SHADER), validate=False)
GL.glUseProgram(program)
GL.glUniform3f(GL.glGetUniformLocation(program, 'light'), *light)
GL.glUniform1i(GL.glGetUniformLocation(program, 'diffuse'), 0)
GL.glUniform1i(GL.glGetUniformLocation(program, 'bump'), 1)
loaded = {}


def texture(path):
    if path not in loaded:
        image = Image.open(path).convert('RGB').transpose(Image.FLIP_TOP_BOTTOM)
        name = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, name)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGB8, image.width, image.height, 0, GL.GL_RGB, GL.GL_UNSIGNED_BYTE, image.tobytes())
        GL.glGenerateMipmap(GL.GL_TEXTURE_2D)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR_MIPMAP_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        loaded[path] = name
    return loaded[path]


near, far = 0.05, 80.0
tx = math.tan(hfov / 2); ty = tx * HIGH / WIDE
view = np.eye(4)
view[0, :3], view[1, :3], view[2, :3] = side, up, d
view[:3, 3] = -view[:3, :3] @ at
lens = np.zeros((4, 4))
lens[0, 0], lens[1, 1] = 1 / tx, 1 / ty
lens[2, 2], lens[2, 3] = (far + near) / (far - near), -2 * far * near / (far - near)
lens[3, 2] = 1
m = lens @ view
GL.glMatrixMode(GL.GL_MODELVIEW); GL.glLoadIdentity()
GL.glMatrixMode(GL.GL_PROJECTION); GL.glLoadMatrixf(np.ascontiguousarray(m.T, np.float32))
GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
GL.glEnableClientState(GL.GL_VERTEX_ARRAY); GL.glEnableClientState(GL.GL_NORMAL_ARRAY)
GL.glEnableClientState(GL.GL_TEXTURE_COORD_ARRAY); GL.glEnableClientState(GL.GL_COLOR_ARRAY)
FLAT = os.environ.get('PERSP_FLAT')
TINTS = {}
PALETTE = [(0.9, 0.2, 0.2), (0.2, 0.8, 0.2), (0.25, 0.4, 1.0), (0.95, 0.85, 0.2), (0.9, 0.3, 0.9), (0.2, 0.9, 0.9), (1.0, 0.6, 0.2), (0.6, 0.6, 0.6), (0.5, 0.3, 0.1), (1, 1, 1)]
for name, p, n, uv, grey in batches:
    paint, bump = picture(name, 'diffusemap'), picture(name, 'normalmap')
    if FLAT:
        paint = bump = None
        TINTS.setdefault(name, PALETTE[len(TINTS) % len(PALETTE)])
    GL.glUniform3f(GL.glGetUniformLocation(program, 'tint'), *(TINTS[name] if FLAT else (0.5, 0.5, 0.5)))
    GL.glUniform1f(GL.glGetUniformLocation(program, 'painted'), 1.0 if paint else 0.0)
    GL.glUniform1f(GL.glGetUniformLocation(program, 'bumped'), 1.0 if bump else 0.0)
    if paint:
        GL.glActiveTexture(GL.GL_TEXTURE0); GL.glBindTexture(GL.GL_TEXTURE_2D, texture(paint))
    if bump:
        GL.glActiveTexture(GL.GL_TEXTURE1); GL.glBindTexture(GL.GL_TEXTURE_2D, texture(bump))
    GL.glVertexPointer(3, GL.GL_FLOAT, 0, p); GL.glNormalPointer(GL.GL_FLOAT, 0, n)
    GL.glTexCoordPointer(2, GL.GL_FLOAT, 0, uv); GL.glColorPointer(3, GL.GL_FLOAT, 0, grey)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, len(p))
rgb = np.frombuffer(GL.glReadPixels(0, 0, NX, NY, GL.GL_RGB, GL.GL_UNSIGNED_BYTE), np.uint8).reshape(NY, NX, 3)[::-1, ::-1]
open_sky = np.abs(rgb.astype(int) - (np.array(sky) * 255).round().astype(int)).max(axis=2) <= 1
Image.fromarray(np.ascontiguousarray(rgb)).resize((WIDE, HIGH), Image.LANCZOS).save(out)
print('%s: %d triangles drawn; %d pixels of sky' % (out, count, int(open_sky.sum()) // (OVER * OVER)))

if FLAT:
    print('; '.join('%s=%s' % (k.split('/')[-1], v) for k, v in TINTS.items()))
