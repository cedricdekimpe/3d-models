# SPDX-License-Identifier: GPL-3.0-or-later
"""Gridfinity 1x1 honeycomb stand for a small flat remote.

x = width, y = depth (front is -y), z = up. Prints upright, no support.
usage: python3 holder.py [output folder]     (needs numpy and manifold3d)
"""
import os
import struct
import sys

import manifold3d as m3
import numpy as np

# Gridfinity bin foot (height, width, corner radius), values from gridfinity-rebuilt-openscad
FOOT = [(0.0, 35.6, 0.8), (0.8, 37.2, 1.6), (2.6, 37.2, 1.6), (4.75, 41.5, 3.75)]
DEPTH = 41.5
WIDTH = 41.9                 # above the foot; the cell is 42
ANGLE = 30.0                 # lean, from vertical

# made for a 39.5 x 85 x 7 mm remote with no buttons on its bottom 20 mm
SLOT_W, SLOT_T = 40.3, 7.6
LIP_L, LIP_T = 18.0, 1.6     # front lip, measured along the remote
BACK_L, BACK_T = 55.0, 3.0   # back rest
REAR_T, FLOOR_Z = 2.4, 6.0   # rear strut, floor of the open triangle
HEX, WEB = 6.0, 1.4          # honeycomb: across flats, rib between holes
LOWEST = 6.0                 # lowest point of the slot floor
FRONT_Y = -18.0              # front bottom edge of the slot

a = np.radians(ANGLE)
U = np.array([np.sin(a), np.cos(a)])          # (y, z) up along the remote
N = np.array([np.cos(a), -np.sin(a)])         # (y, z) from its front face to its back
P0 = np.array([FRONT_Y, LOWEST + SLOT_T * np.sin(a)])


def at(s, n):
    return P0 + s * U + n * N


def ring(width, depth, r, z):
    t = np.linspace(0, np.pi / 2, 17)
    pts = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        cx, cy = sx * (width / 2 - r), sy * (depth / 2 - r)
        pts += [(cx + r * np.cos(v), cy + r * np.sin(v), z) for v in t + start * np.pi / 2]
    return pts


def union(parts):
    return m3.Manifold.batch_boolean(list(parts), m3.OpType.Add)


def prism(yz, width):
    """Extrude a (y, z) outline along x, centred."""
    cs = m3.CrossSection([[tuple(map(float, p)) for p in yz]], m3.FillRule.EvenOdd)
    solid = cs.extrude(width).translate((0, 0, -width / 2))
    return solid.transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])


def hexes(origin, along, normal, half_w, s_range, d_range):
    """Honeycomb through a plate: x across, s along the plate, d through it. Points up."""
    step, rise = HEX + WEB, (HEX + WEB) * np.sqrt(3) / 2
    r = HEX / np.sqrt(3)
    cols = int((2 * half_w - HEX) // step) + 1
    rows = int((s_range[1] - s_range[0] - 2 * r) // rise) + 1
    first = (s_range[0] + s_range[1]) / 2 - (rows - 1) * rise / 2
    holes = []
    for i in range(rows):
        n = cols - i % 2
        for j in range(n):
            x, s = (j - (n - 1) / 2) * step, first + i * rise
            pts = []
            for t in np.radians(np.arange(90, 450, 60)):
                for d in d_range:
                    yz = origin + (s + r * np.sin(t)) * along + d * normal
                    pts.append((x + r * np.cos(t), yz[0], yz[1]))
            holes.append(m3.Manifold.hull_points(pts))
    return union(holes)


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def meet(p, dp, q, dq):
    return p + dp * cross(q - p, dq) / cross(dp, dq)


def openings(rear_bottom, back_top):
    """Everything removed from the solid wedge to leave floor, back rest and rear strut."""
    w = (back_top - rear_bottom) / np.linalg.norm(back_top - rear_bottom)   # up the strut
    m = np.array([-w[1], w[0]])                                             # into the triangle
    back = at(0, SLOT_T + BACK_T)
    floor, flat = np.array([0.0, FLOOR_Z]), np.array([1.0, 0.0])
    strut = rear_bottom + REAR_T * m
    v1, v2, v3 = meet(back, U, floor, flat), meet(strut, w, floor, flat), meet(back, U, strut, w)
    cs = m3.CrossSection([[tuple(map(float, v)) for v in (v1, v2, v3)]], m3.FillRule.EvenOdd)
    cs = cs.offset(-2.0, m3.JoinType.Round).offset(2.0, m3.JoinType.Round, circular_segments=64)
    cavity = cs.extrude(60).translate((0, 0, -30)).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
    return union([
        cavity,
        hexes(P0, U, N, 18.0, (5.0, 45.0), (SLOT_T - 0.1, SLOT_T + BACK_T + 0.1)),
        hexes(rear_bottom, w, m, 18.0, (3.5, 38.5), (-0.5, REAR_T + 0.1)),
        hexes(np.array([0.0, 0.0]), flat, np.array([0.0, 1.0]), 15.5, (-5.0, 15.5), (-1, FLOOR_Z + 0.1)),
    ])


def holder():
    foot = union(m3.Manifold.hull_points(ring(w0, w0, r0, z0) + ring(w1, w1, r1, z1))
                 for (z0, w0, r0), (z1, w1, r1) in zip(FOOT, FOOT[1:]))
    top = FOOT[-1][0]
    outline = union([
        m3.Manifold.hull_points(ring(41.5, DEPTH, 3.75, top) + ring(WIDTH, DEPTH, 1.5, top + 1)),
        m3.Manifold.hull_points(ring(WIDTH, DEPTH, 1.5, top + 1) + ring(WIDTH, DEPTH, 1.5, 80)),
    ])
    rear_bottom = np.array([DEPTH / 2, top])
    back_top = at(BACK_L, SLOT_T + BACK_T)
    down = (rear_bottom - back_top) / np.linalg.norm(rear_bottom - back_top)
    lip0 = at(0, -LIP_T)
    lip_at_front = lip0 + U * (-DEPTH / 2 - lip0[0]) / U[0]
    side = [(-DEPTH / 2, top), rear_bottom,
            back_top + 0.8 * down, back_top - 0.8 * N,
            at(BACK_L, SLOT_T) + 0.8 * N, at(BACK_L - 0.8, SLOT_T),
            at(LIP_L, SLOT_T), at(LIP_L, 0),
            at(LIP_L, -LIP_T + 0.5), at(LIP_L - 0.5, -LIP_T),
            lip_at_front]
    slot = prism([at(0, 0), at(LIP_L - 0.8, 0), at(LIP_L, -0.8), at(LIP_L + 2, -0.8),
                  at(LIP_L + 2, SLOT_T), at(0, SLOT_T)], SLOT_W)
    return (foot + ((prism(side, WIDTH) ^ outline) - slot)) - openings(rear_bottom, back_top)


def gauge():
    """Flat ring with the exact slot section, to check the play before the real print."""
    def box(w, d, h):
        return m3.Manifold.cube((w, d, h), True).translate((0, 0, h / 2))
    return box(WIDTH, SLOT_T + 2 * LIP_T, 6) - box(SLOT_W, SLOT_T, 20)


def save_stl(path, M):
    mesh = M.to_mesh()
    V = np.asarray(mesh.vert_properties)[:, :3]
    T = np.asarray(mesh.tri_verts)
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(T)))
        for tri in V[T]:
            n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *tri.ravel(), 0))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    save_stl(os.path.join(out, "gridfinity_1x1_remote_holder.stl"), holder())
    save_stl(os.path.join(out, "fit_test.stl"), gauge())
