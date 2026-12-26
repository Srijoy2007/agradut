"""A study is a folder with designs.csv and one STL per hull."""

import csv
from pathlib import Path

import numpy as np

from . import config as cfg
from .ego import Proposal, best_index, propose, should_stop, spread_samples
from .export import write_stl
from .geometry import Hull
from .rules import passes, total_violation

RESULTS = ["drag_N", "margin"]
FAILED = "failed"
COLUMNS = ["id", *cfg.PARAM_NAMES, "volume_l", "tube_mm", *RESULTS]


class Study:
    def __init__(self, folder, min_volume=cfg.MIN_VOLUME):
        self.folder, self.min_volume = Path(folder), min_volume
        self.table = self.folder / "designs.csv"
        self.rows = []
        if self.table.exists():
            with open(self.table, newline="") as f:
                self.rows = list(csv.DictReader(f))

    def save(self):
        with open(self.table, "w", newline="") as f:
            writer = csv.DictWriter(f, COLUMNS)
            writer.writeheader()
            writer.writerows(self.rows)

    def add(self, params):
        hull, name = Hull(params), f"d{len(self.rows):02d}"
        write_stl(hull, self.folder / f"{name}.stl")
        row = {"id": name, **{k: f"{v:.6f}" for k, v in zip(cfg.PARAM_NAMES, params)}}
        row |= {"volume_l": f"{hull.volume() * 1e3:.3f}", "tube_mm": f"{hull.tube_length() * 1e3:.0f}"}
        self.rows.append(row | dict.fromkeys(RESULTS, ""))
        self.save()
        return self.rows[-1]

    def start(self, count, seed=0):
        """Write the start hull as d00, then `count` sampled hulls."""
        if self.rows:
            raise ValueError(f"{self.table} already holds a study. Use a new folder.")
        self.folder.mkdir(parents=True, exist_ok=True)
        points, share = spread_samples(count, len(cfg.START), self._passes, seed)
        for params in [cfg.START, *map(cfg.to_real, points)]:
            self.add(params)
        return share

    def record(self, row, drag, margin):
        row["drag_N"], row["margin"] = f"{drag:.6f}", f"{margin:.6f}"
        self.save()

    def record_failure(self, row):
        row["drag_N"] = row["margin"] = FAILED
        self.save()

    def failures(self):
        return [r for r in self.rows if r["drag_N"] == FAILED]

    def solved(self):
        """Rows with usable results."""
        return [r for r in self.rows if r["drag_N"] not in ("", FAILED)]

    def pending(self):
        return [r for r in self.rows if not (r["drag_N"] and r["margin"])]

    def data(self):
        rows = self.solved()
        points = np.array([cfg.to_unit([float(r[k]) for k in cfg.PARAM_NAMES]) for r in rows])
        drag, margin = (np.array([float(r[k]) for r in rows]) for k in RESULTS)
        return points, drag, margin

    def next(self, seed=0) -> tuple[dict, Proposal]:
        """Fit the finished hulls and add the one the GA picks."""
        if self.pending():
            raise ValueError("Not simulated yet: " + ", ".join(r["id"] for r in self.pending()))
        points, drag, margin = self.data()
        proposal = propose(points, drag, margin, self._violation, seed + len(self.rows))
        if proposal.violation > 1e-9:
            raise ValueError("The GA found no hull that passes the geometry rules.")
        return self.add(cfg.to_real(proposal.point)), proposal

    def best(self):
        _, drag, margin = self.data()
        return self.solved()[best_index(drag, margin)]

    def finished(self, samples, extra=10, tolerance=0.01):
        _, drag, margin = self.data()
        # NOTE: The start hull counts as a sample. Failed hulls do not count at all.
        first = sum(r["drag_N"] != FAILED for r in self.rows[: samples + 1])
        return should_stop(drag, margin, first, extra, tolerance)

    def _violation(self, point):
        return total_violation(Hull(cfg.to_real(point)), self.min_volume)

    def _passes(self, point):
        return passes(Hull(cfg.to_real(point)), self.min_volume)
