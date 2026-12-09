# Gridfinity top for the Modular Desk Shelf

A one-piece Gridfinity baseplate that rests on the six 19 mm dowels of samuelge's
[Modular Desk Shelf](https://makerworld.com/en/models/2411775), through six grooves in its
underside. Two sizes: 4x4 (198 mm between the walls) and 2x4 (103 mm).

Print files and photos:
[MakerWorld](https://makerworld.com/en/models/3780271-gridfinity-top-for-modular-desk-shelf-4x4-2x4),
[Thingiverse](https://www.thingiverse.com/thing:7448561).

One Python script writes the two STL files and a fit test:

    pip install numpy manifold3d
    python3 shelf_top.py

The dimensions are constants at the top of `shelf_top.py`. Only the values given there have
been printed.

## Licence

- `shelf_top.py`: GPL-3.0-or-later (see `../LICENSE`)
- the STL and 3MF files built from it: CC BY-SA 4.0

## Credits

- Modular Desk Shelf and its drawers by samuelge: this is an independent accessory, none of
  their files are included
- Gridfinity by Zack Freedman
- Fit checked against the bin foot dimensions of kennetek/gridfinity-rebuilt-openscad
- Designed with the help of an AI assistant (Claude), printed and tested by the author
