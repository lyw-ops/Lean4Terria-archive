#!/usr/bin/env bash
# Vanilla 1.4.5.8 Guide-path bunny (type 46, slot 2, spawned at frame 148 of the continuous seed-42 run) frame by frame.
#   capture.sh            re-capture both NPC-stage variants through the private Mono host (needs the local Steam install;
#                         ~10 min), compare them, run the CIL interpreter over every frame, rebuild every derived file
#   capture.sh --replay   only rebuild the derived files from probe/work/*.json (no Terraria needed)
# Read-only: the Steam install, ~/Library/Application Support/Terraria; the world is a private copy in probe/work.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here/probe"
if [ "${1:-}" != "--replay" ]; then
  real="$HOME/Library/Application Support/Terraria"
  touch work/.run-start
  [ -e host/Probe.app/Contents/Resources/Probe.exe ] || bash tools/setup_host.sh .
  python3 critter_capture.py cr_original 533 original > work/cr_original.log
  python3 critter_capture.py cr_replica 533 replica > work/cr_replica.log
  # short dry sample: arena with a platform edge, a step, a 2-tile wall and a tall wall; NewNPC(ai0 = 1, ai1 = 260)
  python3 edge_capture.py edge 320 260 > work/edge.log
  # the same Guide run continued to frame 1090 (Green Slime in slot 3 from frame 534, water exit, despawn), both variants
  python3 critter_capture.py cr_original_1090 1090 original > work/cr_original_1090.log
  python3 critter_capture.py cr_replica_1090 1090 replica > work/cr_replica_1090.log
  # AI_007 danger scan: a fixed hostile Blue Slime (slot 1) in sight / behind a wall / just beyond 200 px / next to idle
  python3 edge_capture.py danger_clear 120 200 20261117 danger_clear > work/danger_clear.log
  python3 edge_capture.py danger_wall 120 200 20261117 danger_wall > work/danger_wall.log
  python3 edge_capture.py danger_far 80 200 20261117 danger_far > work/danger_far.log
  python3 edge_capture.py danger_idle 80 100 20261117 danger_idle > work/danger_idle.log
  # the birds (74, 297) of the same Guide run: every slot after the spawn stage and after the NPC stage of their spawn frames
  python3 bird_capture.py birds 5473 1069 2156 2311 2890 5473 > work/birds.log
  rm -rf ./*.save ./*.cmd.bin ./*.res.bin
  n=$(find "$real" -newer work/.run-start -type f 2>/dev/null | wc -l | tr -d ' ')
  echo "files under the real Terraria save directory newer than this capture: $n" | tee work/real-saves-check.txt
fi
{ python3 critter_compare.py work/cr_replica.json work/cr_original.json
  python3 critter_compare.py work/cr_replica_1090.json work/cr_original_1090.json | sed 's/^/to frame 1090: /'; } | tee ../compare.txt
python3 critter_coverage.py work/cr_replica.json > ../il-coverage.txt     # also writes work/cr_replica.interp.json
python3 - <<'PY' | tee ../interp.txt
import json
r = json.load(open("work/cr_replica.interp.json"))
bad = [x for x in r if not x["same"]]
for x in bad: print("frame", x["frame"], "DIFFERENT", x["error"], x["diff"], "stream", x["rng"])
print("Guide-path run (slot 2): CIL interpreter, NPC.UpdateNPC per frame vs the host: %d frames, %d identical (every captured NPC field and the "
      "UpdateNPCs stream table after the bunny's turn), %d different" % (len(r), len(r) - len(bad), len(bad)))
PY
python3 critter_interp.py work/edge.json | tail -1 | sed 's/^/edge arena sample (slot 0): /' | tee -a ../interp.txt
python3 critter_trajectory.py work/cr_replica.json > ../trajectory.txt
python3 critter_trajectory.py work/edge.json > ../trajectory-edge.txt
python3 critter_tolean.py work/cr_replica.json ../cases/bunny.txt
python3 critter_tolean.py work/edge.json ../cases/edge.txt
python3 critter_interp.py work/cr_replica_1090.json | tail -1 | sed 's/^/Guide run to frame 1090 (slot 2): /' | tee -a ../interp.txt
python3 critter_tolean.py work/cr_replica_1090.json ../cases/bunny-1090.txt
python3 critter_trajectory.py work/cr_replica_1090.json > ../trajectory-1090.txt
for c in danger_clear danger_wall danger_far danger_idle; do
  python3 critter_tolean.py work/$c.json ../cases/$c.txt; python3 critter_trajectory.py work/$c.json > ../trajectory-$c.txt
done
python3 birds_tolean.py work/birds.json ../cases/birds.txt
