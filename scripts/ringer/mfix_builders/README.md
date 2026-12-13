# Ringer task builders

`common.py` holds the check template used since t36 (ruff, fail-fast impacted tests, parallel dry-run rebuilds, the ~22 s fast self-check script, quick tier, mutation gate). Each `tNN.py` builds `scripts/ringer/mfix-tNN-manifest.json`; run one from this directory with `.venv/bin/python scripts/ringer/mfix_builders/tNN.py` after `cd`-ing here (they import `common`). The `/tmp/...` debug path in `t37b.py` is a leftover and can be ignored.
