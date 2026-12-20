"""Command line: the spiral workflow (math Section 12) and the anisotropy runs (Section 13).

Every command reads the VASP files again; JSON files other than plan.json and
config.json are reports, never inputs (D-021).
"""

import argparse
from pathlib import Path
import sys

from . import anisotropy, spiral, tensors

COMMANDS = {
    "plan": "Print the symmetry summary and the checked q plan; writes nothing",
    "prepare": "Write every F0 run, runs.txt, submit.sh and run.sh (and pack.sh with --slots); submits nothing",
    "collect": "Print one status line per run; writes collected.json as a report",
    "dumps": "Write dump_C, the one CSO dump, with submit_dumps.sh and run_dumps.sh; submits nothing",
    "fit": "Trace every ok run from the COCC.dat its SCF wrote, apply C0, N0, I0, P0 and E0, fit D and A, check the forbidden "
           "part and predict the spiral; writes traces.json and tensors.json",
    "aniso": "Write the self-consistent SOC runs of the anisotropy, with the scripts of prepare; submits nothing",
    "aniso-fit": "Read the anisotropy runs, apply A1 to A4 and fit K; writes anisotropy.json",
}


def plan_lines(summary) -> list[str]:
    """Plan report; the space-group line comes first (D-017)."""
    ops, tags, ranks = summary["ops"], summary["incar"], summary["ranks"]
    lines = [f"space group {ops['number']} ({ops['symbol']}) at symprec {summary['symprec']:g}: "
             f"{ops['total']} operations, "
             f"{ops['total'] - ops['dropped']} kept, {ops['dropped']} dropped",
             f"p_D {summary['p_D']}  p_A {summary['p_A']}  n_twist {summary['n_twist']}"]
    shown = [f"{key} {tags[key]}" for key in ("ENCUT", "ENINI", "ISMEAR", "SIGMA") if key in tags]
    if shown:
        lines.append("  ".join(shown))
    lines += summary["overrides"]
    shown = {k: "-" if v is None else f"{v:.3f}" for k, v in ranks.items()}   # "-": no tensor columns
    lines.append(f"directions (q_frac)  rank D {shown['D']}  A {shown['A']}  D_free {shown['D_free']}")
    lines += [f"  d{i}  " + " ".join(f"{x:g}" for x in d) for i, d in enumerate(summary["directions"], 1)]
    if spiral.undetermined(ranks["D_free"]):
        lines.append("D_free is not determined: the forbidden part will not be evaluated")
    lines.append(f"{len(summary['points'])} runs including q0")
    return lines


def run(args) -> int:
    """Run one command; the exit code is 1 when any run or check fails."""
    if args.command in ("plan", "prepare", "aniso"):
        seed = spiral.load_seed(args.seed)
        summary = anisotropy.plan(seed) if args.command == "aniso" else spiral.plan(seed)
        print("\n".join(summary["lines"] if args.command == "aniso" else plan_lines(summary)))
        if args.command == "aniso" and not summary["runs"]:
            return 0
        if args.command != "plan":
            if args.max_time is not None and args.slots is None:
                raise ValueError("--max-time applies to the pack script; give --slots too")
            writer = anisotropy if args.command == "aniso" else spiral
            runs = writer.prepare(seed, args.out, args.job, args.slots, args.max_time)
            pack = "" if args.slots is None else f" or sbatch pack.sh ({args.slots} at a time)"
            print(f"wrote {len(runs)} runs; submit from {args.out} with: sbatch submit.sh (array) or "
                  f"sbatch run.sh (one at a time){pack}")
        return 0
    if args.command == "collect":
        results = spiral.collect(args.out)
        for name, value in results.items():
            print(f"{name:16} {value.get('error', 'ok')}")
        return 0 if all("error" not in value for value in results.values()) else 1
    if args.command == "dumps":
        spiral.prepare_dumps(args.out, args.job)
        print(f"wrote dump_C; submit from {args.out} with: sbatch submit_dumps.sh or sbatch run_dumps.sh")
        return 0
    report = anisotropy.fit(args.out) if args.command == "aniso-fit" else tensors.fit(args.out, args.anisotropy)
    print("\n".join(report["lines"]))
    return 0 if report["passed"] else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Spin-spiral workflow for the spiralization and stiffness tensors")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in COMMANDS.items():
        sub = commands.add_parser(name, help=text)
        sub.add_argument("seed" if name in ("plan", "prepare", "aniso") else "out", type=Path)
        if name in ("prepare", "dumps", "aniso"):
            sub.add_argument("--job", type=Path, required=True, help="Slurm template that runs VASP in its directory: "
                             "the Patch B build, or any vasp_ncl for aniso")
        if name == "fit":
            sub.add_argument("--anisotropy", type=Path, metavar="ADIR",
                             help="also fit this dmi aniso tree again and report K_s and r")
        if name in ("prepare", "aniso"):
            sub.add_argument("--slots", type=int,
                             help="also write pack.sh, which keeps this many runs going in one job")
            sub.add_argument("--max-time", help="refuse a pack whose total --time exceeds this")
            sub.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (OSError, ValueError, KeyError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
