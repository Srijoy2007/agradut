"""Command line entry point. Run `agradut --help`."""

import argparse
import sys

from . import config as cfg
from . import foam, report
from .estimate import evaluate
from .geometry import Hull
from .study import FAILED, Study

MAX_FAILURES = 4


def describe(row):
    params = " ".join(f"{k}={float(row[k]):.3f}" for k in cfg.PARAM_NAMES)
    text = f"{row['id']}  {params}  {row['volume_l']} L  tube {row['tube_mm']} mm"
    if row["drag_N"] in ("", FAILED):
        return f"{text}  {row['drag_N']}".rstrip()
    return f"{text}  drag {float(row['drag_N']):.4f} N"


def run_estimates(study):
    for row in study.pending():
        study.record(row, *evaluate(Hull([float(row[k]) for k in cfg.PARAM_NAMES])))


def sample(study, args):
    share = study.start(args.samples, args.seed)
    print(f"{share:.0%} of random hulls pass the rules. Wrote {len(study.rows)} to {study.table}")


def advance(study, args):
    row, proposal = study.next(args.seed)
    print(describe(row))
    print(f"  predicted {proposal.drag:.4f} +/- {proposal.drag_error:.4f} N, "
          f"fit error {proposal.fit_error:.0%} of the sample spread")


def simulate(study, args):
    for row in study.pending():
        hull = Hull([float(row[k]) for k in cfg.PARAM_NAMES])
        case = study.folder / "cfd" / row["id"]
        try:
            drag, margin, swing = foam.simulate(
                hull, case, iterations=args.iterations, cores=args.cores
            )
        except RuntimeError as error:
            # NOTE: One bad mesh should not end an overnight search. A broken setup should.
            if not study.solved():
                raise
            study.record_failure(row)
            print(f"WARN: {describe(row)}\n{error}", flush=True)
            if len(study.failures()) >= MAX_FAILURES:
                raise
            continue
        if swing > 0.01:
            print(f"WARN: {row['id']} drag still moves by {swing:.1%}. Raise --iterations.")
        study.record(row, drag, margin)
        print(describe(row), flush=True)


def search(study, args):
    simulate(study, args)
    while not study.finished(args.samples, args.extra):
        advance(study, args)
        simulate(study, args)
    print("best  ", describe(study.best()))


def plot(study, args):
    report.write_plots(study, args.samples)
    print(f"Wrote three plots to {study.folder}")


def compare(study, args):
    for row in report.compare(study, iterations=args.iterations, cores=args.cores):
        print(f"{row['body']:8s} {row['drag_N']} N at {row['volume_l']} L, {row['cells']} cells")


def demo(study, args):
    print("WARN: quick estimates, not CFD. This only shows that the search works.")
    sample(study, args)
    run_estimates(study)
    while not study.finished(args.samples, args.extra):
        advance(study, args)
        run_estimates(study)
    print("start ", describe(study.rows[0]))
    print("best  ", describe(study.best()))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="agradut", description="Search for a low-drag hull.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, action, text in (
        ("sample", sample, "write the start hull and the first samples"),
        ("next", advance, "fit the results and add the next hull"),
        ("simulate", simulate, "run OpenFOAM on every hull without results"),
        ("search", search, "simulate and add hulls until the search stops"),
        ("plot", plot, "plot outlines, progress and sensitivity"),
        ("compare", compare, "start, best and torpedo in OpenFOAM at equal volume"),
        ("demo", demo, "run the whole search on quick estimates"),
    ):
        command = commands.add_parser(name, help=text)
        command.set_defaults(action=action)
        command.add_argument("folder", help="study folder")
        command.add_argument("--samples", type=int, default=24)
        command.add_argument("--extra", type=int, default=10)
        command.add_argument("--min-volume", type=float, default=cfg.MIN_VOLUME * 1e3, help="litres")
        command.add_argument("--seed", type=int, default=0)
        command.add_argument("--iterations", type=int, default=250)
        command.add_argument("--cores", type=int, default=8)
    args = parser.parse_args(argv)
    try:
        args.action(Study(args.folder, args.min_volume / 1e3), args)
    except (ValueError, OSError, RuntimeError) as error:
        sys.exit(f"agradut: {error}")
