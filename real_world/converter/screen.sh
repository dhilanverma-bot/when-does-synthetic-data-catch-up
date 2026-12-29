#!/bin/sh
# usage: screen.sh NAME PARAMS [NAME PARAMS ...] : v1 on v0's development failures, one after another, throttled.
F=7,8,11,23,25,27,28,35,39,44,46,50,51,52,53,57,58,60,61,63,67,71,72,73,76,79,81,82,86,87,92,95
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
while [ $# -ge 2 ]; do
  taskpolicy -b nice -n 19 ../../.venv/bin/python harness.py v1 0 0 "dev/$1.json" --demos $F --params "$2" > "dev/$1.log" 2>&1 &
  p=$!; sh throttle.sh $p; wait $p; grep -v WARNING "dev/$1.log"; shift 2
done
