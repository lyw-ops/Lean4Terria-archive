"""Corpus statistics per member (python3 stats.py [arch]); writes stats-<arch>.md. Reads the latest corpora of each capture."""
import gzip, json, glob, sys, struct, collections
arch = sys.argv[1] if len(sys.argv) > 1 else "arm64"
def latest(name):
    ds = sorted(glob.glob(f"captures/{name}-{arch}-*/corpus.ndjson.gz"))
    return ds[-1]
def f32(b): return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]
F = ["type","position.X","position.Y","velocity.X","velocity.Y","ai[0]","ai[1]","ai[3]","localAI[0]","localAI[1]","localAI[2]","localAI[3]","direction","directionY","target","netUpdate","scale","rotation","collideX","width","height"]
ix = {n: i for i, n in enumerate(F)}
S = collections.defaultdict(lambda: collections.Counter())
for name in ("main", "s1", "s2", "x"):
    for l in gzip.open(latest(name), "rt"):
        r = json.loads(l); i = r["in"]; o = r["out"]; t = i["type"]; c = S[t]
        if i["kind"] == "traj":
            c["traj"] += 1; c["traj_frames"] += len(o["frames"]); c["traj_long"] += len(o["frames"]) >= 600
            c["hits"] += sum(1 for s in i["script"] if s["op"] == "hit")
        else:
            c["singles"] += 1
        c["errors"] += 1 if r.get("throws") else 0
        prev = None
        for fr in o["frames"]:
            pre, post = fr["pre"], fr["post"]
            c["frames"] += 1; c["tc"] += len(fr["tc"]); c["light"] += len(fr["light"])
            c["collideX"] += bool(pre[ix["collideX"]])
            c["turns"] += post[ix["direction"]] != pre[ix["direction"]]
            c["far_first_move"] += bool(fr["tc"]) and pre[ix["localAI[3]"]] == 0 and f32(post[ix["localAI[3]"]]) == 0.0
            c["near_move"] += bool(fr["tc"]) and f32(post[ix["localAI[3]"]]) == 1.0 and pre[ix["localAI[3]"]] != 0x3f800000
            c["scan_frames"] += (t == 677 and f32(post[ix["localAI[1]"]]) == 15.0 and f32(pre[ix["localAI[1]"]]) <= 0)
            c["avoid_pushes"] += (t == 677 and f32(post[ix["localAI[0]"]]) == 10.0 and f32(pre[ix["localAI[0]"]]) != 10.0 and fr["ctx"]["players"] is not None and f32(post[ix["localAI[1]"]]) == 15.0)
            tx = int(f32(pre[1]) + pre[ix["width"]] / 2) >> 4 if abs(f32(pre[1])) < 1e7 else 0
            ty = int(f32(pre[2]) + pre[ix["height"]] / 2) >> 4 if abs(f32(pre[2])) < 1e7 else 0
            c["edge_x"] += t == 677 and (tx < 40 or tx > fr["ctx"]["mtx"] - 40)
            c["edge_y"] += t == 677 and (ty < 40 or ty > fr["ctx"]["mty"] - 40)
            c["day"] += bool(fr["ctx"]["day"])
            c["glow_armed"] += (t != 677 and f32(post[ix["localAI[2]"]]) > 3 and f32(pre[ix["localAI[2]"]]) <= 0)
rows = ["| type | traj | long (>=600) | traj frames | singles | frames | far first move | near move | TargetClosest | lights | collideX | turns | scripted hits | scan armed | edge x/y frames | glow armed | day frames | errors |", "|" + " ---: |" * 18]
for t in sorted(S):
    c = S[t]
    rows.append(f"| {t} | {c['traj']} | {c['traj_long']} | {c['traj_frames']} | {c['singles']} | {c['frames']} | {c['far_first_move']} | {c['near_move']} | {c['tc']} | {c['light']} | {c['collideX']} | {c['turns']} | {c['hits']} | {c['scan_frames']} | {c['edge_x']}/{c['edge_y']} | {c['glow_armed']} | {c['day']} | {c['errors']} |")
open(f"stats-{arch}.md", "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
