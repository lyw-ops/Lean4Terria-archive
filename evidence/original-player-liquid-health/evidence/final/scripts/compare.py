"""Lean OriginalPlayerLiquidHealth vs vanilla 1.4.5.8 captures (out/vanilla/NAME.json -> out/lean/NAME.json).

Per frame, after Player.Update: statLife, statLifeMax2, breath, breathCD, lifeRegen, lifeRegenCount, lifeRegenTime
(float32 bits), immune, immuneTime, hurtCooldowns, lavaTime, lavaMax, buffType, buffTime, lavaWet, dead,
respawnTimer.  Random draws on the player stream: vanilla's frame total minus Lean's must be the part of Player.Update
this module does not own (3 per living frame, 5 on the first; 0 while dead); frames where KillMe runs (death), the
player enters / leaves liquid (splash dust, OriginalPlayerWet), or the 5-draw event outside this module happens (it
also happens in the liquid-free dry_control capture, t254) are listed apart.
usage: compare.py [name ...]  -> out/compare.log
"""
import os, sys, json, struct, subprocess, collections
from scen import SCENARIOS
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "out")
BIN = os.path.join(HERE, "..", "replay", ".lake", "build", "bin", "health-replay")
WORLD = os.path.join(HERE, "work", "seed42_health.wld")
os.makedirs(os.path.join(OUT, "lean"), exist_ok=True)
F = ["statLife", "statLifeMax2", "breath", "breathCD", "lifeRegen", "lifeRegenCount", "immune", "immuneTime",
     "lavaTime", "lavaMax", "lavaWet", "dead", "respawnTimer"]
bits = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]
lines, total, ok_frames, npass = [], 0, 0, 0
names = sys.argv[1:] or list(SCENARIOS)
for n in names:
    vp, lp = os.path.join(OUT, "vanilla", n + ".json"), os.path.join(OUT, "lean", n + ".json")
    r = subprocess.run([BIN, WORLD, vp, lp], capture_output=True, text=True)
    if r.returncode: lines.append("%s: replay failed %s" % (n, r.stderr[:300])); continue
    v = json.load(open(vp)); l = json.load(open(lp))["frames"]
    first, good, resid, apart = None, 0, collections.Counter(), collections.Counter()
    prev_wet = v["start"]["player"]["wet"]
    for fv, fl in zip(v["frames"], l):
        p = fv["player"]; bad = []
        for k in F:
            if p[k] != fl[k]: bad.append("%s %s/%s" % (k, p[k], fl[k]))
        if bits(p["lifeRegenTime"]) != fl["lifeRegenTimeBits"]: bad.append("lifeRegenTime %s" % p["lifeRegenTime"])
        for k in ("hurtCooldowns", "buffType", "buffTime"):
            if fv[k] != fl[k]: bad.append("%s %s/%s" % (k, [x for x in fv[k] if x][:4], [x for x in fl[k] if x][:4]))
        died = any("died" in e for e in fl["events"])
        d = fv["player_draws"] - fl["draws"]
        if died: apart["death (KillMe)"] += 1
        elif p["wet"] != prev_wet: apart["wet entry/exit (splash)"] += 1
        elif p["dead"]: resid["dead: %d" % d] += 1; bad += [] if d == 0 else ["dead-frame draws %d" % d]
        else:
            base = 5 if fv["t"] == 1 else 3
            if d == base + 5: apart["outside +5 event (also in dry_control)"] += 1
            else:
                resid[d] += 1
                if d != base: bad.append("draws vanilla %d lean %d" % (fv["player_draws"], fl["draws"]))
        prev_wet = p["wet"]
        if bad and first is None: first = (fv["t"], bad[:5])
        good += not bad
    total += len(l); ok_frames += good; npass += first is None
    lines.append("%-20s %s %4d/%4d frames  residual draws %s  apart %s" % (n, "PASS" if first is None else "FAIL", good, len(l),
                 dict(sorted(resid.items(), key=str)), dict(apart)))
    if first: lines.append("    first divergence t%d: %s" % first)
lines.append("%d/%d scenarios, %d/%d frames match" % (npass, len(names), ok_frames, total))
print("\n".join(lines)); open(os.path.join(OUT, "compare.log"), "w").write("\n".join(lines) + "\n")
