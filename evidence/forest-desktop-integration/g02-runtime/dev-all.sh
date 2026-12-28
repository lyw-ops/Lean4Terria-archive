#!/bin/bash
cd ~/Lean4Terria
D=.lake/forest-desktop-integration/death-runtime; EXE=${EXE:?}
pass=0; n=0; fails=""
while read -r run; do
  n=$((n+1)); out=$(timeout 900 bash $D/run-dev.sh $EXE "$run" 2>&1 | tail -3)
  if echo "$out" | grep -q "^PASS\|^BOUNDARY-AFTER-COMPARE\|^PASS-LETHAL"; then pass=$((pass+1)); else fails="$fails\n$(basename $run): $(echo "$out" | tail -1 | cut -c1-300)"; fi
done < "$1"
echo "dev: pass $pass of $n"; echo -e "$fails"
