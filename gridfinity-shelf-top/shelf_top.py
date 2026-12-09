#!/usr/bin/env python3
"""One-piece Gridfinity top for the "Modular Desk Shelf", 19 mm dowel version.

It rests on the six dowels through six grooves in its underside: no clips, no screws.
Printed flat, grid up, no support. x = between the two walls, y = shelf depth, z = up.

usage: python3 shelf_top.py [output folder]     (needs numpy and manifold3d)

Copyright (C) 2026 Cedric Dekimpe. SPDX-License-Identifier: GPL-3.0-or-later
"""
import os
import struct
import sys

import manifold3d as m3
import numpy as np

# Gridfinity baseplate
PITCH, GRID_H = 42.0, 4.6          # 4.65 nominal, trimmed so the ridges stay 0.1 mm wide
SOCKET = [(0.0, 36.3, 1.15), (0.7, 37.7, 1.85), (2.5, 37.7, 1.85), (4.65, 42.0, 4.0)]
                                   # (height above the floor, width, corner radius)

# shelf
DOWEL_R = 9.5
DOWELS = [y - 100.0 for y in (15, 49, 83, 117, 151, 185)]   # along the 200 mm deep walls
DEPTH = 194.0
GAP = 0.2                          # play on each side, between the two walls

# grooves
GROOVE_D = 1.5                     # how far the dowels enter the underside
GROOVE_C = 3.9                     # half width of the groove ceiling; flanks at 45 degrees
FLOOR = 1.0                        # material left above a groove, under the bins
BASE = GROOVE_D + FLOOR

# file name, distance between the two walls, cells across
SIZES = (("gridfinity_shelf_top_4x4", 198.0, 4),
         ("gridfinity_shelf_top_2x4", 103.0, 2))
CELLS_DEEP = 4


def ring(width, depth, r, z):
    """Points of a rounded rectangle centred on the origin."""
    a = np.linspace(0, np.pi / 2, 17)
    pts = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        cx, cy = sx * (width / 2 - r), sy * (depth / 2 - r)
        for t in a + start * np.pi / 2:
            pts.append((cx + r * np.cos(t), cy + r * np.sin(t), z))
    return pts


def union(parts):
    return m3.Manifold.batch_boolean(list(parts), m3.OpType.Add)


def socket():
    return union(m3.Manifold.hull_points(ring(w0, w0, r0, z0) + ring(w1, w1, r1, z1))
                 for (z0, w0, r0), (z1, w1, r1) in zip(SOCKET, SOCKET[1:]))


def cells(across):
    return [((i - (across - 1) / 2) * PITCH, (j - (CELLS_DEEP - 1) / 2) * PITCH)
            for i in range(across) for j in range(CELLS_DEEP)]


def groove(y, width):
    low = GROOVE_C + GROOVE_D + 0.05
    pts = [(sx * (width / 2 + 1), y + sy * w, z) for sx in (-1, 1) for sy in (-1, 1)
           for w, z in ((low, -0.05), (GROOVE_C, GROOVE_D))]
    return m3.Manifold.hull_points(pts)


def shelf_top(between_walls, across):
    width = between_walls - 2 * GAP
    height = BASE + GRID_H
    body = m3.Manifold.hull_points(ring(width, DEPTH, 4, 0) + ring(width, DEPTH, 4, height))
    cut = socket().translate((0, 0, BASE))
    body -= union(cut.translate((x, y, 0)) for x, y in cells(across))
    return body - union(groove(y, width) for y in DOWELS)


def fit_test():
    """A 10 mm slice of the underside: checks the dowel spacing in a few minutes."""
    between_walls = SIZES[0][1]
    width = between_walls - 2 * GAP
    strip = shelf_top(between_walls, SIZES[0][2])
    strip = strip.trim_by_plane((-1, 0, 0), width / 2 - 10).trim_by_plane((0, 0, -1), -BASE)
    return strip.translate((width / 2 - 5, 0, 0))


def save_stl(path, solid, step=0.001):
    """Binary STL, with vertices closer than the step merged."""
    g = solid.to_mesh64()
    vertices = np.array(g.vert_properties)[:, :3]
    triangles = np.array(g.tri_verts, dtype=np.int64)
    key = np.round(vertices / step).astype(np.int64)
    _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    triangles = inverse.reshape(-1)[triangles]
    vertices = vertices[first]
    keep = ((triangles[:, 0] != triangles[:, 1]) & (triangles[:, 1] != triangles[:, 2])
            & (triangles[:, 0] != triangles[:, 2]))
    tri = vertices[triangles[keep]]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(normal, axis=1)
    length[length == 0] = 1
    out = np.zeros(len(tri), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    out["n"] = normal / length[:, None]
    out["v"] = tri.reshape(len(tri), 9)
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(tri)) + out.tobytes())


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(folder, exist_ok=True)
    parts = [(name, shelf_top(between, across)) for name, between, across in SIZES]
    for name, solid in parts + [("fit_test", fit_test())]:
        save_stl(os.path.join(folder, name + ".stl"), solid)
        x0, y0, z0, x1, y1, z1 = solid.bounding_box()
        print(f"{name}.stl: {x1 - x0:.1f} x {y1 - y0:.1f} x {z1 - z0:.1f} mm")
