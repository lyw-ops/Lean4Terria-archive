#!/usr/bin/env python3
"""Compare lean_out.txt (Replay.lean) with the vanilla traces, field by field and frame by frame.
Also checks that every rectangle vanilla scanned lies inside the dumped box (so the replay saw the same tiles), and
reports the two failure controls (oldWater = shared OriginalLiquidRender.waterStyle, noDelayWater = no DrawBG delay),
which must disagree with vanilla on at least one frame. Writes compare.out and coverage.json."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TR = os.path.join(HERE, "..", "traces")
GROUPS = ["thresholds", "fountains", "transitions", "extras"]
PROPS = ["HolyTileCount", "EvilTileCount", "BloodTileCount", "SnowTileCount", "JungleTileCount", "SandTileCount",
         "OceanSandTileCount", "DesertSandTileCount", "MushroomTileCount", "HoneyBlockCount", "MeteorTileCount",
         "DungeonTileCount", "ShimmerTileCount", "ActiveFountainColor"]
ZONES = ["ZoneSkyHeight", "ZoneOverworldHeight", "BelowSurface", "ZoneDirtLayerHeight", "ZoneRockLayerHeight",
         "ZoneUnderworldHeight", "ZoneCorrupt", "ZoneCrimson", "ZoneHallow", "ZoneJungle", "ZoneSnow", "ZoneDesert",
         "ZoneGlowshroom", "ZoneBeach"]
FIELDS = ["tileCenter.X", "tileCenter.Y", "center.X_bits", "center.Y_bits"] + PROPS + ZONES + \
         ["areaToLight.X", "areaToLight.Y", "areaToLight.W", "areaToLight.H", "preferredBGStyle", "bgStyle", "bgDelay",
          "instantBGTransitionCounter", "waterStyle", "waterStyleIgnoreFountains"]
def native_row(n):
    v = [n["tileCenter"][0], n["tileCenter"][1], n["center_bits"][0], n["center_bits"][1]] + [n[p] for p in PROPS] + \
        [int(n[z]) for z in ZONES] + n["area"] + [n["pref"], n["bgStyle"], n["bgDelay"], n["instantBGTransitionCounter"],
        n["water"], n["waterIgnore"]]
    return [str(x) for x in v]
def inside(r, box):
    x, y, w, h = r; x0, y0, x1, y1 = box
    return w <= 0 or h <= 0 or (x >= x0 and y >= y0 and x + w - 1 <= x1 and y + h - 1 <= y1)
def clamp(r, mx=4200, my=1200):
    x, y, w, h = r
    l, t = max(0, min(x, mx)), max(0, min(y, my)); rr, b = max(0, min(x + w, mx)), max(0, min(y + h, my))
    return (l, t, rr - l, b - t)
def main():
    lean = {}
    for line in open(os.path.join(HERE, "lean_out.txt")):
        p = line.split()
        lean[(p[1], int(p[2]))] = p[3:]
    tot = ok = 0; field_bad = {f: 0 for f in FIELDS}; out = []; cov = []
    CTL = ("oldWater", "noDelayWater", "bg14As5Water"); ctl = {c: 0 for c in CTL}; ctl_where = {c: set() for c in CTL}
    for g in GROUPS:
        d = json.load(open(os.path.join(TR, g + ".json")))
        for sc in d["scenarios"]:
            key = g + "/" + sc["name"]; bad = []
            for k, n in enumerate(sc["native"]):
                L = lean[(key, k)]; N = native_row(n)
                tc = n["tileCenter"]
                zone = clamp((tc[0] - 84, tc[1] - 62, 169, 124)); vis = clamp((n["area"][0] - 28, n["area"][1] - 28, n["area"][2] + 56, n["area"][3] + 56))
                assert inside(zone, sc["box"]) and inside(vis, sc["box"]), (key, k, zone, vis, sc["box"])
                for f, a, b in zip(FIELDS, N, L[:len(FIELDS)]):
                    tot += 1
                    if a == b: ok += 1
                    else: field_bad[f] += 1; bad.append("%d:%s native=%s lean=%s" % (k, f, a, b))
                for c, v in zip(CTL, L[len(FIELDS):]):
                    if v != str(n["water"]): ctl[c] += 1; ctl_where[c].add(key)
            last = sc["native"][-1]
            cov.append(dict(scenario=key, frames=len(sc["native"]), water=sorted({f["water"] for f in sc["native"]}),
                            bgStyles=sorted({f["bgStyle"] for f in sc["native"]}), fountain=sorted({f["ActiveFountainColor"] for f in sc["native"]}),
                            ok=not bad, doc=sc.get("doc", "")))
            out.append("%-55s %4d frames %s" % (key, len(sc["native"]), "OK" if not bad else "MISMATCH %d: %s" % (len(bad), "; ".join(bad[:6]))))
    out.append("fields with mismatches: " + (", ".join("%s %d" % (f, c) for f, c in field_bad.items() if c) or "none"))
    for c in ctl: out.append(("CROSSCHECK" if c == "oldWater" else "CONTROL") + "  %s: %d frames differ from vanilla in %d scenarios: %s" % (c, ctl[c], len(ctl_where[c]), ", ".join(sorted(ctl_where[c]))))
    nfr = sum(x["frames"] for x in cov)
    out.append("TOTAL %d/%d fields, %d scenarios, %d frames" % (ok, tot, len(cov), nfr))
    open(os.path.join(HERE, "compare.out"), "w").write("\n".join(out) + "\n")
    json.dump(cov, open(os.path.join(HERE, "coverage.json"), "w"), indent=1)
    print("\n".join(l for l in out if "MISMATCH" in l or not l.startswith(tuple(GROUPS))))
    sys.exit(0 if ok == tot and ctl["oldWater"] == 0 and ctl["noDelayWater"] and ctl["bg14As5Water"] else 1)
main()
