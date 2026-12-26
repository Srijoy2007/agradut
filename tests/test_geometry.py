from collections import Counter

import numpy as np
import pytest

from agradut import config as cfg
from agradut.export import write_stl
from agradut.geometry import Hull, mesh_volume
from agradut.rules import passes, violations

RANDOM = [cfg.to_real(u) for u in np.random.default_rng(1).random((8, 6))]


@pytest.mark.parametrize("params", [cfg.START, *RANDOM])
def test_mesh_is_watertight_and_matches_volume(params):
    hull = Hull(params)
    vertices, faces = hull.mesh()
    edges = Counter((int(f[i]), int(f[(i + 1) % 3])) for f in faces for i in range(3))
    assert all(n == 1 and edges[(b, a)] == 1 for (a, b), n in list(edges.items()))
    assert mesh_volume(vertices, faces) == pytest.approx(hull.volume(), rel=0.01)


def test_start_shape_passes_every_rule():
    hull = Hull(cfg.START)
    assert passes(hull), violations(hull)
    assert hull.length == pytest.approx(0.40)


def test_short_body_cannot_hold_the_tube():
    params = cfg.START.copy()
    params[5] = 1.5
    assert violations(Hull(params))["tube"] == 1.0


def test_outline_is_smooth_at_the_wing_joint():
    hull = Hull(cfg.START)
    step = 1e-3
    for edge in (hull.leading_edge, hull.trailing_edge):
        before = (edge(hull.joint) - edge(hull.joint - step)) / step
        after = (edge(hull.joint + step) - edge(hull.joint)) / step
        assert before == pytest.approx(after, abs=0.03)


def test_stl_size(tmp_path):
    hull = Hull(cfg.START)
    write_stl(hull, tmp_path / "hull.stl")
    assert (tmp_path / "hull.stl").stat().st_size == 84 + 50 * len(hull.mesh()[1])


def test_step_solid_matches_volume():
    pytest.importorskip("cadquery")
    from agradut.export import hull_solid

    hull = Hull(cfg.START)
    solid = hull_solid(hull)
    assert solid.isValid()
    assert solid.Volume() / 1e9 == pytest.approx(hull.volume(), rel=0.02)
