#!/bin/bash
# scratch development build (builds/dev is overwritten every time; release builds use their own names)
cd "$(dirname "$0")"; rm -rf builds/dev
../leafkit/leafkit build . dev > builds-dev.out 2>&1; s=$?
grep -n "error" builds/dev/build.log 2>/dev/null | head -${1:-25}
tail -1 builds-dev.out; exit $s
