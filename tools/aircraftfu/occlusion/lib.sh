#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# A scratch client game with a camera for pictures, into pics/lib; the source is restored.
set -eu
P=$SCRATCH/pics
cd $HOME/Coding/quetoo-be12-guns
V=src/cgame/aces/cg_aces_view.c
cp $V $P/view.keep
trap 'cp $P/view.keep $V' EXIT
python3 -I - $V <<'PY'
import sys
p = sys.argv[1]
t = open(p).read()
def edit(old, new):
    global t
    assert t.count(old) == 1, old
    t = t.replace(old, new)
edit('''  module.origin = cgi.view->origin;
  module.attitude = cgi.view->angles;
''', '''  module.origin = cgi.view->origin;
  module.attitude = cgi.view->angles;

  // SCRATCH, for pictures only: never commit. 1: at a place in the world; 2: at a place about our aircraft
  const int32_t shot = cgi.GetCvarValue("testShot");
  if (shot) {
    const Vec3 at = MakeVec3(cgi.GetCvarValue("testX"), cgi.GetCvarValue("testY"), cgi.GetCvarValue("testZ"));
    if (shot == 2) {
      Vec3 origin = Vec3_Fmaf(module.origin, at.x, cgi.view->forward);
      origin = Vec3_Fmaf(origin, -at.y, cgi.view->right);
      cgi.view->origin = Vec3_Fmaf(origin, at.z, cgi.view->up);
      cgi.view->angles = Vec3_Euler(Vec3_Normalize(Vec3_Subtract(module.origin, cgi.view->origin)));
    } else {
      cgi.view->origin = at;
      cgi.view->angles = MakeVec3(cgi.GetCvarValue("testPitch"), cgi.GetCvarValue("testYaw"), 0.f);
    }
    Vec3_Vectors(cgi.view->angles, &cgi.view->forward, &cgi.view->right, &cgi.view->up);
    cgi.client->thirdPerson = true;
    return;
  }
''')
edit('''    cgi.view->nearDistance = CG_COCKPIT_NEAR;
    return;''', '''    cgi.view->nearDistance = CG_COCKPIT_NEAR;

    // SCRATCH: the pilot looks down into his cockpit
    if (cgi.GetCvarValue("testPitch")) {
      const float pitch = -Radians(cgi.GetCvarValue("testPitch"));
      cgi.view->origin = Vec3_Fmaf(cgi.view->origin, cgi.GetCvarValue("testRaise"), cgi.view->up);
      cgi.view->forward = Vec3_RotateAxis(cgi.view->forward, cgi.view->right, pitch);
      cgi.view->up = Vec3_RotateAxis(cgi.view->up, cgi.view->right, pitch);
      cgi.view->angles = Vec3_EulerVectors(cgi.view->forward, cgi.view->right, cgi.view->up);
    }
    return;''')
open(p, 'w').write(t)
PY
make -j6 -C src/cgame/aces 2>&1 | /usr/bin/grep -E "error:|warning:" || true
rm -rf $P/lib; mkdir -p $P/lib/aces
cp src/game/aces/.libs/game.so src/cgame/aces/.libs/cgame.so $P/lib/aces/
rsync -a --include='*/' --include='*.json' --include='*.css' --exclude='*' src/cgame/aces/ui/ $P/lib/aces/ui/
cp $P/view.keep $V
make -j6 -C src/cgame/aces 2>&1 | /usr/bin/grep -E "error:|warning:" || true
echo "scratch lib built, source restored"
# the branch's compiled shaders, over the installed ones
mkdir -p $P/lib/shaders; cp src/client/renderer/shaders/*.metal $P/lib/shaders/
