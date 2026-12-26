"""Plots and the equal-volume comparison."""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import qmc

from . import bodies, foam
from . import config as cfg
from .ego import best_index
from .geometry import Hull
from .kriging import Kriging

BLUE, GREY = "#2a78d6", "#8a8a84"


def _hull(row):
    return Hull([float(row[k]) for k in cfg.PARAM_NAMES])


def _finish(figure, path):
    figure.tight_layout()
    figure.savefig(path, dpi=150)
    plt.close(figure)


def sensitivity(points, values, seed=0, count=512):
    """Share of the variance each parameter explains alone, from the fitted Kriging model."""
    model = Kriging(points, values, seed)
    base = qmc.LatinHypercube(points.shape[1], seed=seed).random(count)
    # NOTE: Bin centres, not end points, so the levels have the variance of a uniform variable.
    levels = (np.arange(15) + 0.5) / 15
    effect = []
    for column in range(points.shape[1]):
        means = []
        for level in levels:
            base_copy = base.copy()
            base_copy[:, column] = level
            means.append(model.predict(base_copy)[0].mean())
        effect.append(np.var(means))
    return np.array(effect) / max(np.var(model.predict(base)[0]), 1e-30)


def plot_outlines(study, path):
    figure, axis = plt.subplots(figsize=(7, 4.5))
    z = np.linspace(-cfg.HALF_SPAN, cfg.HALF_SPAN, 801) * 100
    for row, colour, label in ((study.rows[0], GREY, "Start"), (study.best(), BLUE, "Best")):
        hull = _hull(row)
        x = np.r_[hull.leading_edge(z / 100), hull.trailing_edge(z[::-1] / 100)] * 100
        axis.fill(np.r_[z, z[::-1]], -x, facecolor="none", edgecolor=colour, lw=2, label=label)
    axis.set(aspect="equal", xlabel="Span (cm)", ylabel="Distance from the nose (cm)")
    axis.set_title("Hull outline from above", loc="left")
    axis.legend(frameon=False)
    _finish(figure, path)


def plot_convergence(study, samples, path):
    _, drag, margin = study.data()
    best = [drag[best_index(drag[: n + 1], margin[: n + 1])] for n in range(len(drag))]
    figure, axis = plt.subplots(figsize=(7, 4))
    axis.scatter(range(len(drag)), drag, color=GREY, s=22, label="Each hull")
    axis.step(range(len(drag)), best, where="post", color=BLUE, lw=2, label="Best so far")
    axis.axvline(samples + 0.5, color=GREY, lw=1, ls=":")
    axis.annotate("GA picks from here", (samples + 0.6, drag.max()), color=GREY, fontsize=9)
    axis.set(xlabel="Hull number", ylabel="Drag at cruise (N)")
    axis.set_title("Search progress", loc="left")
    axis.spines[["top", "right"]].set_visible(False)
    axis.legend(frameon=False)
    _finish(figure, path)


def plot_sensitivity(study, path):
    points, drag, _ = study.data()
    share = sensitivity(points, drag)
    order = np.argsort(share)
    figure, axis = plt.subplots(figsize=(7, 3.5))
    axis.barh([cfg.PARAM_NAMES[i] for i in order], share[order] * 100, color=BLUE)
    axis.set(xlabel="Share of drag variation explained alone (%)")
    axis.set_title("What drives drag", loc="left")
    axis.spines[["top", "right"]].set_visible(False)
    _finish(figure, path)


def write_plots(study, samples):
    plot_outlines(study, study.folder / "outlines.png")
    plot_convergence(study, samples, study.folder / "convergence.png")
    plot_sensitivity(study, study.folder / "sensitivity.png")


def compare(study, mesh=foam.COARSE, iterations=250, cores=8):
    """Drag of the start hull, best hull and torpedo, all scaled to the minimum volume."""
    volume = study.min_volume
    entries = {
        "start": bodies.scaled_to(foam.Body.from_hull(_hull(study.rows[0])), volume),
        "best": bodies.scaled_to(foam.Body.from_hull(_hull(study.best())), volume),
        "torpedo": bodies.torpedo(volume),
    }
    rows = []
    for name, body in entries.items():
        folder = study.folder / "compare" / name
        cells = foam.build_mesh(body, folder, mesh, cores)
        load = foam.solve(body, folder, 0.0, iterations=iterations, cores=cores)
        rows.append({"body": name, "volume_l": f"{volume * 1e3:.3f}", "cells": cells,
                     "drag_N": f"{load.drag:.4f}", "drag_swing": f"{load.drag_swing:.4f}"})
    with open(study.folder / "comparison.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return rows
