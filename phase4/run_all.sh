#!/bin/zsh
# All preregistered runs, seven at a time. Safe to rerun: finished runs are skipped and unfinished ones resume.
cd ${0:a:h}
../.venv/bin/python run_queue.py | caffeinate -ims xargs -P 7 -L 1 sh -c '../.venv/bin/python p4.py "$@" 2>>runs/errors.log' _
