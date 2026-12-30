# Nieuport 28: notes

- **28 December: the aircraft is thinned whole.** It had 260,547 triangles all-in. `tools/aircraftfu/convert/acthin.py nieuport-28` takes
  out what nobody can see and the corners that a flat area does not need, of every part: it has 182,888. The airframe
  went from 114,279 to 92,604 (17,647 of them unseen) and `propeller-hub.obj`, the rotary engine that turns with the
  propeller, from 103,024 to 54,310. No lip is laid at a hinge and no part is dropped. No skin is named for it: its
  sheets share their corners.
  - Checked by `aces-sources/tools/thin/check.py` against the models before: of 367 million pixels in 531 pictures (the
    whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
    14,539 differ; 406 show sky where none was, 3 of them through the skin. 10,537 of them are in patches, nearly all
    one triangle under each lower wing root, at (1.175, -0.172, +-0.29), whose baked shadow reads a little lighter now
    that its corners are fewer.
  - **Thinned twice, the second time (29 December) for the seat.** The first thinning (180,563 triangles) shut hairlines
    in the pictures from the pilot's eye, as it does in those from outside, and took faces low on the right wall ahead
    of the seat, about (1.84, 0.35, -0.47), that a head which leans in the cockpit sees: a band of sky, 12,537 pixels in
    the worst picture. `acthin.py` shuts no hairline from an eye now, and looks from where the eye rests and from some
    3,000 places in open air within 20 cm of it (23 of the 26 corners of that box are in open air here). The airframe
    keeps 2,248 triangles more. The other parts differ by a few triangles each, as `acthin.py` has changed since the
    first thinning: each part is looked at from the seat behind its company, and a corner that meets another part stays
    where it is.
  - Checked from the seat by `aces-sources/tools/thin/seat.py` against the models before: from where the eye rests and
    from 48 places in open air about it, 4,050 pictures of 16 million pixels at the scale of the zoom. 36 pixels show
    sky where none was near, none of them in a patch and none from where the eye rests; the most in one picture is 5.
    The first thinning showed 43,763.
  - The crack survey (`aces-sources/tools/seams`) finds 6.7 m of crack before and 9.1 m after, and sky through 0.6 m of
    it before and 1.1 m after (0.9 m at the first thinning). The rise is not sky that anyone sees. Each of the 17 places
    where it finds sky after was drawn with the models before and after (`cracklook.py`). Nine are in the forward
    fuselage (`fuselage` and `cockpit`, x from 1.99 to 2.35), drawn from an eye inside it, 0.3 m in from the wall: the
    faces that the seat sees now end in open rims, and the wall's inner faces beside them, which nobody sees, are gone.
    Two are between the engine and the cockpit (`wings`, about (2.02, 0.69, 0.19)), from an eye inside the fuselage as
    well. The tyres' six are main's own, the same picture on both. `check_aces` passes. Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`. A thinned OBJ is marked and is not thinned again: to change
    anything earlier, bring back the OBJs from 2f4b68f2, the commit before the first thinning.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 3,956 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 182,888 to 186,844. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 19 pixels of new sky through the skin in 6,260 pictures; from the
  seat, 21 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.
