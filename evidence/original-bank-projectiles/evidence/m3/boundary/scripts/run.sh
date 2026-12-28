#!/bin/bash
# Rerun every vanilla capture and the Lean differential replay for the bank projectiles.
# Vanilla 1.4.5.8 runs in the private Mono host (probe/host), isolated HOME (probe/home), seed42 copy (probe/source, read-only).
# usage: ./run.sh [replay]     (replay: skip the captures, regenerate and run the Lean replay only)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$HERE/../.." && pwd)"
SCEN="vl_open_close_walk vl_closed_bag vl_hold_right vl_aim_left_down vl_aim_center vl_hold_use vl_replace vl_replace_while_open vl_disabled vl_expire_while_open vl_vault_tile_same_storage mt_open_close_walk mt_aim_up_left mt_replace mt_expire_while_open mt_piggy_tile_same_storage eb_summon_follow eb_use_twice eb_open_close_walk eb_step1 eb_wall2 eb_wall3 eb_wall5 eb_wall6 eb_slope_half eb_ramp eb_turn eb_far_fly eb_up300 eb_teleport2000 eb_buff_removed eb_open_idle"
if [ "${1:-}" != "replay" ]; then
  cd "$HERE/probe"
  echo "910d73d83b327cd8c012101b4f0e87ef6a5542c0636d3040e95b9b6222d75652  source/seed42_small.wld" | shasum -a 256 -c -
  python3 capture_voidlens.py   > ../traces/capture_voidlens.log 2>&1
  python3 capture_trough.py     > ../traces/capture_trough.log 2>&1
  python3 capture_craft.py      > ../traces/capture_craft_vl.log 2>&1
  python3 capture_craft.py trough > ../traces/capture_craft_mt.log 2>&1
  python3 capture_chester.py    > ../traces/capture_chester.log 2>&1
  python3 probe_consts.py > ../traces/consts.txt 2>&1; python3 probe_sounds.py > ../traces/sounds.txt 2>&1; python3 probe_trackable.py > ../traces/trackable.txt 2>&1
fi
cd "$HERE/replay"
python3 gen_replay.py BankProjectileReplay $SCEN @craft
cd "$REPO"
lake build Lean4Terria.OriginalBankProjectiles
lake env lean .lake/original-bank-projectiles/replay/BankProjectileReplay.lean | tee .lake/original-bank-projectiles/replay/BankProjectileReplay.out
grep -q "^TOTAL 3876/3876 frames, 21/21 craft cases" .lake/original-bank-projectiles/replay/BankProjectileReplay.out
