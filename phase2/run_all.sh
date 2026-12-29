#!/bin/sh
# All 60 preregistered runs, 7 at a time (memory). Finished runs are skipped, so it can be restarted.
cd "$(dirname "$0")"
for seed in 0 1 2 3 4; do for task in can square; do for arm in h100 h0 h50 fixed h75 h25; do
  [ -f runs/${task}_${arm}_${seed}.json ] || echo "$task $arm $seed"
done; done; done | xargs -n 3 -P 7 sh -c '../.venv/bin/python run.py "$0" "$1" "$2" 2>&1 | grep -E "^\{|Error|Traceback"'
