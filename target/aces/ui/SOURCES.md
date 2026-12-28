# The menus' fonts and pictures: sources

aces's menus are doped linen (`../../../../quetoo/src/cgame/aces/ui/aces.css`, which the client game
loads over Quetoo's look). The client game registers the three faces below by family, and the main
menu shows the two pictures.

The engine ships its own copy of these files from Aces 0.1.1, in quetoo's `src/cgame/aces/ui`, as a new
player's first launch shows them before this data has downloaded. Copy a changed one there. The copy here
serves Aces 0.1.0, which has no other, and can go once nobody runs that.

## `fonts/StardosStencil-Bold.ttf`: the stencil

Stardos Stencil Bold, by Vernon Adams, copied unchanged from
[google/fonts](https://github.com/google/fonts/tree/main/ofl/stardosstencil). It is under the SIL Open
Font License 1.1, whose text is `fonts/StardosStencil-OFL.txt`; "Stardos" and "Stardos Stencil" are its
Reserved Font Names, so a changed copy of it would need another name. The menus' bars, tabs, box
titles, buttons and Home's figures are set in it, as a fuselage's serial was stenciled.

## `fonts/LibreFranklin-Regular.ttf` and `fonts/LibreFranklin-SemiBold.ttf`: the text

Libre Franklin, by Impallari Type, the static Regular and SemiBold copied unchanged from
[impallari/Libre-Franklin](https://github.com/impallari/Libre-Franklin/tree/master/fonts/TTF). Google
Fonts ships it only as a variable font, and the game's SDL_ttf draws a variable font at its default
instance, so the static ones are shipped. It is under the SIL Open Font License 1.1, whose text is
`fonts/LibreFranklin-OFL.txt`. MVC keeps one face to a family, so SemiBold is a family of its own,
`Libre Franklin SemiBold`. The italic, `src/aces/ui/LibreFranklin-Italic.ttf`, is only rendered into
`wordmark.png`, and does not ship.

## `linen.jpg`, `wordmark.png` and `loading.png`: the pictures

Drawn by `scripts/aces/aces_ui.py` (`python3 -I scripts/aces/aces_ui.py`), which writes their masters,
`src/aces/ui/linen.svg`, `wordmark.svg` and `loading.svg`, renders them with headless Chrome, and makes a JPEG of
the linen with ImageMagick. `linen.jpg` (3840 x 2400) is the side of a fuselage: the weave of its
linen, the tapes over its stringers, stitched, the emblem of the Aces icon
(`src/aces/icons/aces-icon.svg`) where a roundel would be, and a data block of the serial B6313, which
was William Barker's Camel, and its weights. It is drawn 16:10, so that a window from 16:10 to
ultrawide crops only its top and bottom, and the emblem and the data block stand in the strips either
side of the menus' pages. `wordmark.png` (1200 x 336) is aces's name, for the corner where Quetoo's logo stands.
`loading.png` (1320 x 510) is aces's name and the emblem, in paper, which the loading and the update
screens show as a watermark at the foot of the right, in place of Quetoo's `ui/loading.png`.
They have no source but the icon and the fonts above, and are this repository's own work.
