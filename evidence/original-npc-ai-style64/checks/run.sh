#!/bin/sh
# usage: run.sh sqrt_equiv|speed8_equiv  (compiles into a temporary directory and runs; exit 0 = the claim holds)
set -e
d=$(mktemp -d); cd "$(dirname "$0")"; clang -O0 -ffp-contract=off -o "$d/c" "$1.c" -lm && "$d/c"; r=$?; rm -rf "$d"; exit $r
