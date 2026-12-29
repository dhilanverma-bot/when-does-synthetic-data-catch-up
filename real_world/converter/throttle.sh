#!/bin/sh
# Let process $1 run 20 s of every 80 s, until it exits.
while kill -CONT "$1" 2>/dev/null; do sleep 20; kill -STOP "$1" 2>/dev/null; sleep 60; done
