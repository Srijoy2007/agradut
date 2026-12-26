"""Quick physics for testing the optimiser without CFD.

WARN: Never report these numbers as results. Drag is flat-plate friction with a thickness
correction. Pitch comes from a flat vortex lattice, with no thickness or viscosity.
"""

import numpy as np

from . import config as cfg


def friction_drag(hull, speed=cfg.SPEED):
    """Fully turbulent skin friction in newtons, using the ITTC 1957 line."""
    z, width, chord, _, _, arc = hull.strips()
    friction = 0.075 / (np.log10(speed * chord / cfg.VISCOSITY) - 2) ** 2
    t = hull.thickness_ratio(z)
    form = 1 + 2 * t + 60 * t**4
    return float(cfg.DENSITY * speed**2 * width * (friction * form * arc).sum())


def vortex_lattice(leading_edge, trailing_edge, half_span, spanwise=20, chordwise=6):
    """Lift slope times area per radian, and the x position of the neutral point."""
    edges = half_span * np.sin(np.linspace(-np.pi / 2, np.pi / 2, 2 * spanwise + 1))
    left, right = edges[:-1], edges[1:]
    middle = (left + right) / 2
    row = np.arange(chordwise)[:, None]

    def panel_x(z, fraction):
        chord = trailing_edge(z) - leading_edge(z)
        return (leading_edge(z) + chord * (row + fraction) / chordwise).ravel()

    x1, x2 = panel_x(left, 0.25), panel_x(right, 0.25)
    x = panel_x(middle, 0.75)[:, None]
    z1, z2, z = (np.tile(a, chordwise) for a in (left, right, middle))
    z = z[:, None]

    r1, r2 = np.hypot(x - x1, z - z1), np.hypot(x - x2, z - z2)
    cross = (x - x1) * (z - z2) - (x - x2) * (z - z1)
    along = ((x2 - x1) * (x - x1) + (z2 - z1) * (z - z1)) / r1
    along -= ((x2 - x1) * (x - x2) + (z2 - z1) * (z - z2)) / r2
    # NOTE: A bound vortex induces nothing on its own line, where `cross` is zero.
    inline = np.abs(cross) < 1e-12
    wash = np.where(inline, 0, along / np.where(inline, 1, cross))
    wash += (1 + (x - x1) / r1) / (z1 - z) - (1 + (x - x2) / r2) / (z2 - z)

    circulation = np.linalg.solve(wash / (4 * np.pi), -np.ones(len(x1)))
    lift = 2 * circulation * (z2 - z1)
    return lift.sum(), (lift * (x1 + x2) / 2).sum() / lift.sum()


def evaluate(hull):
    """Drag in newtons and static margin as a fraction of the centre length."""
    # WARN: The centre of gravity is assumed to sit at the centroid of the enclosed volume.
    _, neutral = vortex_lattice(hull.leading_edge, hull.trailing_edge, hull.half_span)
    return friction_drag(hull), float((neutral - hull.centroid()) / hull.length)
