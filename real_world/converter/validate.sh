#!/bin/sh
export OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for v in v1 v0; do
  P='{}'; [ $v = v1 ] && P=$(cat frozen_params.json)
  taskpolicy -b nice -n 19 ../../.venv/bin/python harness.py $v 100 100 val/$v.json --validate --params "$P" > val/$v.log 2>&1 &
  p=$!; sh throttle.sh $p; wait $p; grep -v WARNING val/$v.log
done
