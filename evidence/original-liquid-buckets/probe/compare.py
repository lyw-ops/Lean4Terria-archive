"""Compare vanilla bucket captures (out/NAME.vanilla.json) with the Lean replay (out/NAME.lean.json).

Per frame: itemAnimation, itemTime, carried items (slots 0..57), cursor item, world items created,
liquid queue and buffer, every changed cell (packed as probe op 85), liquid-stream draws, and the
player-stream draws the bucket makes (vanilla: the frame's draws minus the idle Player.Update baseline
of the scenario's settle frames, first frame and later frames apart; Lean: Result.playerDraws).  usage: compare.py [name ...]
"""
import os, sys, json, subprocess
from scenarios import SCENARIOS
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
BIN = os.path.join(HERE, "..", "replay", ".lake", "build", "bin", "bucket-replay")
WORLD = os.path.join(HERE, "work", "seed42_buckets.wld")


def flat_q(q):
    return [v for e in q for v in e]


def compare(name, lines):
    v = json.load(open(os.path.join(OUT, name + ".vanilla.json")))
    lp = os.path.join(OUT, name + ".lean.json")
    r = subprocess.run([BIN, WORLD, os.path.join(OUT, name + ".vanilla.json"), lp], capture_output=True, text=True)
    if r.returncode:
        lines.append("%s: replay failed %s" % (name, r.stderr[:400])); return False
    l = json.load(open(lp))["frames"]
    first, uses, sounds, items_v, unsupported = None, [], 0, 0, set()
    prev_items = {}
    # idle Player.Update draws (ambient, footsteps...) measured on the scenario's own settle frames (no input)
    base1, base = v["frames"][0]["player_draws"], v["frames"][1]["player_draws"]
    for fv, fl in zip(v["frames"], l):
        t = fv["t"]; p = fv["player"]; bad = []
        if p["itemAnimation"] != fl["itemAnimation"]: bad.append("itemAnimation %d/%d" % (p["itemAnimation"], fl["itemAnimation"]))
        if p["itemTime"] != fl["itemTime"]: bad.append("itemTime %d/%d" % (p["itemTime"], fl["itemTime"]))
        inv_v = [x for x in fv["inv"] if x[0] < 58]
        if inv_v != fl["inv"]: bad.append("inv %s/%s" % (inv_v, fl["inv"]))
        mv = fv["mouse"][:2] if fv["mouse"][1] > 0 else [0, 0]
        if mv != fl["mouse"][:2]: bad.append("mouse %s/%s" % (mv, fl["mouse"]))
        # items created this frame: per-type growth of the world's stacks (dropped stacks of one type merge)
        cur = {}
        for _, ty, n in fv["items"]: cur[ty] = cur.get(ty, 0) + n
        new = sorted((ty, cur[ty] - prev_items.get(ty, 0)) for ty in cur if cur[ty] > prev_items.get(ty, 0)); prev_items = cur
        lnew = [tuple(fl["overflow"][:2])] if fl["overflow"] else []
        if new != lnew: bad.append("items %s/%s" % (new, lnew))
        items_v += len(new)
        if flat_q(fl["queue"]) != fv["queue"]: bad.append("queue %d/%d" % (len(fv["queue"]) // 4, len(fl["queue"])))
        if flat_q(fl["buffer"]) != fv["buffer"]: bad.append("buffer")
        cv = sorted(map(tuple, fv["cells"])); cl = sorted(map(tuple, fl["cells"]))
        if cv != cl:
            sv, sl = set(cv), set(cl)
            bad.append("cells v-only %s lean-only %s" % (sorted(sv - sl)[:6], sorted(sl - sv)[:6]))
        if fv["liquid"] and fv["liquid_draws"] != fl["liquid_draws"]: bad.append("liquid draws %d/%d" % (fv["liquid_draws"], fl["liquid_draws"]))
        excess = fv["player_draws"] - (base1 if t == 1 else base)
        if excess != fl["bucket_draws"]: bad.append("player draws +%d/%d" % (excess, fl["bucket_draws"]))
        if fl["used"]: uses.append(t)
        if fl["sound"]: sounds += 1
        unsupported.update(fl["unsupported"])
        if bad and first is None: first = (t, bad)
    n = min(len(v["frames"]), len(l))
    ok = first is None and len(v["frames"]) == len(l)
    lines.append("%-20s %s  %3d frames  uses at %s  sounds %d  dropped items %d%s" % (
        name, "PASS" if ok else "FAIL", n, uses, sounds, items_v, ("  unsupported %s" % sorted(unsupported)) if unsupported else ""))
    if first: lines.append("    first divergence t%d: %s" % first)
    return ok


if __name__ == "__main__":
    names = sys.argv[1:] or list(SCENARIOS)
    lines = []
    res = [compare(n, lines) for n in names]
    lines.append("%d/%d scenarios match" % (sum(res), len(res)))
    print("\n".join(lines))
    open(os.path.join(OUT, "compare.log"), "w").write("\n".join(lines) + "\n")
    sys.exit(0 if all(res) else 1)
