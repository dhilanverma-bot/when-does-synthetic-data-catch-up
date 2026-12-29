#!/bin/sh
# Finished runs are skipped, so this can be restarted at any time.
cd "$(dirname "$0")" && mkdir -p runs
../.venv/bin/python run_queue.py | xargs -n 4 -P 7 sh -c '../.venv/bin/python train.py "$0" "$1" "$2" "$3" 2>> runs/errors.log'
