# POST-1 acceptance: each spiral SCF writes its own COCC (D-030)

Production VASP evidence from the user's Perlmutter runs, collected on
2026-12-19. Spec: [plans/post-1.md](../../plans/post-1.md) (see its "As run"
note). Decision: D-030 in [docs/DECISIONS.md](../../docs/DECISIONS.md).

**Status: D-030 validated on 2026-12-19** for A0 (with one file not supplied),
A1, A2, A3, A4 and A5. A6 and A7 were not run.

**Sources.** Two kinds, marked in each row below:

- *file*: a file in this folder, copied unchanged from the user's records.
- *pasted*: a number the user pasted from Perlmutter on 2026-12-19 and the
  reviewer checked. The `compare_cocc.py` and `acceptance/m1.py` outputs are
  pasted numbers only; their output files were not supplied.

## Contents

| File | Contents |
|---|---|
| `build.txt` | VASP build banner of the runs |
| `SHA256SUMS.txt` | SHA-256 of six Patch B source files in the tree that built it |
| `mesh.txt` | k mesh of the tree (`9 9 9`) |
| `pipeline_commit.txt` | pipeline commit that wrote the tree |
| `fit.log`, `traces.json`, `collected.json` | `dmi fit` output on the tree |
| `inputs/INCAR.*` | INCARs of `q0`, `d2_t3_plus`, `d2_t3_minus`, `dump_C`, and the A2 `dump_P` of `d2_t3_plus` |

Not supplied: KPOINTS, POSCAR, `POTCAR.info`, `seed.toml`, `runs.txt`,
`tensors.json`, OUTCARs or OSZICARs, wall times, the `compare_cocc.py` and
M1 output files, the A5 `dump_P` INCAR, and the SHA-256 of `src/.objects`.

## Build and tree

| Item | Value | Source |
|---|---|---|
| Build | `vasp.6.4.2 20Jul23 (build Nov 24 2026 11:59:56) complex`, GPU | file `build.txt` (banner); GPU pasted (the banner's platform line reads `LinuxNV_CrayMPICH`) |
| Material and settings | BFO, TEN-07 settings (LSDA+U, U = 5.03, 0.97, 10.15 eV; J = 0.29, 0.30, 1.11 eV; ENCUT 700, ENINI 600, EDIFF 5E-07) | pasted; settings as in `inputs/` |
| Mesh | 9x9x9, not the 8x8x8 of the spec | file `mesh.txt` |
| Runs | `q0`, `d2_t3_plus`, `d2_t3_minus` (SCFs with `LDUMPCOCC_POST = T`) and `dump_C` (`LSORBIT = T`, no `LDUMPCOCC_POST`) | `inputs/` |
| Pipeline commit | `c3582be3e5da5d588093e6e9789c15c9fd98c187` | file `pipeline_commit.txt` |

Every INCAR sets `NCORE = 16`. The GPU build forces `NCORE = 1`, so the
patch's `NCORE > 1` guard cannot fire on it (spec, F1).

## Acceptance

| ID | Check | Result | Source |
|---|---|---|---|
| A0 | Step 0 hashes | `csodump.F`, `reader.F`, `main.F` equal the "After" column of the [POST-1 log](../../docs/sessions/2026-11-24_1740Z-agent-post-1.md); `relativistic.F` and `paw.F` equal its unchanged values. `us.F` (`ac08d3cf…1f71`) is recorded for the first time. `src/.objects`: not supplied, so 5 of the spec's six files are checked | file `SHA256SUMS.txt`, compared in this record |
| A1 | Static validators | Both exit 0, as recorded on 2026-11-24 in the POST-1 log; not rerun | POST-1 log |
| A2 | `compare_cocc.py` on `d2_t3_plus` only | **PASS** (details below) | pasted |
| A3 | `dmi fit` on the tree | **PASS**: C0, N0, P0 d2_t3 and E0 d2_t3 pass | file `fit.log` |
| A4 | Agreement with the 9x9x9 record | **PASS** (details below); compared with Stage B instead of Stage A | files, compared in this record |
| A5 | M1 on a hand-made `dump_P` of `d2_t3_plus` with `LDUMPCPROJ = T` | **PASS**: max \|COCC - rebuild\| = 1.776e-15 at (4, 4, 4, 4); tolerance 1e-10; 16 CPROJ rank files | pasted |
| A6 | Refusals | Not run | — |
| A7 | Flags off | Not run | — |

### A2: the SCF's own COCC against an old-style `dump_P`

`d2_t3_plus` only (the spec asks for all three runs). The `dump_P` INCAR is
`inputs/INCAR.dump_P`.

| Item | Value |
|---|---|
| max \|COCC(SCF) - COCC(dump_P)\| | 6.541e-10 at (IS, ION, I, J) = (1, 2, 5, 12); bound 1e-6 |
| T from the SCF dump (eV) | +2.600399519e-04 +1.501278201e-04 -5.962151822e-07 |
| T from `dump_P` (eV) | +2.600398515e-04 +1.501279647e-04 -5.963458822e-07 |
| Largest T difference | 1.45e-10 eV (y component); bound 5e-7 eV |

The pasted SCF-dump T and the `d2_t3_plus` T in `traces.json`
(+2.6003995512e-04 +1.5012782115e-04 -5.9621588962e-07 eV) differ by at most
3.2e-12 eV. Both read the same `COCC.dat`; the source of that difference is
not established. It is 1.5e5 times below the A2 bound.

`fit.log` ends `fit refused: failed P0 d2, E0 d2`: the tree holds one pair of
direction d2, so the tensor fit is refused. That is the trimmed-tree message,
as in `stageB/fit.log` of [the TEN-07 record](../2026-11-20-bfo-ten07/README.md).

### A4: against Stage B (9x9x9, the old `dump_P` route, Sep 14 build)

The spec compares with Stage A at 8x8x8. This tree is 9x9x9, so it is compared
with [`stageB`](../2026-11-20-bfo-ten07/stageB/) instead.

| Run | E new (eV) | E Stage B (eV) | T new (eV) | T Stage B (eV) | max \|ΔT\| (eV) |
|---|---|---|---|---|---|
| q0 | -29.31859537 | -29.31859537 | +1.1619e-08 +2.7890e-09 -9.8564e-08 | +1.1605e-08 +2.8727e-09 -9.8334e-08 | 2.30e-10 |
| d2_t3_plus | -29.31734511 | -29.31734511 | +2.60039955e-04 +1.50127821e-04 -5.9621589e-07 | +2.60039886e-04 +1.50128022e-04 -5.9621827e-07 | 2.01e-10 |
| d2_t3_minus | -29.31734509 | -29.31734509 | -2.60034614e-04 -1.50100698e-04 +2.4668779e-07 | -2.60034516e-04 -1.50100727e-04 +2.4672554e-07 | 9.76e-11 |

Energies from `collected.json` in each folder; T from each `traces.json`. The
energies are identical to all printed digits. The largest T difference over
all three runs and axes is **2.30e-10 eV** (q0, z). \|y\| of d2_t3 is
0.3002563202 meV against 0.3002563054 meV, a relative difference of 4.9e-8.

## Limits

- One pair, one mesh (9x9x9), one material (BFO).
- A2 on one state, not three.
- M1 (A5) on `d2_t3_plus`, not on `q0` as the spec asks.
- A0 without `src/.objects`.
- A6 (reader refusals) and A7 (flags off) not run. The `NCORE` guard is
  covered by A1 only; it cannot fire on the GPU build.
