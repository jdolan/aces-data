# Nieuport 28: notes

- **28 December: the aircraft is thinned whole.** It had 260,547 triangles all-in. `../../acthin.py nieuport-28`
  takes out what nobody can see and the corners that a flat area does not need, of every part: it has 180,563. The
  airframe went from 114,279 to 90,356 and `propeller-hub.obj`, the rotary engine that turns with the propeller,
  from 103,024 to 54,289. No lip is laid at a hinge and no part is dropped. No skin is named for it: its sheets
  share their corners.
  - Checked by `aces-sources/tools/thin/check.py` against the models before: of 365 million pixels in 528 pictures
    (the whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over
    each way) 14,943 differ and 21 show sky where none was. 11,023 of them are in patches, nearly all one triangle
    under each lower wing root, at (1.175, -0.172, +-0.29), whose baked shadow reads a little lighter now that its
    corners are fewer. `check_aces` 235 of 235. Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`. A thinned OBJ is marked and is not thinned again: to change
    anything earlier, bring back the OBJs from the commit before this one.
