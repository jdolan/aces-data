#!/bin/bash
# Upscales the Albatros D.Va's textures with both candidate models, 4x, capped at 4096 px.
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
X=$S/albatros-d5a/x/Albatros_DVa
U=$S/albatros-d5a/up
UP=$HERE/upscale4096.py
mkdir -p $U
for m in remacri-4x ultrasharp-4x; do
  for t in objects/Albatros_DVa_fuselage objects/Albatros_DVa_left_wings objects/Albatros_DVa_right_wings objects/Parts objects/wheels \
           objects/Instruments/AeroIAS/ias objects/Instruments/Altimeter/altimeter_gauge objects/Instruments/Engine_RPM/Engine_RPM \
           objects/Instruments/Starter_mag/Starter_mag objects/Instruments/compass/compass objects/Instruments/fuel_gauge/Engine_fuel_gauge \
           objects/Instruments/magneto_switch/Borch_magneto_switch objects/Instruments/pressure_gauge/pressure_gauge \
           objects/Instruments/switch_1/switches_decal_1 objects/Instruments/switch_2/switches_decal_2 \
           objects/Instruments/switch_3/switches_decal_3 objects/Instruments/switch_4/switches_decal_4; do
    n=$(basename "$t")
    f="$X/$t.png"
    [ -f "$f" ] || f="$X/$t.PNG"
    [ -f "$U/${n}_$m.png" ] || $PY -I $UP "$f" "$U/${n}_$m.png" $m
  done
done
echo done
