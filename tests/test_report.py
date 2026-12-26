import numpy as np

from agradut import config as cfg
from agradut import foam, report
from agradut.cli import main
from agradut.estimate import evaluate
from agradut.geometry import mesh_volume
from agradut.study import Study


def test_sensitivity_finds_the_only_active_parameter():
    points = np.random.default_rng(0).random((30, 3))
    share = report.sensitivity(points, points[:, 1] ** 2)
    assert share.argmax() == 1
    assert share[1] > 0.9


def test_sensitivity_shares_add_up_for_an_additive_function():
    points = np.random.default_rng(0).random((40, 3))
    share = report.sensitivity(points, points @ [3.0, 2.0, 1.0])
    np.testing.assert_allclose(share, np.array([9, 4, 1]) / 14, atol=0.03)


def test_simulate_plot_and_compare(tmp_path, monkeypatch):
    volumes = []

    def fake_simulate(hull, folder, **_):
        return *evaluate(hull), 0.0

    def fake_mesh(body, *_):
        volumes.append(mesh_volume(body.vertices, body.faces))
        return 1

    monkeypatch.setattr(foam, "simulate", fake_simulate)
    monkeypatch.setattr(foam, "build_mesh", fake_mesh)
    monkeypatch.setattr(foam, "solve", lambda *_, **__: foam.Load(1, 0, 0, 0, 0))
    folder = str(tmp_path / "run")
    for command in ("sample", "simulate", "plot", "compare"):
        main([command, folder, "--samples", "8"])
    assert not Study(folder).pending()
    for name in ("outlines.png", "convergence.png", "sensitivity.png", "comparison.csv"):
        assert (tmp_path / "run" / name).stat().st_size > 0
    np.testing.assert_allclose(volumes, cfg.MIN_VOLUME, rtol=1e-6)
