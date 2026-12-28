#!/bin/sh
# usage: run-replay.sh BINARY  (capture dirs from capture-map.txt)
cd "$(dirname "$0")"
. ./capture-map.txt
exec "$1" town-survey.json $SPAWN/hspawn-scenarios.json $SPAWN/native.json $SPAWN2/hspawn2-scenarios.json $SPAWN2/native.json $UNSPAWN/hunspawn-scenarios.json $UNSPAWN/native.json $SPAWN3/hspawn3-scenarios.json $SPAWN3/native.json $SPAWN4/hspawn4-scenarios.json $SPAWN4/native.json $SPAWN5/hspawn5-scenarios.json $SPAWN5/native.json
