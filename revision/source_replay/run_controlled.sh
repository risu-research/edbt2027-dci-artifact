#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
public=$(cd "$1" && pwd)
work=$(cd "$2" && pwd)
py=$( "${PYTHON:-python3}" -c 'import sys;print(sys.executable)' )
export PYTHONHASHSEED=28 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE STUDY
cd "$work/inherited"
export PYTHONPATH=src:helpers:scratch/pydi:scratch/madi
"$py" src/r1.py
"$py" tests/audit.py
"$py" src/design.py
"$py" src/edges.py
"$py" src/alias.py "$public"
"$py" src/ids.py
"$py" src/real.py
"$py" src/paired_native.py "$public"
"$py" src/panel.py "$public"
for f in aggregate predict moments; do "$py" src/"$f".py; done
"$py" -c 'from aggregate import summaries;summaries()'
for f in additional explore rank ambiguity map_test selection; do "$py" src/"$f".py; done
"$py" tests/witness.py "$public"
"$py" tests/map_full.py "$public"
"$py" tests/validate.py
"$py" src/report.py
"$py" "$here/check_outputs.py" "$work" controlled
