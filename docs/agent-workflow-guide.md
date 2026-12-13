# Agent workflow guide

## Ownership

The repository has one maintainer, the owner.

| Responsibility | Who |
| --- | --- |
| Accepts a change | The owner. Their merge word for that PR is the human approval, at every [risk tier](../REVIEW.md#risk-tiers). An earlier word does not cover a later PR. |
| Promotes to production | The owner, by dispatching the promotion workflow or asking for it. |
| Owns rollback | The owner, using the [rollback procedure](railway-production-promotion.md#rollback). |

GitHub does not enforce any of this: the `main` ruleset only blocks deletion and
non-fast-forward pushes, and an author cannot approve their own PR. Risk tiers
and the `fresh-review` status are advisory.

The weekly "review outcomes" workflow reports review and promotion history
(`uv run python scripts/review_outcomes.py`). Collect that data before reducing
any review requirement.

## Working rules

- Verify CLI, environment, CI, and endpoint behavior in source, help,
  configuration, or workflows before relying on it.
- When a verification procedure changes, update its existing entry in
  [the testing runbook](testing-runbook.md) in place; add an entry only for a
  new verification boundary.
- Keep the testing runbook short; record outcomes in the plan, PR, or commit,
  not as dated observations, test counts, coverage figures, or diagnosis logs.
- Use `TMPDIR=/tmp` for pytest and `uv run python` rather than `python`.
- Never pin test collection counts.
- Update the active `.plans/` plan as soon as a feature is complete and tested,
  before starting the next one. Record the commit, verification result, and
  untested work; refresh its status and “Resume here” section.
- For staging-verified changes, merge the implementation PR and wait for the
  SHA-bound `main` CI staging deployment to succeed before staged E2E tests.
  Record the E2E result in the plan or PR. If the procedure changed, update
  its runbook entry in a final documentation-only commit; do not rerun deploy
  or E2E for that commit.
- Ringer kills checks after 60 seconds by default, while manifest `timeout_s`
  covers only the worker. Raise the check limit for full-suite, replay, or
  build checks; use task `"check_timeout_s": 900` or
  `RINGER_CHECK_TIMEOUT_S=900`, after confirming the installed `ringer.py`
  provides `check_timeout_for`.
- The Ringer check convention is a manifest check running
  `scripts/quick_suite.py` (with `--also` for journeys or heavy files relevant
  to the change) plus Ruff; the full suite runs in CI and before merge.
- A worker's own verification uses the quick tier and runs the full suite at
  most once, at the end.
- Every Ringer spec tells the worker to run `ruff check --fix` and `ruff format`
  on each `.py` file it changed before finishing, to edit only the files the
  task names, and to list the exact assertions each new test must make.
- Workers keep Serena for code discovery; repository indexing
  (`codebase-memory-mcp`) is switched off in the Ringer Codex config
  (`mcp_servers.codebase-memory-mcp.enabled=false`) because its export call is
  rejected and derails the attempt.
- Every Ringer check runs the quick tier (`scripts/quick_suite.py -- -n 8`, with `--also` for the heavy
  story files a story change touches), not hand-picked test globs: hand-picked globs let five pinned tests
  break unseen in the M6 pressure task.
- Every Ringer check starts with Ruff (fast failure), greps only with
  `--include="*.py"` (a bare `grep -r` matches stale `.pyc` files), fails on any
  changed file outside the task's allowed paths, and is run once on an untouched
  tree to confirm it fails on the intended line before the task is launched.
- Use `scripts/mutation_gate.py` in a Ringer check when new tests are intended to pin changed Python behavior; it reports survivors as `SURVIVED file:line operator: original -> mutated`, and JSON exemptions match a file and original text and must include a reason.
  Mutation runs are parallel (`--jobs`) in scratch copies of the repository. Jobs default to half the cores, and the baseline runs under xdist. The gate first proves the tests pass unmutated in the scratch copy and exits 2 if they do not.
  List the new tests first; the mutant timeout follows three times the baseline time.

Use `scripts/impact_scan.py` before writing a spec that changes a model, record, or id list, and use `scripts/context_pack.py` to embed a file outline in a spec.

Run independent Ringer tasks side by side when their allowed files do not overlap, and give each its CPU share: `-n` is 16 divided by the number of tasks running at once (the spec builder's `n` argument), never `-n auto`. Checks fix formatting with `ruff format` instead of failing on it; when the worker's self-check passed on byte-identical files, Ringer sets `RINGER_SELF_CHECK_TREE_OK=1` and the real check skips the quick tier and the mutation gate (export and allowed-path steps always run). The builder runs the mutation gate by itself when a task changes `storygame/` or `scripts/` Python and adds tests; an exemption goes in `scripts/mutation_exemptions/<task>.json`. Try Codex `model_reasoning_effort=low` only on small mechanical tasks with a strong check, and note the result in the Ringer model notes.
