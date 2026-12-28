#!/bin/sh
# typecheck one repo module against an existing private build's lib (no outputs written)
B=$1; M=$2
cd ~/Documents/ChatGPT/Lean4Terria && LEAN_PATH=$B/lib ~/.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean --root=. $M
