import numpy as np
import pytest

from agradut import config as cfg
from agradut import genetic
from agradut.ego import best_index, propose, should_stop, spread_samples
from agradut.estimate import evaluate, vortex_lattice
from agradut.geometry import Hull
from agradut.kriging import Kriging
from agradut.rules import passes, total_violation
from agradut.study import Study


def test_kriging_recovers_a_smooth_function():
    rng = np.random.default_rng(1)
    x, new = rng.random((40, 2)), rng.random((200, 2))
    def truth(p):
        return np.sin(5 * p[:, 0]) + p[:, 1] ** 2
    model = Kriging(x, truth(x))
    assert np.abs(model.predict(new)[0] - truth(new)).max() < 0.02
    assert np.abs(model.leave_one_out() - truth(x)).max() < 0.1


def test_ga_finds_the_constrained_optimum():
    point, _, broken = genetic.maximise(
        lambda p: -((p - 0.3) ** 2).sum(1), lambda p: max(0, 0.5 - p[0]), 4
    )
    assert broken == 0
    assert point == pytest.approx([0.5, 0.3, 0.3, 0.3], abs=0.03)


@pytest.mark.parametrize("half_span, slope", [(4, 4.61), (50, 6.07)])
def test_vortex_lattice_on_a_rectangular_wing(half_span, slope):
    lift, neutral = vortex_lattice(lambda z: 0 * z, lambda z: 0 * z + 1, half_span, 40, 4)
    # NOTE: Helmbold's formula gives 4.86 for aspect ratio 8 and 6.16 for 100.
    assert lift / (2 * half_span) == pytest.approx(slope, abs=0.05)
    assert neutral == pytest.approx(0.25, abs=0.01)


def test_search_prefers_stable_hulls():
    x = np.random.default_rng(2).random((20, 2))
    result = propose(x, x[:, 0], x[:, 0] - 0.5, lambda p: 0.0)
    assert result.point[0] > 0.45
    assert best_index(np.array([1.0, 2.0]), np.array([-0.1, 0.1])) == 1


def test_stopping_rule():
    margin = np.ones(8)
    flat = np.array([2.0, 1.5, 1.4, 1.3, 1.3, 1.299, 1.298, 1.3])
    assert should_stop(flat, margin, samples=4)
    falling = np.array([2.0, 1.5, 1.4, 1.3, 1.2, 1.1, 1.0, 0.9])
    assert not should_stop(falling, margin, samples=4)
    assert should_stop(falling, margin, samples=4, extra=4)


def test_study_round_trip(tmp_path):
    study = Study(tmp_path / "run")
    study.start(12)
    with pytest.raises(ValueError, match="Not simulated"):
        study.next()
    for row in study.pending():
        hull = Hull([float(row[k]) for k in cfg.PARAM_NAMES])
        assert passes(hull)
        study.record(row, *evaluate(hull))
    study = Study(tmp_path / "run")
    row, _ = study.next()
    assert row["id"] == "d13"
    assert (tmp_path / "run" / "d13.stl").exists()
    with pytest.raises(ValueError, match="already holds"):
        study.start(12)


def test_search_matches_a_direct_ga():
    """The search must get close to the optimum that a direct GA finds on the cheap estimate."""
    def drag(point):
        return evaluate(Hull(cfg.to_real(point)))[0]

    def violation(point):
        return total_violation(Hull(cfg.to_real(point)))

    direct, _, _ = genetic.maximise(
        lambda p: -np.array([drag(q) for q in p]), violation, 6, seed=9, population=30, generations=30
    )
    points, _ = spread_samples(24, 6, lambda p: violation(p) <= 1e-9)
    values = np.array([evaluate(Hull(cfg.to_real(p))) for p in points])
    for step in range(3):
        point = propose(points, values[:, 0], values[:, 1], violation, step).point
        points = np.vstack([points, point])
        values = np.vstack([values, evaluate(Hull(cfg.to_real(point)))])
    assert values[:, 0].min() < drag(direct) * 1.02
