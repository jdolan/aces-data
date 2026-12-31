#!/usr/bin/env python3
"""gen_scenario.py ROOT: test's scenario files under ROOT/target/aces/scenarios/test, from sites.json (compose_test.py's)."""
import json, os, sys, math
root = sys.argv[1]
sites = json.load(open(os.path.expanduser("~/Coding/aces-sources/test/work/sites.json")))
out = os.path.join(root, "target/aces/scenarios/test")
os.makedirs(out, exist_ok=True)

def ent(**kv):
    lines = ["{"]
    for k, v in kv.items():
        lines.append('\t"%s" "%s"' % (k, v))
    lines.append("}")
    return "\n".join(lines) + "\n\n"

def f(v): return ("%.2f" % v).rstrip("0").rstrip(".")

def aerodrome(team, name, key, x, y, z, hangar_model=None):
    sign = 1 if team == 1 else -1       # team 1 faces east (+x), its hangars at the field's west end
    angle = 0 if team == 1 else 180
    out_ = []
    out_.append(ent(classname="func_aerodrome_team%d" % team, targetname=key, name=name, origin="%s %s %s" % (f(x), f(y), f(z)),
                    mins="-368.73 -184.36 -5", maxs="368.73 184.36 25"))
    for k in range(8):
        out_.append(ent(classname="info_aircraft_spawn", target=key, origin="%s %s %s" % (f(x - sign * 300), f(y - 165.38 + 47.25 * k), f(z + 2)),
                        angles="0 %d 0" % angle))
    for k in range(4):
        d = dict(classname="func_hangar", origin="%s %s %s" % (f(x - sign * 355), f(y - 105 + 70 * k), f(z)), angle=str(angle))
        out_.append(ent(**d))
    out_.append(ent(classname="func_windsock", origin="%s %s %s" % (f(x - sign * 128.7), f(y + sign * 196.4), f(z)), angle=str(angle)))
    out_.append(ent(classname="func_aircraft_team%d" % team, origin="%s %s %s" % (f(x - sign * 293.5), f(y - 105), f(z)), angle=str(angle),
                    aircraft="airco-dh2" if team == 1 else "albatros-b2"))
    return "".join(out_)

(wx, wy, wz), (ex, ey, ez) = sites["sites"]["west"], sites["sites"]["east"]
aero = ("// Test's two ground fields: team 1's in the west, team 2's in the east, each with eight spawn points, four hangars and a windsock.\n\n"
        + aerodrome(1, "Westfield", "westfield", wx, wy, wz) + "\n" + aerodrome(2, "Eastfield", "eastfield", ex, ey, ez))
# the parked aircraft and the hangars are the scenarios' own: the part keeps the fields alone
part = "".join(b for b in aero.split("\n\n") if "func_aircraft" not in b)
blocks = [x for x in aero.split("\n\n") if x.strip() and not x.startswith("//")]
open(os.path.join(out, "_aerodromes.ent"), "w").write(aero.split("\n\n")[0] + "\n\n" + "\n\n".join(x for x in blocks if "func_aircraft" not in x) + "\n")
open(os.path.join(out, "_world.ent"), "w").write("// Test's sun and the player's start.\n\n" + ent(classname="info_player_start", origin="%s %s %s" % (f(wx), f(wy), f(wz + 80)), angle="0")
        + "\n" + ent(classname="light_sun", origin="1000 -500 900", target="sun", color="1 0.95 0.85", intensity="1.0") + "\n"
        + ent(classname="info_null", origin="1000 -500 100", targetname="sun"))
open(os.path.join(out, "_guns.ent"), "w").write("// Test has no guns of its own.\n")
open(os.path.join(out, "_nests.ent"), "w").write("// Test's machine gun nests.\n\n" + ent(classname="func_machine_gun_nest_team1", origin="%s %s %s" % (f(-900), f(wy + 300), f(wz + 5)), angle="0")
        + "\n" + ent(classname="func_machine_gun_nest_team2", origin="%s %s %s" % (f(900), f(ey - 300), f(ez + 5)), angle="180"))
veg = ["// Test's trees and grass, over the ground that the terrain map paints green.\n"]
for i, model in enumerate(("oak1", "oak2", "poplar1")):
    veg.append(ent(cell="512", classname="misc_vegetation", mask="charts/test/vegetation", origin="0 0 1000", model="models/mapobjects/trees/%s/%s.obj" % (model, model),
                   density="15.5", size="4400 4400", height="15 25", seed=str(i + 1)))
veg.append(ent(classname="misc_grass", origin="0 0 1000", model="models/mapobjects/grass/grass1/grass1.obj", size="4056 4056", height="0.3 0.75", spacing="1.565", seed="1"))
open(os.path.join(out, "_vegetation.ent"), "w").write("\n".join(veg))
tmpl = open(os.path.join(out, "_aerodromes.ent")).read()
body = []
body.append(ent(classname="worldspawn", message="Test: Summer", season="summer", time="11:00", sky="clear", wind_speed="3", wind_angle="0", wind_gust="1", wind_turbulence="0.8",
                clouds="0.25", cloud_base="1800", cloud_top="2500", cloud_seed="1", brief="A tiny map with one of everything, to try a change on.", min_clients="2",
                aces="Hawker Immelmann Boelcke", airmen="airmen-britain airmen-france airmen-germany"))
body.append(aero)
body.append(open(os.path.join(out, "_world.ent")).read())
body.append(open(os.path.join(out, "_nests.ent")).read())
open(os.path.join(out, "sortie-template.ent"), "w").write("// Test's template: the fields and nothing else.\n\n" + "\n".join(body))
import re
extra = ""
roads = os.path.join(out, "_roads.ent")
if os.path.exists(roads):
    r = open(roads).read()
    for m in re.finditer(r'"targetname" "(r\d+f\d+)"\s*"target" "(r\d+f\d+)"\s*"hub" "(\w+)"\s*"width" "\d+"\s*"origin" "([^"]+)"', r):
        hub = m.group(3)
        if hub in ("westfield", "eastfield"):
            team = 1 if hub == "westfield" else 2
            extra += ent(classname="func_vehicle_team%d" % team, vehicle="liberty-truck" if team == 1 else "german-lorry", group="convoy%d_1" % team, origin=m.group(4),
                         angle="0", target=m.group(2))
rails = os.path.join(out, "_rails.ent")
if os.path.exists(rails):
    t = open(rails).read()
    m = re.search(r'"targetname" "east1"\s*"target" "east2"\s*"net" "rail"\s*"origin" "([^"]+)"', t)
    if m:
        extra += ent(classname="func_train_team2", consist="jinty closed-rail-car closed-rail-car", origin=m.group(1), angle="0", target="east2")
body.append(extra)
open(os.path.join(out, "test-summer.ent"), "w").write("\n".join(body) + "\n" + open(os.path.join(out, "_vegetation.ent")).read())
print("wrote", out)
