# Agent notes for the math document

**Revision 3.4, 19 December 2026.** The mathematics lives in one file,
`heide_math_v3.tex`. Read the TeX for any physics or pipeline work. This file no
longer copies it (D-025); it holds only the module map and the rules below.
Section and equation numbers are those of the TeX.

Evidence: the equations were checked numerically on spin models and repository
fixtures. The sign correction of Section 4 rests on the VASP source and a
bookkeeping test. The BFO supercell control has since confirmed that sign
(D-020 amended 24 November 2026: +1.266 against +1.2659 meV per Fe, one q and
one axis). TEN-06, TEN-07 and TEN-07b were traced from `dump_P` on the
Sep 14 build; the per-SCF `COCC.dat` of D-030 reproduces that route on the
Nov 24 2026 build (POST-1 acceptance, 2026-12-19). Do not describe any result
as physically validated beyond those records.

## Where each part lands in the code

| Module | Implements |
| --- | --- |
| `symmetry.py` | Eqs. (7.1)–(7.3) kept operations; (7.6)–(7.7) bases; (7.9) twist count; (7.11) exchange classes (not yet used) |
| `spiral.py` | Eq. (3.1) targets; Section 3 inputs (twelve owned tags) and readback; the Section 5 `dump_C` deck; (3.2)–(3.3) phases; (8.1) and Section 8 $q$ plan; the Section 9.4 design matrices and their rank value, shared by `plan` and `fit` |
| `trace.py` | Eqs. (4.4), (4.8) orbital matrices and trace vector, with the file-array contraction of Section 4.4; reads each run's own `COCC.dat` and accepts only the SCF's `POST_LOOP` label (D-030) |
| `tensors.py` | Eqs. (1.3), (1.4) observables; Section 9.4 single solves with parity noise (9.9); Section 10 predictions and units |
| `gates.py` | Section 11 checks C0 (with the Section 4.2 handedness), N0, I0, P0, E0, the forbidden part, the Fit residual check (applied by `tensors.tensor_fit`) and, with inversion kept, the null at every $q$ (Section 7.3); the tree trace that `fit` runs |
| `acceptance/m1.py` | Section 11 check M1, once per build, outside the package |
| `anisotropy.py` | Section 13: the SOC runs, checks A1 to A4 and the fit of $\mathcal K$; spec in `plans/anisotropy-1.md`. The criterion (13.5) is `tensors.spiral_criterion`. No VASP run yet |

## Rules that must not drift

- Pair observable: $y_\alpha=[T_\alpha(\boldsymbol q)-T_\alpha(-\boldsymbol q)]/N_{\mathrm m}=2\,\hat{\boldsymbol e}_\alpha^{T}\mathcal D\,\boldsymbol q$. No additional factor of one-half.
- Spiralization is a pseudotensor: keep $\det(R)$ in Eq. (7.5). Stiffness has no such factor.
- SCFs run at `LAMBDA = 0`. Never replace measured `M_int` with target directions.
- `CSO.dat` and `COCC.dat` both store the ket index first. Contract them as VASP does, $\mathrm{Re}\sum\Lambda^{\rm file}\,\overline{(\mathrm{COCC}_{\uparrow\uparrow}-\mathrm{COCC}_{\downarrow\downarrow})}$. Dropping the conjugate reverses the sign of every trace, and no null test sees it.
- Keep all four CSO blocks when reading: $\Lambda_x$ and $\Lambda_y$ live in the flip blocks. The split triple from the file must be left-handed ($h<0$) on every ion.
- Rank test (Section 9.4): the tensor columns of each design, one row block per direction with $t$ set aside and columns scaled to unit norm, need smallest singular value at least `RANK_FLOOR`; separately, every direction used needs complete pairs at two or more distinct magnitudes. Do not test the whole design: its $t$ and $t^3$ columns cap the value near 0.17. Three non-coplanar directions do not guarantee a determined $A$. When the directions do not determine $\mathcal D_{\rm free}$ (for example, fewer than three), $\mathcal D_{\rm free}$ and $\mathcal F$ are reported as not evaluated, never as a pass.
- Noise comes from the parity residuals, Eq. (9.9), not from fit residuals. That sigma covers noise only, so the Forbidden bound is $3\sigma + 0.01\max|\mathcal D_{\rm free}|$ (Section 11, D-023 amended): series truncation leaves about 1e-4 to 1e-3 of $|\mathcal D|$. Always report $\max|\mathcal F|/\max|\mathcal D_{\rm free}|$.
- The parity sigma does not measure model error. Every tensor solve gets the Fit check (Section 11, D-026): each residual row within $3\sigma + 0.01\max|\text{data}|$, the same floor as Forbidden; an exactly determined solve is not evaluated, never passed. A failing check leaves the tensor reported and makes `fit` exit 1.
- VASP's locally collinear GGA adds a term linear in $|q|$ to $g$ wherever $\boldsymbol m$ changes sign, so `A` from PBE spiral energies fails the Fit check (Section 11, amended 18 November 2026; D-027). LDA controls on Fe and BFO pass. Do not relax the Fit check to hide it; the functional is the user's decision (D-019): LSDA+U throughout (D-028).
- Keep `M_int` and `MW_int` distinct; only `M_int` supplies directions here.
- Match the OUTCAR energy line with flexible whitespace, for example `free\s+energy\s+TOTEN`, and take the last match.
- Every command reads the VASP files again. No derived file is trusted as input.
- Each spiral SCF writes its own `COCC.dat` (`LDUMPCOCC_POST = T`, D-030). `dump_C` is an `LSORBIT = T` deck and must not carry that tag. A `dump_P` exists only by hand, for M1.
- The electronic settings are the user's (D-019). The one rule is no tetrahedron smearing (D-022).
- Do not write unit tests that only repeat an implementation. Use the spin-model oracle of Section 6 and the layout test of Section 4.4.
