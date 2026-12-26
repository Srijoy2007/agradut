"""Genetic algorithm on the unit cube. Follows Figure 7 of the paper."""

import numpy as np
from scipy.stats import qmc


def maximise(score, violation, dim, seed=0, population=60, generations=50, seeds=None):
    """Return the best point, its score and its rule violation.

    `score` takes an array of points. `violation` takes one point and returns zero if it passes.
    A design that passes the rules always ranks above one that does not.
    """
    rng = np.random.default_rng(seed)
    points = qmc.LatinHypercube(dim, seed=rng).random(population)
    if seeds is not None:
        points[: len(seeds)] = seeds
    rank_odds = np.arange(population, 0, -1.0)
    rank_odds /= rank_odds.sum()

    def ranked(points):
        broken = np.array([violation(p) for p in points])
        values = score(points)
        order = np.lexsort((-values, broken))
        return points[order], values[order], broken[order]

    points, values, broken = ranked(points)
    for generation in range(generations):
        mothers = points[rng.choice(population, population, p=rank_odds)]
        fathers = points[rng.choice(population, population, p=rank_odds)]
        blend = rng.uniform(-0.25, 1.25, mothers.shape)
        crossed = rng.random((population, 1)) < 0.9
        children = np.where(crossed, blend * mothers + (1 - blend) * fathers, mothers)
        step = 0.15 * (1 - generation / generations) + 0.005
        mutated = rng.random(children.shape) < 1 / dim
        children = np.clip(children + mutated * rng.normal(0, step, children.shape), 0, 1)
        # NOTE: The two best designs survive unchanged, so the best score never drops.
        children[:2] = points[:2]
        points, values, broken = ranked(children)
    return points[0], values[0], broken[0]
