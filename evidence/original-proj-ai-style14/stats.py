"""Coverage statistics of the arm64 corpora (python3 stats.py > stats-arm64.md): which branches of the Glowstick path the
original frames actually took. Reads captures/*-arm64-*/corpus.ndjson.gz of the latest capture of each chunk."""
import glob, gzip, json, struct, collections, os

def fb(b): return struct.unpack('<f', struct.pack('<I', b & 0xffffffff))[0]
ROWS = {}
for n in ["main", "s2", "s3", "s4"]:
    ps = sorted(glob.glob(f"captures/{n}-arm64-*/corpus.ndjson.gz"))
    ROWS[n] = [json.loads(l) for l in gzip.open(ps[-1], "rt")]

def classify(pre, post):
    t, st, vx, vy, a0, rot, nu = pre
    vx, vy, a0 = fb(vx), fb(vy), fb(a0)
    ev = set()
    if a0 != a0: ev.add("ai0 NaN")
    elif a0 + 1.0 > 5.0: ev.add("counter > 5")
    else: ev.add("counter <= 5")
    if a0 == a0 and a0 + 1.0 > 5.0:
        if vy == 0 and vx != 0: ev.add("rolling")
        elif vy == 0 and vx == 0: ev.add("resting (vx == 0)")
        else: ev.add("airborne (vy != 0)")
        if post[6] and not nu: ev.add("stopped (vx -> 0, netUpdate)")
    if fb(post[3]) == 16.0 and (vy + 0.2 > 16 or vy > 16): ev.add("fall cap hit")
    if vy != vy or vx != vx: ev.add("NaN velocity")
    return ev

print("# Glowstick (proj:50) corpus statistics, arm64\n")
tot = collections.Counter(); trajs = []; singles = collections.Counter()
for n, rows in ROWS.items():
    for r in rows:
        k = r["in"]["kind"]; o = r.get("out")
        if k == "refuse": tot["refusal records"] += 1; continue
        fr = o["frames"]
        c = collections.Counter()
        for f in fr:
            for e in classify(f["pre"], f["post"]): c[e] += 1
        if k == "traj":
            trajs.append((n, r["i"], r["in"]["fixture"]["scene"], len(fr), c, o["activeAtEnd"]))
            tot["trajectory frames"] += len(fr); tot["trajectories"] += 1
        else:
            tot["single calls"] += 1
            for e, v in c.items(): singles[e] += v
print("| totals | |\n| --- | ---: |")
for k, v in tot.items(): print(f"| {k} | {v} |")
print("\n## Trajectories (NewProjectile + Update loop, 660 frames each)\n")
print("| chunk | record | scene | frames | counter<=5 | counter>5 airborne | rolling | resting | stopped | fall cap | active at end |\n| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
for n, i, sc, nf, c, act in trajs:
    print(f"| {n} | {i} | {sc} | {nf} | {c['counter <= 5']} | {c['airborne (vy != 0)']} | {c['rolling']} | {c['resting (vx == 0)']} | {c['stopped (vx -> 0, netUpdate)']} | {c['fall cap hit']} | {act} |")
tt = collections.Counter()
for t in trajs:
    for e, v in t[4].items(): tt[e] += v
print("\n## Branch frames, trajectories vs single calls\n")
print("| branch | trajectory frames | single calls |\n| --- | ---: | ---: |")
for e in ["counter <= 5", "counter > 5", "ai0 NaN", "airborne (vy != 0)", "rolling", "resting (vx == 0)", "stopped (vx -> 0, netUpdate)", "fall cap hit", "NaN velocity"]:
    print(f"| {e} | {tt[e]} | {singles[e]} |")
