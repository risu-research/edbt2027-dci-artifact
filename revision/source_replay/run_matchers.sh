#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
public=$(cd "$1" && pwd)
work=$(python3 -c 'import pathlib,sys;print(pathlib.Path(sys.argv[1]).resolve())' "$2")
py=$( "${PYTHON:-python3}" -c 'import sys;print(sys.executable)' )
export PYTHONHASHSEED=28 PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE STUDY
"$py" "$here/stage.py" "$public" "$work"
cd "$work/inherited"
export PYTHONPATH=../src:src:helpers:scratch/pydi:scratch/madi
"$py" helpers/audit_populations.py scratch/madi scratch/audit
"$py" src/members.py
"$py" ../src/plan.py
"$py" ../src/experiment.py "$public"
"$py" "$here/check_outputs.py" "$work" fresh
