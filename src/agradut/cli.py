"""Command line entry point. Run `agradut --help`."""

import argparse
import sys

from . import config as cfg
from .estimate import evaluate
from .geometry import Hull
from .study import Study


def describe(row):
    params = " ".join(f"{k}={float(row[k]):.3f}" for k in cfg.PARAM_NAMES)
    text = f"{row['id']}  {params}  {row['volume_l']} L  tube {row['tube_mm']} mm"
    return text + (f"  drag {float(row['drag_N']):.4f} N" if row["drag_N"] else "")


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
        ("demo", demo, "run the whole search on quick estimates"),
    ):
        command = commands.add_parser(name, help=text)
        command.set_defaults(action=action)
        command.add_argument("folder", help="study folder")
        command.add_argument("--samples", type=int, default=24)
        command.add_argument("--extra", type=int, default=10)
        command.add_argument("--min-volume", type=float, default=cfg.MIN_VOLUME * 1e3, help="litres")
        command.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    try:
        args.action(Study(args.folder, args.min_volume / 1e3), args)
    except (ValueError, OSError) as error:
        sys.exit(f"agradut: {error}")
