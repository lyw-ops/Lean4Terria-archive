# Gnome stage 2 — AI corpus contract (Probe.cs kind "ai"/"meta" ⇄ Replay.lean)

Probe.cs keeps kind "spawn" byte-for-byte (stage-1 captures carry their own Probe.cs copy). New kinds are added.
Capture name `ai`, cases file `cases-ai.ndjson` (from `gen_cases_ai.py`, fixed, listed in `evidence`).

## World (identical generator in Probe.cs `AiTerrain` and Replay.lean `world`)
- W = 512, H = 600, maxTilesX/Y set accordingly, leftWorld 0, rightWorld W*16, topWorld 0, bottomWorld H*16.
- Every tile: active false, type 0, frames 0, liquid 0, wall 0, no slope/half/actuator — then, per case:
  - ground: rows y >= `floor` (case field, default 150) solid dirt (type 0), except where a terrain removes it;
  - `wall` field (default 0): background wall id placed on every cell with x in [200, 300) and y in [100, floor);
  - terrain features (x columns absolute):
    - `flat`: nothing more;
    - `step`: solid at x 248..249, y = floor-1;
    - `half`: half brick (dirt) at x 248, y = floor-1;
    - `low`: solid at x 248, y floor-2..floor-1;
    - `wall`: solid at x 248, y floor-8..floor-1;
    - `cave`: `wall` plus a roof row y = floor-8 for x 220..247 (the 624 turn: SolidTile(Center.X/16, bottom/16 - 8));
    - `cliff`: no ground for x 247..259, y floor..floor+29;
    - `pillar`: solid at x 262, y floor-20..floor-1 (player stands on top / LOS blocker);
    - `bslope`: the ground tile (slopeX, slopeY) = (npcX/16, floor) gets slope 3. Captured: CanPlace(567) is TRUE there
      (statue placed at tick 0, the slope tile is re-framed to frameY 72) — so it is extra SolidTileAllowBottomSlope coverage, not a fail case;
    - `torch` (the CanPlace-FAIL case): an active non-solid tile type 4 (torch, frames 0) at (slopeX, slopeY) = (npcX/16, floor-1),
      i.e. in the statue's lower cell. SolidTileAllowBottomSlope(cx, floor) is true but CanPlace(cx, floor-1, 567) is false, so every
      day tick on that column draws 6 dusts and the AI continues; the statue is placed on the first tick the centre column moves on.
- Main: worldSurface = case `surface` (default 200), rockLayer 300, remixWorld = case `remix` (default false), dayTime = case `day`,
  time 10000, Classic (GameMode 0), netMode 0, dedServ false while updating (TownNPCProfiles cctor run once with dedServ true),
  screenPosition (3400, 1900), screenWidth 1120, screenHeight 704 (dust viewport).
- NPC_624 texture metadata installed (Loaded asset with the shipped XNB width/height) so FindFrame uses the real frame height.

## Case "meta" (one record)
out: `allowsWind` (sorted wall ids with WallID.Sets.AllowsWind true), `frameCount` (Main.npcFrameCount[624]),
`texture` {width, height, sha256 of NPC_624.xnb}, `bannerId` (NPC.BannerID for 624), `statueTile` 567 info if cheap.

## Case "ai" (one scenario per record, no cross-record state)
in (ALL scene fields explicit in every case, no defaults on either side: `terrain floor surface wall remix day npcX npcY playerX
playerY seed ticks tex[w,h]`, plus `slopeX slopeY` for `bslope`/`torch`): `scn`, `seed` (Main.rand = new UnifiedRandom(seed) right before NewNPC), `terrain`, `floor`, `surface`, `wall`, `remix`, `day`,
`npcX`, `npcY` (NewNPC pixel anchor = Bottom; default npcY = floor*16), `playerX`, `playerY` (player 0 position, 20x42,
default playerY = floor*16-42), `ticks`, `events` {tick: name} applied before that tick's UpdateNPC:
`day`, `night`, `playerAt:X:Y` (pixels), `playerDead`, `hit` (justHit true, velocity (-3,-2), life 20).
out:
- `slot`, `birth` (Body full after NewNPC), `player` (as zombie PlayerState), `rng` (table+index after NewNPC);
- `frames`: per tick { `b`: observed-field diffs vs previous frame (first frame vs birth body), `ri`, `rs` (checksum
  s = s*31 + (uint)SeedArray[i]), `d` (active dust count), `rt` every 100 ticks and last,
  `nd`: dust created this tick: [slot, type, posX bits, posY bits, velX bits, velY bits, scale bits, alpha, [r,g,b,a], noGravity, frameX, frameY],
  `tl`: present on any tick where a tile of the window x in [cx-2, cx+2], y in [by-4, by+1] (cx = (int)(Center.X/16), by =
  (int)(Bottom.Y/16) BEFORE the tick, clipped to the world) changed during the tick, and always on the tick the NPC turns inactive:
  rows [x, y, active, type, frameX, frameY, slope, halfBrick, wall, liquid] AFTER the tick, only the changed cells }
- `bannerId` (NPC.BannerID() = 624), `bannerIndex` (BannerSystem.NPCtoBanner(bannerId)), `killCount`
  (BannerSystem.killCount[bannerIndex] at the end; the array is zeroed per case), `bestiaryKills` (Main.BestiaryTracker.Kills.GetKillCount(npc);
  tracker fresh per case), and on an exception inside the case `throws`, `throwsAt`, `throwsTick` (frames up to it are kept).
Observed fields: the zombie leaf's Observed set (position, velocity, old*, directions, target, targetRect, ai, localAI, collide, wet,
life, damage, defense, color, value, knockBackResist, alpha, npcSlots, timeLeft, scale, rotation, gfxOffY, stepSpeed, stairFall,
soundDelay, aiAction, justHit, netUpdate, despawnEncouraged, frame, frameCounter, ...). Floats as bits.
