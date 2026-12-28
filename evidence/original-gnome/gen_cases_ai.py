"""Fixed case list for the gnome stage-2 AI probe (Probe.cs kinds "meta"/"ai"; contract stage2/AI-CORPUS.md).
usage: gen_cases_ai.py [--dev]  -> cases-ai.ndjson (or cases-ai-dev.ndjson)
Pixel anchors: NPC Bottom (npcX, npcY), player 0 top-left (playerX, playerY). Floor default 150 (bottom 2400)."""
import json, sys
TEX = {"width": 32, "height": 462, "sha256": "58c111a3afb1aa6785ac330fe6fef50b53bbc8fa1cde31970aa88bd6702f22ac"}  # stage2/xnb/npc-624.json
WALL_NO_WIND = 1   # stone wall (meta: not in WallID.Sets.AllowsWind)
rows = [dict(kind="meta", texture=TEX)]
def ai(scn, terrain="flat", ticks=300, seed=1, day=False, events=None, floor=150, surface=200, wall=0, remix=False,
       npcX=3920, npcY=None, playerX=4020, playerY=None):
    # every scene field is written explicitly (the probe and the replay take no defaults)
    r = dict(kind="ai", scn=scn, terrain=terrain, ticks=ticks, seed=seed, day=day, floor=floor, surface=surface, wall=wall,
             remix=remix, npcX=npcX, npcY=floor * 16 if npcY is None else npcY, playerX=playerX,
             playerY=floor * 16 - 42 if playerY is None else playerY, tex=[TEX["width"], TEX["height"]])
    if terrain in ("bslope", "torch"):      # the cell under / in front of the gnome's centre tile (npcX // 16)
        r["slopeX"], r["slopeY"] = npcX // 16, (floor if terrain == "bslope" else floor - 1)
    if events:
        r["events"] = {str(k): v for k, v in events.items()}
    rows.append(r)
F = 150 * 16
# --- night walking (no stone) ---
ai("flat-right", playerX=4300, seed=1)
ai("flat-left", playerX=3500, seed=2)
ai("flat-moves", playerX=3600, ticks=500, seed=3, events={120: "playerAt:4400:2358", 260: "playerAt:3300:2358", 380: "playerAt:3950:2200"})
ai("player-above", terrain="pillar", playerX=4190, playerY=(150 - 20) * 16 - 42, ticks=400, seed=4)
ai("player-above-near", playerX=3960, playerY=F - 42 - 200, ticks=200, seed=5)
ai("los-near", terrain="wall", npcX=3800, playerX=4000, ticks=500, seed=6)
ai("los-far", terrain="wall", npcX=3200, playerX=4300, ticks=300, seed=7)
ai("los-far-then-near", terrain="wall", npcX=3200, playerX=4300, ticks=500, seed=8, events={150: "playerAt:3500:2358", 300: "playerAt:4300:2358"})
ai("step", terrain="step", npcX=3800, playerX=4300, seed=9)
ai("half", terrain="half", npcX=3800, playerX=4300, seed=10)
ai("low", terrain="low", npcX=3800, playerX=4300, seed=11)
ai("wall-jump", terrain="wall", npcX=3800, playerX=4100, playerY=(150 - 12) * 16, ticks=400, seed=12)
ai("cave-turn", terrain="cave", npcX=3600, playerX=3880, ticks=400, seed=13)
ai("cave-wander", terrain="cave", npcX=3600, playerX=4000, ticks=400, seed=14)
ai("cliff", terrain="cliff", playerX=4300, ticks=400, seed=15)
ai("cliff-left", terrain="cliff", npcX=4300, playerX=3700, ticks=400, seed=16)
ai("pillar-walk", terrain="pillar", playerX=4500, ticks=400, seed=17)
ai("hit", playerX=4300, ticks=200, seed=18, events={60: "hit"})
ai("player-dead", playerX=4300, ticks=200, seed=19, events={80: "playerDead"})
ai("far-los", playerX=4800, ticks=300, seed=20)
ai("air-night", npcY=F - 160, playerX=4300, ticks=150, seed=21)
# --- remix ---
ai("remix-los-near", terrain="wall", remix=True, npcX=3800, playerX=4000, ticks=300, seed=22)
ai("remix-day-walk", remix=True, day=True, playerX=4300, ticks=200, seed=23)
ai("remix-stone", remix=True, floor=280, playerX=4020, playerY=280 * 16 - 42, ticks=40, seed=24)
# --- day: stone or not ---
ai("day-underground", day=True, surface=100, playerX=4300, ticks=300, seed=25)
ai("day-under-wall", day=True, wall=WALL_NO_WIND, npcX=4500, playerX=4900, ticks=400, seed=26)
for s in range(27, 33):
    ai(f"day-ground-{s}", day=True, ticks=20, seed=s)
ai("day-air", day=True, npcY=F - 160, ticks=120, seed=33)
ai("day-air-2", day=True, npcY=F - 320, playerX=3700, ticks=120, seed=34)
ai("night-then-day", playerX=4300, ticks=300, seed=35, events={100: "day"})
ai("day-then-night", day=True, wall=WALL_NO_WIND, npcX=4700, playerX=4000, ticks=300, seed=36, events={40: "night"})
ai("canplace-bslope", terrain="bslope", day=True, playerX=4300, ticks=120, seed=37)
ai("canplace-torch", terrain="torch", day=True, playerX=4300, ticks=120, seed=38)
ai("canplace-torch-left", terrain="torch", day=True, playerX=3500, ticks=120, seed=39)
ai("flat-long", playerX=4500, ticks=600, seed=40)
# --- coverage additions (session 2): the -5 ledge jump from a half brick, LOS blocked at birth (direction 0), LOS blocked while
#     turning to stone in the air
ai("halfstep", terrain="halfstep", npcX=3800, playerX=4000, playerY=(150 - 2) * 16 - 42, seed=41)
ai("dir0-blocked", terrain="wall", npcX=3920, playerX=4100, ticks=200, seed=42)
# a hidden player (LOS blocked, ai[3] = 60) reappears in sight 115 px above the gnome's centre: IL_49dd clears ai[3]
ai("seen-115-above", terrain="wall", npcX=3920, playerX=4100, ticks=200, seed=44, events={60: "playerAt:3800:2249"})
ai("day-air-blocked", terrain="wall", day=True, npcX=3920, npcY=F - 160, playerX=4100, ticks=60, seed=43)
dev = "--dev" in sys.argv
out = rows[:1] + [r for r in rows[1:] if r["scn"] in ("flat-right", "cave-turn", "day-ground-27", "canplace-torch", "los-far", "remix-stone", "canplace-bslope", "day-under-wall", "day-air")] if dev else rows
with open("cases-ai-dev.ndjson" if dev else "cases-ai.ndjson", "w") as f:
    for r in out:
        f.write(json.dumps(r, separators=(",", ":")) + "\n")
print(len(out), "cases")
