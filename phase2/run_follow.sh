#!/bin/sh
# 40 follow-up runs, seven at a time; finished runs are skipped.
cd "$(dirname "$0")"
for v in chunk long; do for t in can square; do for a in h100 h0; do for s in 0 1 2 3 4; do
  [ -f runs_follow/${v}_${t}_${a}_${s}.json ] || echo "$v $t $a $s"
done; done; done; done | xargs -n 4 -P 7 sh -c '../.venv/bin/python follow.py "$0" "$1" "$2" "$3" 2>&1 | grep -E "variant|Error|error"'
