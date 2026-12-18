from common import *

# Owner, 2026-12-16: game fixes run no mutation gate and carry one change each.
# The full suite runs once, outside the task, before merging.
LIGHT_TAIL = r'''.venv/bin/ruff check .
[ -z "${RINGER_SELF_CHECK:-}" ] || { echo "self-check passed"; exit 0; }
rm .venv
git add -A
git diff --cached --stat | tail -30
git diff --cached > $W/%(key)s.patch
extra=$(git diff --cached --name-only | grep -v -E '%(allowed)s' || true)
[ -z "$extra" ] || { echo "unexpected files: $extra"; exit 1; }
'''

def light(key, spec, check_body, allowed, verified, names, roots=("tests",)):
    check = (CHECK_HEAD % {"key": key}) + check_body + need_tests(names, roots) + (LIGHT_TAIL % {"key": key, "allowed": allowed})
    m = manifest(key, spec, check_body, allowed, verified, names, timeout=2700, roots=roots)
    m["tasks"][0]["check"] = check
    m["tasks"][0]["check_timeout_s"] = 1200
    write(key, m)
