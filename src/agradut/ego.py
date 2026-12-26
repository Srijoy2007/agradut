"""Efficient Global Optimization: sample, fit Kriging, let the GA pick the next hull."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from scipy.stats import norm, qmc

from . import genetic
from .kriging import Kriging


@dataclass
class Proposal:
    point: np.ndarray
    score: float
    violation: float
    drag: float
    drag_error: float
    # NOTE: Leave-one-out RMS error divided by the spread of the samples. Below 1 is useful.
    fit_error: float


def spread_samples(count, dim, passes, seed=0, pool=600):
    """Latin hypercube pool, minus rule breakers, thinned to a well-spread subset."""
    points = qmc.LatinHypercube(dim, seed=seed).random(pool)
    points = points[[passes(p) for p in points]]
    if len(points) < count:
        raise ValueError(f"Only {len(points)} of {pool} hulls pass the rules. Relax a limit.")
    chosen = [int(np.argmin(((points - points.mean(0)) ** 2).sum(1)))]
    distance = np.linalg.norm(points - points[chosen[0]], axis=1)
    while len(chosen) < count:
        chosen.append(int(distance.argmax()))
        distance = np.minimum(distance, np.linalg.norm(points - points[chosen[-1]], axis=1))
    return points[chosen], len(points) / pool


def expected_improvement(best, mean, error):
    """Equation 16 of the paper with the signs flipped, because drag is minimised."""
    u = (best - mean) / error
    return (best - mean) * norm.cdf(u) + error * norm.pdf(u)


def propose(points, drag, margin, violation, seed=0):
    """Next hull to simulate. `margin` is positive when a hull is stable in pitch."""
    drag_model, margin_model = Kriging(points, drag, seed), Kriging(points, margin, seed)
    stable = margin > 0

    def score(candidates):
        chance = norm.cdf(np.divide(*margin_model.predict(candidates)))
        # NOTE: With no stable hull yet, look for stability first and drag second.
        if not stable.any():
            return chance
        return expected_improvement(drag[stable].min(), *drag_model.predict(candidates)) * chance

    seeds = points[np.argsort(drag)[:3]]
    point, value, broken = genetic.maximise(score, violation, points.shape[1], seed, seeds=seeds)
    mean, error = drag_model.predict(point)
    residual = drag_model.leave_one_out() - drag
    fit_error = np.sqrt((residual**2).mean()) / max(drag.std(), 1e-30)
    return Proposal(point, value, broken, mean[0], error[0], fit_error)


def best_index(drag, margin):
    """Lowest drag among stable hulls, or the most stable hull if none is stable."""
    stable = np.asarray(margin) > 0
    if not stable.any():
        return int(np.argmax(margin))
    return int(np.where(stable, drag, np.inf).argmin())


def should_stop(drag, margin, samples, extra=10, tolerance=0.01, patience=3):
    """Stop after `extra` added hulls, or `patience` in a row that gain less than `tolerance`."""
    added = len(drag) - samples
    if added >= extra:
        return True
    if added < patience or not (np.asarray(margin)[: samples + added - patience] > 0).any():
        return False
    counts = range(len(drag) - patience, len(drag) + 1)
    best = [drag[best_index(drag[:n], margin[:n])] for n in counts]
    return all(1 - after / before < tolerance for before, after in pairwise(best))
