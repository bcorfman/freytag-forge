# Offline checks behind the 2026-11-28 reconciliation

No model and no network. Run from the repository root:

    PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src CLOUDFLARE_WORKER_URL=http://127.0.0.1:9/turn .venv/bin/python .plans/outcome-prototype/reconciliation-checks/<script>

| Script | Supports |
|---|---|
| `world_limits.py` | the gap table in [tdd.md](../tdd.md#gaps-found-offline-on-2026-11-28) |
| `destroyed_without_warning.py` | the `World.set_status` row and rung W9 (this one shows the difference) |
| `warning_names_and_old_replies.py` | names, splits and old-format rows used by the examples. Its first lines call `set_status` only, so they show no warning |
| `setups_and_splits.py` | which 1A clues need the warning; compound splits |
| `who_gets_a_warning.py` | which people and things raise a story-break warning today |
| `check_examples.py` | what [transactions/README.md](../transactions/README.md) says was checked |

`transactions/*.json` are the source files. The one-off script that first wrote them was not kept:
later hand edits would be lost by rerunning it.
