"""Hull shape from six numbers: Bezier planform with stretched NACA 0012 sections.

Axes: x runs aft from the nose, y points up, z runs along the span.
"""

import numpy as np

from . import config as cfg

_T = np.linspace(0, 1, 201)
_BERNSTEIN = np.stack([(1 - _T) ** 3, 3 * _T * (1 - _T) ** 2, 3 * _T**2 * (1 - _T), _T**3])

# NOTE: Cosine spacing puts more chordwise stations at the leading and trailing edges.
CHORD_STATIONS = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 81)))


def naca_half_thickness(s):
    """NACA 00xx half thickness divided by (thickness ratio * chord), closed trailing edge."""
    return 5 * (0.2969 * np.sqrt(s) - 0.1260 * s - 0.3516 * s**2 + 0.2843 * s**3 - 0.1036 * s**4)


class Hull:
    """One hull. `params` follows the order of `config.PARAM_NAMES`."""

    def __init__(self, params):
        self.params = np.asarray(params, dtype=float)
        self.t1, self.t2, n1, n2, sweep, aspect = self.params
        self.half_span = cfg.HALF_SPAN
        self.length = self.half_span / aspect
        self.joint = cfg.WING_JOINT * self.half_span

        slope = np.tan(np.radians(sweep))
        root = cfg.ROOT_CHORD * self.length
        offset = cfg.ROOT_POSITION * self.length
        self._front = (offset, slope)
        self._rear = (offset + root, slope + (cfg.TAPER - 1) * root / self.half_span)

        # NOTE: Control points 2 and 3 lie on the straight wing edge, so the blend has no kink.
        z = np.array([0, n1 * self.half_span, n2 * self.half_span, self.joint])
        front, rear = self._line(self._front, z), self._line(self._rear, z)
        self._z = z @ _BERNSTEIN
        self._x_front = np.array([0, 0, front[2], front[3]]) @ _BERNSTEIN
        self._x_rear = np.array([self.length, self.length, rear[2], rear[3]]) @ _BERNSTEIN

    @staticmethod
    def _line(edge, z):
        return edge[0] + edge[1] * z

    def leading_edge(self, z):
        z = np.abs(z)
        body = np.interp(z, self._z, self._x_front)
        return np.where(z < self.joint, body, self._line(self._front, z))

    def trailing_edge(self, z):
        z = np.abs(z)
        body = np.interp(z, self._z, self._x_rear)
        return np.where(z < self.joint, body, self._line(self._rear, z))

    def chord(self, z):
        return self.trailing_edge(z) - self.leading_edge(z)

    def thickness_ratio(self, z):
        """Equation 1 of the paper, then constant t2 out to the tip."""
        ratio = np.minimum(np.abs(z) / self.joint, 1)
        return (1 - ratio) * self.t1 + ratio * self.t2

    def half_thickness(self, s, z):
        """Half thickness at chord fraction `s`, with the trailing edge opened for printing."""
        section = self.thickness_ratio(z) * self.chord(z) * naca_half_thickness(s)
        return section + s * cfg.TRAILING_EDGE / 2

    def strips(self, count=80):
        """Per-strip centre z, width, chord, section area, x-moment of area and skin arc length."""
        edges = np.linspace(0, self.half_span, count + 1)
        z = (edges[1:] + edges[:-1]) / 2
        chord = self.chord(z)
        y = self.half_thickness(CHORD_STATIONS[:, None], z[None])
        ds = np.diff(CHORD_STATIONS)[:, None]
        mid_s = (CHORD_STATIONS[1:, None] + CHORD_STATIONS[:-1, None]) / 2
        slice_area = (y[1:] + y[:-1]) * ds * chord
        moment = (slice_area * (self.leading_edge(z) + mid_s * chord)).sum(0)
        arc = 2 * np.hypot(ds * chord, np.diff(y, axis=0)).sum(0)
        return z, self.half_span / count, chord, slice_area.sum(0), moment, arc

    def volume(self):
        _, width, _, area, _, _ = self.strips()
        return 2 * width * area.sum()

    def centroid(self):
        _, _, _, area, moment, _ = self.strips()
        return moment.sum() / area.sum()

    def planform_area(self):
        _, width, chord, _, _, _ = self.strips()
        return 2 * width * chord.sum()

    def tube_space(self):
        """Start and end x of the longest centreline cylinder that fits, clearance included."""
        radius = cfg.TUBE_DIAMETER / 2 + cfg.TUBE_CLEARANCE
        x, z = np.meshgrid(np.linspace(0, self.length, 401), np.linspace(0, radius, 15))
        s = (x - self.leading_edge(z)) / self.chord(z)
        inside = (s >= 0) & (s <= 1)
        height = np.where(inside, self.half_thickness(np.clip(s, 0, 1), z), -1)
        fits = (height >= np.sqrt(np.maximum(radius**2 - z**2, 0))).all(0)
        # NOTE: A NACA section has one thickness peak, so the fitting stations are contiguous.
        index = np.flatnonzero(fits)
        return (x[0, index[0]], x[0, index[-1]]) if len(index) else (0.0, 0.0)

    def tube_length(self):
        start, end = self.tube_space()
        return end - start

    def mesh(self, stations=121):
        """Closed surface as (vertices, triangles) with outward normals."""
        body = np.linspace(0, self.joint, stations // 2)
        wing = np.linspace(self.joint, self.half_span, stations // 3)
        half = np.unique(np.r_[body, wing])
        spans = np.r_[-half[:0:-1], half]
        upper, lower = CHORD_STATIONS[::-1], CHORD_STATIONS[1:]

        rings = []
        for z in spans:
            x = self.leading_edge(z) + self.chord(z) * np.r_[upper, lower]
            y = np.r_[self.half_thickness(upper, z), -self.half_thickness(lower, z)]
            rings.append(np.c_[x, y, np.full(len(x), z)])
        vertices = np.vstack(rings)

        size, faces = len(rings[0]), []
        for i in range(len(spans) - 1):
            for j in range(size):
                a, b = i * size + j, i * size + (j + 1) % size
                faces += [(a, b, a + size), (b, b + size, a + size)]
        for base, flip in ((0, True), ((len(spans) - 1) * size, False)):
            for j in range(size // 2):
                a, b, c, d = j, j + 1, size - 2 - j, size - 1 - j
                cap = [(a, b, d)] + ([(b, c, d)] if c != b else [])
                faces += [tuple(base + k for k in (f[::-1] if flip else f)) for f in cap]
        faces = np.array(faces)
        if mesh_volume(vertices, faces) < 0:
            faces = faces[:, ::-1]
        return vertices, faces


def mesh_volume(vertices, faces):
    """Signed volume of a closed triangle surface. Positive when normals point outward."""
    t = vertices[faces]
    return np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
