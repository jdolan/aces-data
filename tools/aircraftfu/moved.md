# Where the originals went

A recipe under scripts/aces/aircraft that still reads `$ACES_SOURCES/...` (aces-sources, a folder that is not in any repository) finds its files here instead.
`tools/aircraftfu/original.sh NAME PATH` looks in the first place, then the second. Made by `originals.py`; the aces-sources copies were not removed.

- Public: `src/aces/models/aircraft/NAME/` in aces-data (branch `originals`). FlightGear downloads keep only their Models folder and the small text files beside it.
- Private: `aircraft/NAME/` in aces-data-private. Prepared copies are at `aircraft/NAME/prepared/<the old path under aces-sources>`.

| Old path under aces-sources | Now |
|---|---|
| `dh2/dl/x/Airco-DH2` | public `src/aces/models/aircraft/airco-dh2/` |
| `albatros-dl/x/Albatros-BII` | public `src/aces/models/aircraft/albatros-b2/` |
| `albatros-c3/dl` | public `src/aces/models/aircraft/albatros-c3/` |
| `albatros-d1/dl` | public `src/aces/models/aircraft/albatros-d1/` |
| `albatros-d3/dl` | public `src/aces/models/aircraft/albatros-d3/` |
| `sva5/dl/x/Ansaldo-SVA5` | public `src/aces/models/aircraft/ansaldo-sva5/` |
| `dl-Breguet-14/x/Breguet-14` | public `src/aces/models/aircraft/breguet-14/` |
| `dl-Caproni-Ca3/x/Caproni-Ca3` | public `src/aces/models/aircraft/caproni-ca3/` |
| `caudron-g3/dl/x/Caudron-G3` | public `src/aces/models/aircraft/caudron-g3/` |
| `caudron-g4/dl/x/Caudron-G4` | public `src/aces/models/aircraft/caudron-g4/` |
| `fg-src/dr1` | public `src/aces/models/aircraft/fokker-dr1/` |
| `fokker-e3/dl/x/Fokker-Eindecker-EIII` | public `src/aces/models/aircraft/fokker-e3/` |
| `gotha-g5/dl/x/Gotha-G-V` | public `src/aces/models/aircraft/gotha-g5/` |
| `hp-o400/dl/x/Handley-Page-O-400` | public `src/aces/models/aircraft/handley-page-o400/` |
| `nieuport11/dl/x/Nieuport-11` | public `src/aces/models/aircraft/nieuport-11/` |
| `raf-be12/dl` | public `src/aces/models/aircraft/raf-be12/` |
| `se5a/dl/x/RAF-S-E-5` | public `src/aces/models/aircraft/raf-se5a/` |
| `camel-dl/x/sopwithCamel` | public `src/aces/models/aircraft/sopwith-camel/` |
| `fg-src/spad7` | public `src/aces/models/aircraft/spad-s7/` |
| `fokker-d8/fokker-d8.zip` | public `src/aces/models/aircraft/fokker-d8/` |
| `aeg-g4/aeg_g.iv__57418.glb` | public `src/aces/models/aircraft/aeg-g4/` |
| `rumper-c4/rumpler_c.iv__c.850016.glb` | public `src/aces/models/aircraft/rumpler-c4/` |
| `sopwith-dolphin/sopwith_5f.1_dolphin.glb` | public `src/aces/models/aircraft/sopwith-dolphin/` |
| `sopwith-pup/sopwith_pup.glb` | public `src/aces/models/aircraft/sopwith-pup/` |
| `sopwith-snipe/sopwith_7f.1_snipe.glb` | public `src/aces/models/aircraft/sopwith-snipe/` |
| `sopwith-strutter/sopwith_1_12_strutter.glb` | public `src/aces/models/aircraft/sopwith-strutter/` |
| `sopwith-triplane/sopwith_triplane.glb` | public `src/aces/models/aircraft/sopwith-triplane/` |
| `zeppelin-staaken/zeppelin-staaken_r.vi__r.3916.glb` | public `src/aces/models/aircraft/staaken-r6/` |
| `bristol-scout/dl/Bristol-Scout` | private `aircraft/bristol-scout/Bristol-Scout/` |
| `albatros-c3/extra` | public `src/aces/models/aircraft/albatros-c3/extra/` |
| `albatros-d3/extra` | public `src/aces/models/aircraft/albatros-d3/extra/` |
| `fokker-d7/FokkerDVII_multiobject.fbx` | private `aircraft/fokker-d7/FokkerDVII_multiobject.fbx` |
| `fokker-d7/FokkerDVII_Source.blend` | private `aircraft/fokker-d7/FokkerDVII_Source.blend` |
| `fokker-d7/Fokker_DVII_Textures.rar` | private `aircraft/fokker-d7/Fokker_DVII_Textures/` |
| `fokker-d7/Fokker_DVII_Additional_Textures.rar` | private `aircraft/fokker-d7/Fokker_DVII_Additional_Textures/` |
| `halberstadt` | private `aircraft/halberstadt-d3/` |
| `nieuport-n28` | private `aircraft/nieuport-28/` |
| `nieuport-n17/Nieuport XVII_12_0_4.zip` | private `aircraft/nieuport-17/Nieuport_XVII_12_0_4/` |
| `pfalz-d3/xplane-Pfalz-DIII1_0_2.zip` | private `aircraft/pfalz-d3/xplane-Pfalz-DIII1_0_2/` |
| `siemens-schuckert-d4/Siemens Schuckert D-IV .zip` | private `aircraft/siemens-schuckert-d4/Siemens_Schuckert_D-IV/` |
| `spad13/SPAD_XIII.zip` | private `aircraft/spad-s13/SPAD_XIII/` |
| `albatros-d5a/Albatros_DVa.zip` | private `aircraft/albatros-d5/Albatros_DVa/` |
| `dh2/up` | private `aircraft/airco-dh2/prepared/dh2/up` |
| `albatros-b2-up` | private `aircraft/albatros-b2/prepared/albatros-b2-up` |
| `albatros-c3/up` | private `aircraft/albatros-c3/prepared/albatros-c3/up` |
| `albatros-d1/up` | private `aircraft/albatros-d1/prepared/albatros-d1/up` |
| `albatros-d3/up` | private `aircraft/albatros-d3/prepared/albatros-d3/up` |
| `albatros-d5a/up` | private `aircraft/albatros-d5/prepared/albatros-d5a/up` |
| `albatros-d5a/prop` | private `aircraft/albatros-d5/prepared/albatros-d5a/prop` |
| `sva5/up` | private `aircraft/ansaldo-sva5/prepared/sva5/up` |
| `breguet-14-up` | private `aircraft/breguet-14/prepared/breguet-14-up` |
| `breguet14` | private `aircraft/breguet-14/prepared/breguet14` |
| `bristol-scout/up` | private `aircraft/bristol-scout/prepared/bristol-scout/up` |
| `ca3` | private `aircraft/caproni-ca3/prepared/ca3` |
| `caudron-g3-up` | private `aircraft/caudron-g3/prepared/caudron-g3-up` |
| `caudron-g3` | private `aircraft/caudron-g3/prepared/caudron-g3` |
| `caudron-g4-up` | private `aircraft/caudron-g4/prepared/caudron-g4-up` |
| `caudron-g4` | private `aircraft/caudron-g4/prepared/caudron-g4` |
| `hp-o400/up` | private `aircraft/handley-page-o400/prepared/hp-o400/up` |
| `nieuport-n17/up` | private `aircraft/nieuport-17/prepared/nieuport-n17/up` |
| `pfalz-d3/tex.zip` | private `aircraft/pfalz-d3/prepared/pfalz-d3/tex.zip` |
| `raf-be12/up` | private `aircraft/raf-be12/prepared/raf-be12/up` |
| `se5a/up` | private `aircraft/raf-se5a/prepared/se5a/up` |
| `se5a` | private `aircraft/raf-se5a/prepared/se5a` |
| `siemens-schuckert-d4/up` | private `aircraft/siemens-schuckert-d4/prepared/siemens-schuckert-d4/up` |
| `siemens-schuckert-d4/unwrapped` | private `aircraft/siemens-schuckert-d4/prepared/siemens-schuckert-d4/unwrapped` |
| `camel/up` | private `aircraft/sopwith-camel/prepared/camel/up` |
| `spad13/up` | private `aircraft/spad-s13/prepared/spad13/up` |
| `albatros/stage` | private `aircraft/albatros-b2/prepared/albatros/stage` |
| `albatros/tmp` | private `aircraft/albatros-b2/prepared/albatros/tmp` |
| `albatros-d3/clean` | private `aircraft/albatros-d3/prepared/albatros-d3/clean` |

Not moved: pictures, photos and other folders that are not originals, and aircraft that no recipe reads an original for (the Zeppelin makes its own mesh).
The Nieuport 28 FBX is in two parts: run its `.join.sh`. Of an unpacked download, `albatros-d5a/x/Albatros_DVa` is private `aircraft/albatros-d5/Albatros_DVa/`.
