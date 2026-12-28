#!/bin/bash
# usage: seq.sh ROOT < lines of gui.sh commands
S="$(cd "$(dirname "$0")" && pwd)"
while read -r line; do
  [ -z "$line" ] && continue
  "$S/gui.sh" "$1" $line || { echo "seq.sh: stopped at: $line" >&2; exit 1; }
done
