# Session: consistency pass on `post-1` after merging SIGN-1

- Session ID / UTC date: 2026-12-16
- Agent or human / platform: Claude (Claude Code)
- Task ID and scope: docs consistency after merging `main` (SIGN-1) into `post-1`; no code, no new VASP items
- Branch: `post-1`
- Base commit at session start: `1743cae` (merge of `origin/main` at `3ef59c3`)
- Working-tree changes already present: untracked `Claude outputs/`, `materials/fe/job.sh` (not touched)
- Related spec / prior session: [plans/post-1.md](../../plans/post-1.md); [POST-1 log](2026-11-24_1740Z-agent-post-1.md); [SIGN-1 log](2026-11-24_0034Z-agent-sign-1.md)
- Status: complete

## Work performed

Inspected STATUS, DECISIONS (D-011, D-020, D-021, D-030), the math title page,
Sections 3.2, 9.2 and 11, `heide_math_v3.md`, `docs/seed_file.md`, the TEN-07b
record and evidence README, and grepped the live docs and code for the names
POST-1 removed (`dump_P`, `DUMP_P`, `SPIRAL_ONLY`, `pack_dumps`, `LDUMPONLY`,
the OUTCAR-age guard) and for stale sign wording. Older plans and evidence were
left as historical records.

Edited:
- `STATUS.md`: reconciled line; integration commit `3ef59c3` (PR #30); handoff
  scope now `post-1` only, since REC-1 and SIGN-1 are merged; two unresolved
  items (below).
- `docs/math/heide_math_v3.md`: header lists both 24 November amendments; the
  sentence "No VASP calculation has tested this revision" contradicted the
  recorded TEN-06, TEN-07 and TEN-07b runs and now says which route they used.
- `docs/DECISIONS.md`: D-011 and D-021 status lines point to D-030, which
  removes the per-state `dump_P` and the OUTCAR-age guard they describe.

## Verification

| Exact command or evidence source | Result | Scope / limits |
|---|---|---|
| `cd "pipeline v3" && .venv/bin/python -m pytest -q` | PASS, 15 passed | Docs-only change; confirms the tree still passes |

## Decisions or deviations

None. Flagged, not resolved (need evidence, not edits):
- Every recorded trace was read from `PRE_LOOP` `dump_P` COCC on the Sep 14
  build; `fit` on `post-1` refuses those trees. They carry over to the
  `POST_LOOP` route only through acceptance A2.
- TEN-07b: the record does not state that the supercell "plus" sense equals
  the pipeline `+q` run; the sign verdict rests on it. The README writes the
  small-q comparison as `2 |n · D · q|`, which cannot show a sign (the signed
  value is still +1.40 meV per Fe).

## Handoff

- Completed work: the edits above.
- Remaining work / blockers: POST-1 Step 0 and A0 to A7 (the user); the two flags above.
- Next concrete command or action: the user reviews the `post-1` PR.
- Files another session should read: `STATUS.md` (Unresolved inputs).
- Last tested commit, if available: `1743cae` plus these uncommitted doc edits.
- Uncommitted/unpushed work and where it exists: all edits of this session are uncommitted on `post-1`.
