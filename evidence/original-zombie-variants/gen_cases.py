"""Fixed case lists for the zombie-family probe. usage: gen_cases.py scan|main  -> scan.ndjson | cases.ndjson
Terrains and player/NPC anchors are mirrored by the Lean replay (Replay.lean, `world`)."""
import json, os, sys
NETS = [3, -26, -27, 186, -30, -31, 187, -32, -33, 188, -34, -35, 189, -36, -37, 190, 430, 431, 432, 433, 434, 435, 436]
FLOOR = 150
def write(path, rows):
    with open(path, "w") as f:
        for r in rows: f.write(json.dumps(r, separators=(",", ":")) + "\n")
def scan():
    # natural births on grass at tile 200, player 40 tiles to the right; seeds searched in blocks
    # loot seed search (rare drops: 5332 at 1/1500 for every walker, 1309 at 1/10000 for 187/433); lootseeds.json is built from it
    loot = [dict(kind="lootscan", net=n, seedFrom=0, seedTo=6000, want=[5332]) for n in (3, 186, 187, 188, 189, 430, 431, 432, 433, 434, 435, 436)]
    loot += [dict(kind="lootscan", net=n, seedFrom=0, seedTo=20000, want=[1309]) for n in (187, 433)]
    write("scan.ndjson", loot + [dict(kind="scan", seedFrom=s, seedTo=s + 2000, net=189, x=200, playerX=240 * 16, fireFlyChance=400, fireFlyMultiple=400) for s in range(1, 20001, 2000)])
def run(rows, scn, frames, events=None):
    rows.append(dict(kind="run", scn=scn, frames=frames, **({"events": {str(k): v for k, v in events.items()}} if events else {})))
LOOT_SEEDS = 384
BASE = {3, 186, 187, 188, 189, 430, 431, 432, 433, 434, 435, 436}
def main(natural_seed):
    tex = json.load(open("npc-textures.json"))
    rows = [dict(kind="textures", npc={k[4:]: [v["width"], v["height"]] for k, v in tex.items()})]
    rows += [dict(kind="defaults", net=n) for n in NETS]
    # 1. net 189 born naturally (Spawner.SpawnAnNPC), then 900 frames walking to the player and beyond
    rows.append(dict(kind="natural", scn="natural189", seed=natural_seed, net=189, x=200, playerX=240 * 16, fireFlyChance=400, fireFlyMultiple=400))
    run(rows, "natural189", 900)
    # 2. every zombie variant (NewNPC birth at x 3920, player at 4020): base types on six terrains, FromNetId variants
    #    (scale / stats only) on flat and hit
    for net in [n for n in NETS if n != 190]:
        for terrain, ticks, events in (("flat", 300, {120: "playerAway"}), ("step", 240, None), ("wall", 300, None),
                                       ("cliff", 160, None), ("day", 160, {40: "day"}), ("hit", 120, {40: "hit"})):
            if net not in BASE and terrain not in ("flat", "hit"):
                continue
            scn = f"{net}-{terrain}"
            rows.append(dict(kind="spawn", scn=scn, net=net, terrain="flat" if terrain in ("day", "hit") else terrain,
                             seed=1000 + abs(net) * 7 + len(rows) % 97, npcX=3920, playerX=4020))
            run(rows, scn, ticks, events)
    # 3. door knocking for the variants that may knock (3, 186-189) and an armed zombie that may not
    for net in (186, 189, 430):
        rows.append(dict(kind="spawn", scn=f"{net}-door", net=net, terrain="door", seed=4242, npcX=3920, playerX=4020))
        run(rows, f"{net}-door", 900)
    # 4. armed lunge branches: day during a lunge (starts at tick 67 on flat), a dead target before the first lunge,
    #    a hit during a lunge, and a target 35 px away behind the wall column (Collision.CanHit false; walker too)
    for scn, terrain, player_x, ticks, events in (("430-daylunge", "flat", 4020, 160, {72: "day"}),
                                                  ("430-dead", "flat", 4020, 160, {60: "playerDead"}),
                                                  ("430-hitlunge", "flat", 4020, 160, {70: "hit"}),
                                                  ("430-wallnear", "wall", 3984, 300, None),
                                                  ("189-wallnear", "wall", 3984, 300, None)):
        rows.append(dict(kind="spawn", scn=scn, net=int(scn.split("-")[0]), terrain=terrain, seed=4343, npcX=3920, playerX=player_x))
        run(rows, scn, ticks, events)
    # 5. stage B: HitEffect / StrikeNPC_Inner / NPCLoot on a fresh NewNPC of each family net (Probe.cs `Stage`)
    fam = [n for n in NETS]
    rows.append(dict(kind="rules", nets=fam))
    for net in fam:
        for s in range(12):
            rows.append(dict(kind="hit", net=net, seed=s, dir=s % 3 - 1, dealt=s % 5 * 7, **({"life": 0} if s % 2 else {})))
        for s in range(8):
            rows.append(dict(kind="strike", net=net, seed=s, dmg=s % 8 * 7, dir=s % 3 - 1, crit=s % 4 == 3))
        seeds = list(range(LOOT_SEEDS if net in BASE else 16))
        if net in BASE and os.path.exists("lootseeds.json"):   # seeds the native scan found for the rare drops
            rare = json.load(open("lootseeds.json"))
            seeds += [s for key in ("5332", "1309") for s in rare.get(f"{net}:{key}", []) if s not in seeds]
        for s in seeds:
            rows.append(dict(kind="loot", net=net, seed=s, life=0))
    write("cases.ndjson", rows)
def extra():
    """Controls added after the first negatives run: an armed zombie in the air with a running lunge at velocity.y == 0 (the
    not-grounded ai[1]/ai[2] reset belongs to the walkers only), and 190's loot (Black Lens 1/100 then Lens 1/3) over many seeds."""
    tex = json.load(open("npc-textures.json"))
    rows = [dict(kind="textures", npc={k[4:]: [v["width"], v["height"]] for k, v in tex.items()})]   # FindFrame needs the sizes
    rows += [dict(kind="spawn", scn="430-airlunge", net=430, terrain="flat", seed=4545, npcX=3920, playerX=4020)]
    run(rows, "430-airlunge", 80, {10: "airlunge"})
    rows += [dict(kind="loot", net=190, seed=s, life=0) for s in range(16, 1168)]
    write("cases-extra.ndjson", rows)
if __name__ == "__main__":
    {"scan": scan, "extra": extra}[sys.argv[1]]() if sys.argv[1] in ("scan", "extra") else main(int(sys.argv[2]))
