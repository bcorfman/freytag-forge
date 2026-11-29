# Outcome screen probe

Run from the worktree root with the repository interpreter:

```bash
PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python .plans/outcome-prototype/screens/screens.py build --out /tmp/outcome-build
PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python .plans/outcome-prototype/screens/screens.py run --payloads /tmp/outcome-build/payloads.jsonl --out /tmp/outcome-run --stage smoke
PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python .plans/outcome-prototype/screens/screens.py run --payloads /tmp/outcome-build/payloads.jsonl --out /tmp/outcome-run --stage full
PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp .venv/bin/python .plans/outcome-prototype/screens/screens.py score --run /tmp/outcome-run --out /tmp/outcome-score
```

`run` only sends after `--confirm`; without it, it prints the request plan and
worst-case estimate. It requires the Worker URL and token in the environment.
