"""Geometry rules every hull must pass before it is simulated."""

import numpy as np

from . import config as cfg


def violations(hull, min_volume=cfg.MIN_VOLUME):
    """Fraction by which each rule is broken. Zero means the rule passes."""
    needed = cfg.TUBE_LENGTH + 2 * cfg.TUBE_CLEARANCE
    chord = hull.chord(np.linspace(0, hull.joint, 60))
    return {
        "volume": float(max(0, 1 - hull.volume() / min_volume)),
        "tube": float(max(0, 1 - hull.tube_length() / needed)),
        "outline": float(max(0, np.diff(chord).max() / hull.length)),
    }


def total_violation(hull, min_volume=cfg.MIN_VOLUME):
    return sum(violations(hull, min_volume).values())


def passes(hull, min_volume=cfg.MIN_VOLUME):
    return total_violation(hull, min_volume) <= 1e-9
