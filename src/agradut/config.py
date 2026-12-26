"""Every number the team may need to change. Units are SI unless the name says otherwise."""

import numpy as np

HALF_SPAN = 0.40

PARAM_NAMES = ["t1", "t2", "n1", "n2", "sweep", "AR"]
LOWER = np.array([0.20, 0.09, 0.12, 0.25, 30.0, 0.7])
UPPER = np.array([0.30, 0.15, 0.18, 0.38, 40.0, 1.1])
START = np.array([0.25, 0.11, 0.15, 0.32, 35.0, 1.0])

# NOTE: Held constant for the first search. See "The shape in six numbers" in docs/design.md.
WING_JOINT = 0.45       # NOTE: n3, fraction of the half span
ROOT_POSITION = 0.40    # NOTE: DR, fraction of the centre length
TAPER = 0.30            # NOTE: TR, tip chord / root chord
ROOT_CHORD = 0.45       # NOTE: fraction of the centre length, replaces CR from the paper

# WARN: Tube size and minimum volume are working assumptions, not measured parts.
# TODO: Measure the real parts, update these values and rerun the search.
TUBE_DIAMETER = 0.063
TUBE_LENGTH = 0.20
TUBE_CLEARANCE = 0.005
MIN_VOLUME = 4.0e-3
TRAILING_EDGE = 1.5e-3

SPEED = 1.0
DENSITY = 998.2
VISCOSITY = 1.003e-3 / DENSITY


def to_real(unit):
    """Map a point in the unit cube to the six design parameters."""
    return LOWER + np.asarray(unit) * (UPPER - LOWER)


def to_unit(params):
    """Map six design parameters to the unit cube."""
    return (np.asarray(params) - LOWER) / (UPPER - LOWER)
