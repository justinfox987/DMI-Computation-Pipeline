# Anisotropy 1 spec: `dmi aniso` and `dmi aniso-fit`

Status: **approved by the user on 2026-12-19.** It replaces the
design approved on 2026-11-11. The revision keeps the
physics route (self-consistent SOC energies, D-024) and removes machinery: one
polynomial order, no new symmetry code, no noise pairs, four checks.

Physics authority: math Revision 3.3, Section 13, with Section 10.3 for the
spiral criterion. Section 13 needs the amendment listed under "Documents".

## What it computes

The energy per magnetic site of the collinear pattern as a function of its
direction $\hat m$, with site moments $\varepsilon_a m_a\hat m$, at second
order in $\hat m$:

$$E(\hat m)=\hat m^{T}\mathcal K_{\rm full}\,\hat m,\qquad
\mathcal K_{\rm full}=R\,\mathcal K_{\rm full}\,R^{T}\ \text{for every kept operation}.$$

$\mathcal K_{\rm full}$ is a symmetric tensor with the same symmetry rule as
the stiffness $A$. Its trace part is the constant $E_0$, because
$\hat m^{T}I\,\hat m=1$. The anisotropy is the traceless part,
$\mathcal K=\mathcal K_{\rm full}-\tfrac13\operatorname{Tr}(\mathcal K_{\rm full})\,I$.

So the basis is the existing `symmetry.stiffness_basis`, the unknowns are its
$p_A$ coefficients, and the number of anisotropy constants is $p=p_A-1$.
Nothing new is derived from the group.

| Structure | $p_A$ | $p$ | Runs |
|---|---|---|---|
| BFO (3m) | 2 | 1 | 5 |
| Tetragonal | 2 | 1 | 5 |
| Orthorhombic | 3 | 2 | 6 |
| Triclinic | 6 | 5 | 9 |
| Cubic (bcc Fe, FeGe) | 1 | 0 | none |

**Order 4 is dropped.** A cubic magnet has no second-order anisotropy, so the
command prints that and writes nothing. Fourth-order terms in a non-cubic
magnet show up in the residual (check A4).

## Which runs it chooses

`p_A + 3` directions: the first ones of a fixed list of Cartesian directions,

    z, y, x, y+z, y-z, x+z, x-z, x+y, x-y, x+y+z, ...

normalized. No search. For BFO these are $\hat z$ (the polar axis in the
committed POSCAR), two in-plane directions and two oblique ones. The design
matrix is `stiffness_design` with every magnitude set to 1, and its
`rank_value` must exceed `RANK_FLOOR`, the test already used for $A$
(0.86 for BFO, 0.87 for a triclinic cell in a prototype). If it fails, the
command stops.

The three extra directions give three residual degrees of freedom. They replace
the spare and the two noise runs of the earlier design. Reason: on BFO, a $\pm q$
pair followed mirror-image SCF iterations, so its difference understated the
real scatter by about 700 times. A time-reversed or symmetry-image run is
likely to do the same. Runs along different directions are independent SCFs,
so their residual is an honest measure.

## Inputs written (`dmi aniso SEED --job JOB --out DIR`)

One directory per run, `m1` ... `mN`, written by the same routine as
`dmi prepare`: the run loop of `spiral.prepare` is factored into one helper that
both commands call, with identical output for `prepare`. It copies POSCAR,
KPOINTS and POTCAR, writes `runs.txt`, `submit.sh` and `run.sh`, and `pack.sh`
with `--slots`.

The INCAR is the material INCAR (`material_incar`, D-019) with:

- set by the code: `LNONCOLLINEAR = T`, `LSORBIT = T`, `SAXIS = 0 0 1`,
  `ISYM = -1`, `I_CONSTRAINED_M = 1`, `LAMBDA = 0`, and `MAGMOM` and `M_CONSTR`
  as lab vectors $\varepsilon_a m_a\hat m$;
- removed, with one printed line each: `LSPIRAL`, `QSPIRAL`, `LZEROZ`, `ENINI`,
  `LDUMPCOCC_POST`.

`LAMBDA = 0` applies no constraint, so the moments are free to cant; the tags
exist only so that OSZICAR prints `M_int`. Every run starts from scratch. No
patch is needed, so any `vasp_ncl` build runs these. All other settings are the
user's and are not checked.

## Readback, checks and the fit (`dmi aniso-fit DIR`)

Each run is read with the existing `read_static`: the final free energy, the
last `M_int` block and the cell moment. That call already refuses an
unfinished run, one that missed `EDIFF`, and a nonzero penalty.

| Check | Requirement | What it catches |
|---|---|---|
| A1 Converged | `read_static` accepts the run | Unfinished runs |
| A2 Direction held | $\sum_a\varepsilon_a\vec M_a$ within 2° of $\hat m$ | Moments that rotated away |
| A3 Pattern held | Every $\varepsilon_a\vec M_a\cdot\hat m>0$, and each $\lvert\vec M_a\rvert$ within 2% across runs | Flipped sites, another electronic branch |
| A4 Fit | Every leave-one-out residual $r_i/(1-h_i)$ below 10% of the span; warning above 5% | Noise, branch differences, terms beyond second order |

A4 uses $r_i/(1-h_i)$, with $h_i$ the diagonal of $XX^{+}$, because a run with high leverage, such as the polar-axis run of a uniaxial magnet ($h=5/7$), pulls the fit toward its own error and leaves little of it in $r_i$.

The fit is one ordinary least-squares solve of $E_i/N_{\rm m}$ on the design
above. The span is the largest minus the smallest eigenvalue of $\mathcal K$.
Errors come from the residual: $\sigma^2=\mathrm{RSS}/3$ and
$\operatorname{Cov}=\sigma^2(X^TX)^{-1}$. A run that fails A1 to A3 is dropped;
if the rest no longer pass the rank test, the command stops. A failed A4 still
prints the result, marked failed, and exits 1.

Printed and written to `anisotropy.json` (a report, never an input, D-021), in
meV per magnetic site:

- each run: direction, energy, the angle of the staggered moment from $\hat m$,
  and the net moment (the canting);
- $\mathcal K$ with its eigenvalues and axes, and the span;
- when two eigenvalues are equal, $K_c=E_\parallel-E_\perp$ in the document's
  convention ($K_c>0$ easy-plane);
- every check with its value and threshold.

## Use by `dmi fit`

`dmi fit DIR --anisotropy ADIR` runs the anisotropy fit on `ADIR` again, from
its VASP files, and refuses it unless A1 to A4 passed. For a rotation axis
$\hat n$, $K_s$ is the difference of the two eigenvalues of $\mathcal K$
restricted to the plane normal to $\hat n$, and

$$r^2=\frac{\pi^2}{4}\,\frac{\lvert e^*\rvert}{K_s}.$$

When $\hat n^*$ is degenerate (as in BFO), it reports the smallest and largest
$r$ over 36 axes sampled in the degenerate set. Without the flag, `fit` is
unchanged.

## Code and tests

- `anisotropy.py`, about 110 lines: the direction list, `prepare`, `fit`.
- `spiral.py`: the run-writing helper factored out of `prepare`; no behaviour
  change. `__main__.py`: two commands and one flag. `tensors.py`: about 15 lines
  for $K_s$ and $r$.
- No seed change. `t` is read and ignored.
- One new test, for 16 in total: a synthetic tree with a known $\mathcal K$
  comes back; then one fault each for A2 (rotated moment), A3 (flipped site)
  and A4 (one energy shifted by 20% of the span) fails its own check, and a
  7% shift warns and passes. The existing command-chain test must give
  byte-identical `prepare` output after the refactor.
- Mutations before reporting: the trace part left in $\mathcal K$; the A4
  bound removed; `LSORBIT` left `F`.

## Documents

Math Section 13 (as Revision 3.4): second order only; the run set above; the
check table with A1 to A4; the BFO example with five directions. D-024 amended.
`docs/seed_file.md`, STATUS, CHANGELOG.

## VASP facts the first real tree settles

1. Whether OSZICAR prints `M_int` with `LSORBIT = T`, `I_CONSTRAINED_M = 1` and
   `LAMBDA = 0`. The constrained SOC supercell runs of TEN-07b suggest it does.
2. Whether moments seeded along $\hat m$ stay within 2° through the SCF.
3. The size of the residual against the span. Published $\lvert K_c\rvert$ for
   BFO is 19 to 69 µeV per Fe, so A4 allows 2 to 7 µeV. The Stage A spiral
   energies scattered by 6.6 µeV rms around their fit.
4. Whether five from-scratch DFT+$U$ runs with SOC land on the same electronic
   branch.

## Limits

- Second order only: nothing for cubic magnets, and no in-plane anisotropy for
  a uniaxial one.
- The force-theorem value, which Xu et al. report, is not computed. The result
  includes canting, so the two are not expected to agree.
- The magnetic dipole-dipole contribution is not included.
- Like $\mathcal D$ and $A$, the result is expected to depend on the Fe $U$.
- The thresholds (2°, 2%, 10% with a warning at 5%) are first values.

## Decisions for the user (changes from 2026-11-11)

1. Second order only; order 4 dropped.
2. `p_A + 3` fixed directions and one residual check, in place of the fit
   directions, one spare and two noise runs. A uniaxial magnet still gets five
   runs. The "spare above 2 sigma" warning goes; the 5% warning stays.
3. `dmi fit --anisotropy` is part of this task, and it recomputes from the VASP
   files.
4. Unchanged: self-consistent SOC energies are the one route; the code writes
   the job scripts and the user submits; every run starts from scratch.
