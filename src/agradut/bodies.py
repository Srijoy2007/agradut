"""Reference bodies, simulated with the same mesh settings as the hull."""

import numpy as np

from .foam import Body
from .geometry import CHORD_STATIONS, mesh_volume, naca_half_thickness


def torpedo(volume, fineness=6.0, around=96):
    """Body of revolution with an elliptic nose and a parabolic tail, `fineness` diameters long."""
    nose, tail = 1.0, 2.0
    front = nose * (1 - np.cos(np.linspace(0, np.pi / 2, 30)))
    middle = np.linspace(nose, fineness - tail, 40)[1:-1]
    back = fineness - tail * (1 - np.sin(np.linspace(0, np.pi / 2, 50)))
    radius = np.r_[
        0.5 * np.sqrt(np.maximum(1 - (1 - front / nose) ** 2, 0)),
        np.full(len(middle), 0.5),
        0.5 * (1 - ((back - fineness + tail) / tail) ** 2),
    ]
    x = np.r_[front, middle, back]
    angle = np.linspace(0, 2 * np.pi, around, endpoint=False)
    rings = [np.c_[np.full(around, px), r * np.cos(angle), r * np.sin(angle)]
             for px, r in zip(x[1:-1], radius[1:-1])]
    vertices = np.vstack([*rings, [[x[0], 0, 0]], [[x[-1], 0, 0]]])
    first, last, count = len(vertices) - 2, len(vertices) - 1, len(rings)
    faces = []
    for j in range(around):
        k = (j + 1) % around
        faces += [(first, j, k), (last, (count - 1) * around + k, (count - 1) * around + j)]
        for i in range(count - 1):
            a, b = i * around + j, i * around + k
            faces += [(a, a + around, b), (b, a + around, b + around)]
    faces = np.array(faces)
    size = mesh_volume(vertices, faces)
    if size < 0:
        faces, size = faces[:, ::-1], -size
    scale = (volume / size) ** (1 / 3)
    return Body(vertices * scale, faces, fineness * scale, 0.45 * fineness * scale)


def scaled_to(body, volume):
    """Same shape, uniformly scaled to `volume`."""
    scale = (volume / mesh_volume(body.vertices, body.faces)) ** (1 / 3)
    return Body(body.vertices * scale, body.faces, body.length * scale, body.centre * scale)


def wing_section(chord=0.4, thickness=0.12):
    """Straight NACA wing between two symmetry planes, for checking against published data."""
    slab = chord / 2
    s = CHORD_STATIONS
    y = thickness * naca_half_thickness(s)
    y[-1] = 0
    outline = chord * np.r_[np.c_[s, y][::-1], np.c_[s, -y][1:-1]]
    count = len(outline)
    # NOTE: The section overshoots both symmetry planes, so the mesh cuts it cleanly.
    ends = [np.c_[outline, np.full(count, z)] for z in (-slab / 2, slab * 1.5)]
    faces = []
    for j in range(count):
        k = (j + 1) % count
        faces += [(j, k, j + count), (k, k + count, j + count)]
    half = count // 2
    for j in range(half):
        a, b, c, d = j, j + 1, (count - 1 - j) % count, (count - j) % count
        cap = [f for f in ((a, b, d), (b, c, d)) if len(set(f)) == 3]
        faces += [f[::-1] for f in cap] + [tuple(i + count for i in f) for f in cap]
    vertices, faces = np.vstack(ends), np.array(faces)
    if mesh_volume(vertices, faces) < 0:
        faces = faces[:, ::-1]
    return Body(vertices, faces, chord, chord / 4, slab)
