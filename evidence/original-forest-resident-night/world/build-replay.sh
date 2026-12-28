#!/usr/bin/env bash
set -euo pipefail
fixture="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
lake="$(cd "$fixture/../.." && pwd -P)"
build="$(mktemp -d "$fixture/replay-build.XXXXXXXX")"
export TMPDIR="$build"
export LEAN_PATH="$lake/build/lib/lean"
lean -c "$build/Replay.c" "$fixture/Replay.lean"
find "$lake/build/ir/Lean4Terria" -type f -name '*.c.o.export' | sort > "$build/objects.txt"
/usr/bin/libtool -static -o "$build/libOriginal.a" -filelist "$build/objects.txt"
leanc -O2 -o "$build/replay" "$build/Replay.c" "$build/libOriginal.a"
printf '%s\n' "$build/replay"
