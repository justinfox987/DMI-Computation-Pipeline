"""Second-order magnetocrystalline anisotropy from self-consistent SOC energies (math Section 13).

Spec: plans/anisotropy-1.md (D-024). E(m) = m^T K_full m per magnetic site, with the
symmetry of the stiffness A, so the basis is symmetry.stiffness_basis. The trace part
of K_full is a constant; the anisotropy K is the traceless part.
"""

from pathlib import Path

import numpy as np

from . import manifest, spiral, symmetry
from .tensors import MEV, tensor_fit, tree_symmetry

# The runs are the first p_A + 3 of these Cartesian directions; p_A is at most 6.
DIRECTIONS = np.array([(0, 0, 1), (0, 1, 0), (1, 0, 0), (0, 1, 1), (0, 1, -1), (1, 0, 1), (1, 0, -1),
                       (1, 1, 0), (1, -1, 0)], dtype=float)
DIRECTIONS /= np.linalg.norm(DIRECTIONS, axis=1)[:, None]
EXTRA = 3
# LAMBDA = 0 applies no constraint; the constraint tags only make OSZICAR print M_int.
FIXED = {"LNONCOLLINEAR": "T", "LSORBIT": "T", "SAXIS": "0 0 1", "ISYM": "-1", "I_CONSTRAINED_M": "1", "LAMBDA": "0"}
PER_RUN = ("MAGMOM", "M_CONSTR")
REMOVED = ("LSPIRAL", "QSPIRAL", "LZEROZ", "ENINI", "LDUMPCOCC_POST")
# First values of the Section 13 thresholds.
TILT_DEG = 2.0         # A2: staggered moment from m
MOMENT_SPREAD = 0.02   # A3: |M_a| from its median over the runs
RESIDUAL = 0.10        # A4: |leave-one-out residual| / span
RESIDUAL_WARN = 0.05


def design(m, basis):
    """Rows m_i^T B_l m_i: the tensor columns of the stiffness design at magnitude 1."""
    return spiral.stiffness_design(m, [(i, 1.0) for i in range(len(m))], basis)[:, :len(basis)]


def plan(seed):
    """The directions, their rank value and the INCAR; no runs when p_A = 1. Writes nothing."""
    ops = symmetry.operations(seed["lattice"], seed["species"], seed["tau"], seed["sites"], seed["signs"],
                              seed["symprec"], seed["spacegroup"])
    basis = symmetry.stiffness_basis(ops["rotations"])
    lines = [f"space group {ops['number']} ({ops['symbol']}): {ops['total'] - ops['dropped']} of {ops['total']} "
             f"operations kept, p_A {len(basis)}, {len(basis) - 1} anisotropy constant(s)"]
    if len(basis) == 1:
        return {"runs": [], "lines": lines + ["second-order anisotropy vanishes by symmetry; nothing to run"]}
    m = DIRECTIONS[:len(basis) + EXTRA]
    rank = spiral.rank_value(design(m, basis))
    if spiral.undetermined(rank):
        raise ValueError(f"The fixed directions do not determine K: rank value {rank:.3g} < {spiral.RANK_FLOOR}")
    tags, overrides = spiral.material_incar(seed, FIXED, PER_RUN)
    lines += overrides + [f"remove {key}: INCAR has {tags.pop(key)}" for key in REMOVED if key in tags]
    lines += [f"rank value {rank:.3f}"] + [f"  m{i}  " + " ".join(f"{x:.4f}" for x in row) for i, row in enumerate(m, 1)]
    runs = []
    for i, row in enumerate(m, 1):
        u = seed["signs"][:, None] * row + 0.0                           # + 0.0 turns -0 into 0
        own = dict(FIXED, **spiral.moment_tags(seed, u))
        runs.append((f"m{i}", dict(tags, **own), {"direction": row.tolist(), "sites": seed["sites"].tolist(),
                                                  "signs": seed["signs"].tolist(), "targets": u.tolist(), "tags": own}))
    return {"runs": runs, "lines": lines, "record": {"seed": seed["text"], "symbol": ops["symbol"], "number": ops["number"],
                                                     "p_A": len(basis), "rank": rank, "directions": m.tolist()}}


def prepare(seed, out, job, slots=None, max_time=None):
    """Write m1 ... mN with the scripts of dmi prepare, and plan.json."""
    summary = plan(seed)
    written = spiral.write_runs(seed, out, job, summary["runs"], "dmi aniso", slots, max_time)
    manifest.save(summary["record"], Path(out) / "plan.json")
    return written


def read_tree(out, n_m):
    """Each run's state with checks A1 to A3; a run that fails one has an "error"."""
    runs = {}
    for name in spiral.run_names(out):
        config = manifest.load(out / name / "config.json")
        m, signs = np.array(config["direction"]), np.array(config["signs"])
        run = runs[name] = {"direction": m.tolist()}
        try:
            energy, m_int, _ = spiral.read_static(out / name, len(spiral.poscar(out / name / "POSCAR")[1]))
        except (OSError, ValueError) as error:
            run["error"] = f"A1 {error}"
            continue
        moments = m_int[config["sites"]]
        total = signs @ moments
        run.update(E_meV=MEV * energy / n_m, M=np.linalg.norm(moments, axis=1).tolist(), M_int=moments.tolist(),
                   angle_deg=float(np.degrees(np.arctan2(np.linalg.norm(np.cross(m, total)), m @ total))),
                   net_moment_muB=moments.sum(axis=0).tolist(), projections_muB=(signs * (moments @ m)).tolist())
    read = [run for run in runs.values() if "error" not in run]
    median = np.maximum(np.median([run["M"] for run in read], axis=0), 1e-12) if read else None
    for run in read:
        run["moment_spread"] = float(np.abs(run["M"] / median - 1).max())
        if min(run["projections_muB"]) <= 0:           # first: a reversed site leaves no staggered moment to test
            run["error"] = "A3 a site is reversed against the pattern"
        elif run["angle_deg"] > TILT_DEG:
            run["error"] = f"A2 staggered moment {run['angle_deg']:.2f} deg from m, bound {TILT_DEG:g}"
        elif run["moment_spread"] > MOMENT_SPREAD:
            run["error"] = f"A3 |M_a| differs by {run['moment_spread']:.1%} from the median run, bound {MOMENT_SPREAD:.0%}"
    return runs


def fit(out):
    """dmi aniso-fit: read every run, apply A1 to A4, fit K and write anisotropy.json as a report."""
    out = Path(out)
    tree = tree_symmetry(out, "m1")
    basis, runs = symmetry.stiffness_basis(tree["ops"]["rotations"]), read_tree(out, tree["n_m"])
    failures = [f"{name} {run['error']}" for name, run in runs.items() if "error" in run]
    names = [name for name, run in runs.items() if "error" not in run]
    m = np.array([runs[name]["direction"] for name in names]).reshape(-1, 3)
    rank = spiral.rank_value(design(m, basis))
    if spiral.undetermined(rank):
        failures.append(f"the {len(names)} runs left do not determine K: rank value {rank:.3g} < {spiral.RANK_FLOOR}")
        manifest.save({"passed": False, "failures": failures, "runs": runs}, out / "anisotropy.json")
        raise ValueError("; ".join(failures))
    energy = np.array([runs[name]["E_meV"] for name in names])
    # The mean only shifts the trace part; without it, roundoff of the total energy enters K.
    x = design(m, basis)
    solve = tensor_fit(x, energy - energy.mean(), 1.0, basis, names)
    dof = len(names) - len(basis)
    variance = float(solve["residual"] @ solve["residual"]) / dof if dof else None
    traceless = np.eye(9) - np.outer(np.eye(3), np.eye(3)) / 3
    k, cov = (traceless @ solve["tensor"].ravel()).reshape(3, 3), traceless @ solve["cov"] @ traceless.T

    def sigma(weights):
        """Error of sum(weights * K); None without residual degrees of freedom."""
        return None if variance is None else float(np.sqrt(max(variance * weights.ravel() @ cov @ weights.ravel(), 0)))
    values, axes = np.linalg.eigh(k)
    projectors = np.einsum("il,jl->lij", axes, axes)
    span, span_sigma = float(values[2] - values[0]), sigma(projectors[2] - projectors[0])
    # A4 uses r_i / (1 - h_i), the miss of run i by the fit to the other runs. At h_i = 1 the
    # others do not predict run i, so A4 is not evaluated.
    leverage = np.diag(x @ solve["solver"])
    checkable = bool(np.all(1 - leverage > 1e-9))
    left_out = solve["residual"] / (1 - leverage) if checkable else np.zeros(len(names))
    worst = int(np.argmax(np.abs(left_out)))
    ratio = float(abs(left_out[worst]) / span) if checkable and span > 0 else None
    a4 = {"passed": ratio is not None and ratio < RESIDUAL, "value": ratio, "threshold": RESIDUAL,
          "warning": ratio is not None and RESIDUAL_WARN < ratio < RESIDUAL, "run": names[worst]}
    if not a4["passed"]:
        failures.append("A4 not evaluated: a run the others do not predict, or no span" if ratio is None else
                        f"A4 {names[worst]} leave-one-out residual {ratio:.1%} of the span, bound {RESIDUAL:.0%}")
    for i, name in enumerate(names):
        runs[name].update(residual_meV=float(solve["residual"][i]), leverage=float(leverage[i]),
                          leave_one_out_meV=float(left_out[i]) if checkable else None)
    report = {"units": "meV per magnetic site", "N_m": tree["n_m"], "rank": rank, "runs": runs,
              "K": {"value": k.tolist(), "eigenvalues": values.tolist(), "axes": axes.T.tolist(),
                    "sigma": None if variance is None else
                    np.sqrt(np.maximum(variance * np.diag(cov), 0)).reshape(3, 3).tolist(),
                    "sigma_eigenvalues": [sigma(p) for p in projectors]},
              "span": {"value": span, "sigma": span_sigma}, "K_c": None,
              "checks": {"A1": {"threshold": "read_static accepts the run"},
                         "A2": {"threshold_deg": TILT_DEG, "value": {n: r.get("angle_deg") for n, r in runs.items()}},
                         "A3": {"threshold": MOMENT_SPREAD, "value": {n: r.get("moment_spread") for n, r in runs.items()}},
                         "A4": a4}}
    for check in ("A1", "A2", "A3"):
        report["checks"][check]["passed"] = not any(run.get("error", "").startswith(check) for run in runs.values())
    if len(basis) == 2:              # uniaxial: the two eigenvalues normal to the axis are equal by symmetry
        top = values[2] - values[1] > values[1] - values[0]
        report["K_c"] = {"value": span if top else -span, "sigma": span_sigma, "axis": axes[:, 2 if top else 0].tolist(),
                         "convention": "E_parallel - E_perp: > 0 easy-plane, < 0 easy-axis"}
    report.update(passed=not failures, failures=failures)
    manifest.save(report, out / "anisotropy.json")
    return dict(report, lines=_lines(report))


def _lines(report):
    def pm(entry):
        return f"{entry['value']:+.4g}" + ("" if entry["sigma"] is None else f" +- {entry['sigma']:.2g}")
    lines = []
    for name, run in report["runs"].items():
        text = f"{name}  m " + " ".join(f"{x:+.3f}" for x in run["direction"])
        if "E_meV" in run:
            text += (f"  E {run['E_meV']:.5f} meV  angle {run['angle_deg']:.2f} deg  net moment "
                     + " ".join(f"{x:+.3f}" for x in run["net_moment_muB"]) + " muB")
        lines.append(text + (f"  DROPPED: {run['error']}" if "error" in run else ""))
    k = report["K"]
    lines.append("K (meV per site) [" + "; ".join(" ".join(f"{x:+.4g}" for x in row) for row in k["value"]) + "]")
    lines += [f"  eigenvalue {pm({'value': v, 'sigma': s})}  axis " + " ".join(f"{x:+.3f}" for x in axis)
              for v, s, axis in zip(k["eigenvalues"], k["sigma_eigenvalues"], k["axes"])]
    lines.append(f"span {pm(report['span'])} meV per site")
    if report["K_c"]:
        lines.append(f"K_c = E_parallel - E_perp {pm(report['K_c'])} meV per site "
                     f"({'easy-plane' if report['K_c']['value'] > 0 else 'easy-axis'})")
    lines += [f"{name}  {'pass' if report['checks'][name]['passed'] else 'FAIL'}" for name in ("A1", "A2", "A3")]
    a4 = report["checks"]["A4"]
    if a4["value"] is None:
        lines.append("A4  FAIL: not evaluated")
    else:
        state = "FAIL" if not a4["passed"] else f"pass, WARNING above {RESIDUAL_WARN:.0%}" if a4["warning"] else "pass"
        lines.append(f"A4  {state}: worst leave-one-out residual {a4['value']:.1%} of the span ({a4['run']}), bound {RESIDUAL:.0%}")
    return lines
