from collections import Counter

import numpy as np
import pytest

from agradut import bodies, foam
from agradut import config as cfg
from agradut.geometry import Hull, mesh_volume


def assert_closed(body):
    edges = Counter((int(f[i]), int(f[(i + 1) % 3])) for f in body.faces for i in range(3))
    assert all(n == 1 and edges[(b, a)] == 1 for (a, b), n in list(edges.items()))


def test_torpedo_has_the_requested_volume():
    body = bodies.torpedo(4e-3)
    assert_closed(body)
    assert mesh_volume(body.vertices, body.faces) == pytest.approx(4e-3)
    assert body.length / np.ptp(body.vertices[:, 1]) == pytest.approx(6, rel=0.01)


def test_scaling_keeps_the_shape():
    body = foam.Body.from_hull(Hull(cfg.START))
    small = bodies.scaled_to(body, 4e-3)
    assert mesh_volume(small.vertices, small.faces) == pytest.approx(4e-3)
    assert np.ptp(small.vertices[:, 2]) / small.length == pytest.approx(2)


def test_wing_section_is_closed():
    body = bodies.wing_section()
    assert_closed(body)
    area = mesh_volume(body.vertices, body.faces) / (2 * body.slab)
    assert area == pytest.approx(0.0822 * body.length**2, rel=0.01)


def write_forces(case, force, moment):
    folder = case / "postProcessing" / "forces" / "0"
    folder.mkdir(parents=True)
    for name, row in (("force.dat", force), ("moment.dat", moment)):
        text = " ".join(map(str, row))
        (folder / name).write_text("# Time total\n" + f"1 ({text})\n" * 5)


def test_load_is_doubled_and_rotated(tmp_path):
    write_forces(tmp_path, [1.0, 2.0, 0.0], [0.0, 0.0, 0.3])
    load = foam.read_load(tmp_path, 90)
    assert (load.drag, load.lift, load.moment) == pytest.approx((4, -2, 0.6))
    assert foam.read_load(tmp_path, 0, mirrored=False).drag == 1


def test_lift_behind_the_centre_is_stable():
    low = foam.Load(1, 0, 0, 0, 0)
    high = foam.Load(1, 10, 0.4, 10, 0)
    assert foam.static_margin(low, high, 0.4) == pytest.approx(0.1)


def test_every_template_value_is_supplied():
    body = bodies.wing_section()
    values = foam._mesh_values(body, foam.COARSE, 4)
    values |= foam._flow_values(body, 1, 4, 10, 4)
    for path in (foam.files("agradut") / "templates").iterdir():
        assert "@" not in foam._fill(path.name, values)
