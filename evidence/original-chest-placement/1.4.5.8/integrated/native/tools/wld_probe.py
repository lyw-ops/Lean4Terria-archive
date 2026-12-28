#!/usr/bin/env python3
"""Independent, read-only parser for vanilla Terraria 1.4.5.8 `.wld` files
(world file format version 326).  Stdlib only.

Field order was read off the shipped assembly (WorldFile.SaveFileFormatHeader,
SaveWorldHeader, SaveWorldFlags, LoadWorldTiles, SaveFooter) with cil_probe.py;
nothing here is copied from another parser.

The world file is opened with mode "rb" and never written.  Output is a JSON
fixture for differential tests:
  * file format: version, revision, section offsets, tileFrameImportant set
  * world header: name, seed, size, spawn, layer boundaries, dungeon, flags ...
  * a rectangular patch of tiles around the spawn: tile id, wall, liquid,
    slope / half-brick, actuation and a derived collision shape

usage:
  wld_probe.py WORLD.wld --tables tile_tables_1458.json --out fixture.json
               [--left 32 --right 32 --up 24 --down 24]   patch extent around spawn
               [--summary]                                 print a human summary

Self-checks (the run aborts if any fails):
  * magic "relogic", file type 2 (world)
  * header parse ends exactly at section offset[1]
  * tile parse ends exactly at section offset[2]
  * footer (true, world name, world id) matches the header and ends at EOF
"""
import argparse
import array
import datetime
import hashlib
import json
import struct
import sys
import uuid

SUPPORTED_VERSION = 326
NO_TILE = 0xFFFF


class R:
    def __init__(self, data):
        self.d = data
        self.p = 0

    def _u(self, fmt, n):
        v = struct.unpack_from(fmt, self.d, self.p)[0]
        self.p += n
        return v

    def u8(self): return self._u("<B", 1)
    def bool(self):
        v = self.u8()
        if v > 1:
            raise ValueError("bool byte %d at %d" % (v, self.p - 1))
        return bool(v)
    def i16(self): return self._u("<h", 2)
    def u16(self): return self._u("<H", 2)
    def i32(self): return self._u("<i", 4)
    def u32(self): return self._u("<I", 4)
    def i64(self): return self._u("<q", 8)
    def u64(self): return self._u("<Q", 8)
    def f32(self): return self._u("<f", 4)
    def f64(self): return self._u("<d", 8)

    def str(self):
        n = shift = 0
        while True:
            b = self.u8()
            n |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                break
        s = self.d[self.p:self.p + n].decode("utf-8")
        self.p += n
        return s

    def raw(self, n):
        v = self.d[self.p:self.p + n]
        self.p += n
        return v


def dotnet_datetime(v):
    ticks = v & 0x3FFFFFFFFFFFFFFF
    kind = (v >> 62) & 3
    try:
        dt = datetime.datetime(1, 1, 1) + datetime.timedelta(microseconds=ticks // 10)
        iso = dt.isoformat()
    except OverflowError:
        iso = None
    return {"raw": v, "ticks": ticks, "kind": ["unspecified", "utc", "local", "local"][kind], "iso": iso}


def parse_file_header(r):
    h = {}
    h["version"] = r.i32()
    magic = r.u64()
    h["magic"] = (magic & 0x00FFFFFFFFFFFFFF).to_bytes(7, "little").decode("ascii", "replace")
    h["file_type"] = magic >> 56
    h["revision"] = r.u32()
    h["favorite_flags"] = r.u64()
    n = r.i16()
    h["section_count"] = n
    h["section_offsets_raw"] = [r.i32() for _ in range(n)]
    cnt = r.u16()
    h["tile_type_count"] = cnt
    imp = []
    bit = 0x80
    cur = 0
    for i in range(cnt):
        if bit == 0x80:
            cur = r.u8()
            bit = 1
        else:
            bit <<= 1
        if cur & bit:
            imp.append(i)
    h["frame_important"] = imp
    h["end_offset"] = r.p
    return h


def parse_world_header(r):
    """Order = WorldFile.SaveWorldHeader + SaveWorldFlags in 1.4.5.8 (version 326)."""
    w = {}
    off = {}

    def rd(name, kind):
        off[name] = r.p
        w[name] = getattr(r, kind)()

    def bools(*names):
        for n in names:
            rd(n, "bool")

    def ints(*names):
        for n in names:
            rd(n, "i32")

    rd("worldName", "str")
    rd("seedText", "str")
    rd("worldGeneratorVersion", "u64")
    off["uniqueId"] = r.p
    w["uniqueId"] = str(uuid.UUID(bytes_le=bytes(r.raw(16))))
    ints("worldId", "leftWorld", "rightWorld", "topWorld", "bottomWorld", "maxTilesY", "maxTilesX")
    # ---- SaveWorldFlags
    rd("gameMode", "i32")
    bools("drunkWorld", "getGoodWorld", "tenthAnniversaryWorld", "dontStarveWorld",
          "notTheBeesWorld", "remixWorld", "noTrapsWorld", "zenithWorld", "skyblockWorld")
    off["creationTime"] = r.p
    w["creationTime"] = dotnet_datetime(r.i64())
    off["lastSaveUtcNow"] = r.p
    w["lastSaveUtcNow"] = dotnet_datetime(r.i64())
    rd("moonType", "u8")
    w["treeX"] = [r.i32() for _ in range(3)]
    w["treeStyle"] = [r.i32() for _ in range(4)]
    w["caveBackX"] = [r.i32() for _ in range(3)]
    w["caveBackStyle"] = [r.i32() for _ in range(4)]
    ints("iceBackStyle", "jungleBackStyle", "hellBackStyle", "spawnTileX", "spawnTileY")
    rd("worldSurface", "f64")
    rd("rockLayer", "f64")
    rd("time", "f64")
    rd("dayTime", "bool")
    rd("moonPhase", "i32")
    bools("bloodMoon", "eclipse")
    ints("dungeonX", "dungeonY")
    bools("crimson", "downedBoss1", "downedBoss2", "downedBoss3", "downedQueenBee",
          "downedMechBoss1", "downedMechBoss2", "downedMechBoss3", "downedMechBossAny",
          "downedPlantBoss", "downedGolemBoss", "downedSlimeKing", "savedGoblin", "savedWizard",
          "savedMech", "downedGoblins", "downedClown", "downedFrost", "downedPirates",
          "shadowOrbSmashed", "spawnMeteor")
    rd("shadowOrbCount", "u8")
    rd("altarCount", "i32")
    bools("hardMode", "afterPartyOfDoom")
    ints("invasionDelay", "invasionSize", "invasionType")
    rd("invasionX", "f64")
    rd("slimeRainTime", "f64")
    rd("sundialCooldown", "u8")
    rd("raining", "bool")
    rd("rainTime", "i32")
    rd("maxRain", "f32")
    ints("oreTierCobalt", "oreTierMythril", "oreTierAdamantite")
    for n in ("treeBG1", "corruptBG", "jungleBG", "snowBG", "hallowBG", "crimsonBG", "desertBG", "oceanBG"):
        rd(n, "u8")
    rd("cloudBGActive", "i32")
    rd("numClouds", "i16")
    rd("windSpeedTarget", "f32")
    w["anglerWhoFinishedToday"] = [r.str() for _ in range(r.i32())]
    rd("savedAngler", "bool")
    rd("anglerQuest", "i32")
    bools("savedStylist", "savedTaxCollector", "savedGolfer")
    ints("invasionSizeStart", "cultistDelay")
    # BannerSystem.Save
    off["bannerKillCount"] = r.p
    kc = [r.i32() for _ in range(r.i16())]
    cb = [r.u16() for _ in range(r.i16())]
    w["bannerSystem"] = {"killCountLength": len(kc), "killCountNonZero": {i: v for i, v in enumerate(kc) if v},
                         "claimableLength": len(cb), "claimableNonZero": {i: v for i, v in enumerate(cb) if v}}
    bools("fastForwardTimeToDawn", "downedFishron", "downedMartians", "downedAncientCultist",
          "downedMoonlord", "downedHalloweenKing", "downedHalloweenTree", "downedChristmasIceQueen",
          "downedChristmasSantank", "downedChristmasTree", "downedTowerSolar", "downedTowerVortex",
          "downedTowerNebula", "downedTowerStardust", "towerActiveSolar", "towerActiveVortex",
          "towerActiveNebula", "towerActiveStardust", "lunarApocalypseIsUp", "partyManual",
          "partyGenuine")
    rd("partyCooldown", "i32")
    w["partyCelebratingNPCs"] = [r.i32() for _ in range(r.i32())]
    rd("sandstormHappening", "bool")
    rd("sandstormTimeLeft", "i32")
    rd("sandstormSeverity", "f32")
    rd("sandstormIntendedSeverity", "f32")
    bools("savedBartender", "dd2DownedInvasionT1", "dd2DownedInvasionT2", "dd2DownedInvasionT3")
    for n in ("mushroomBG", "underworldBG", "treeBG2", "treeBG3", "treeBG4"):
        rd(n, "u8")
    rd("combatBookWasUsed", "bool")
    rd("lanternNightCooldown", "i32")
    bools("lanternNightGenuine", "lanternNightManual", "lanternNightNextNightIsGenuine")
    w["treeTopsVariations"] = [r.i32() for _ in range(r.i32())]
    bools("forceHalloweenForToday", "forceXMasForToday")
    ints("oreTierCopper", "oreTierIron", "oreTierSilver", "oreTierGold")
    bools("boughtCat", "boughtDog", "boughtBunny", "downedEmpressOfLight", "downedQueenSlime",
          "downedDeerclops", "unlockedSlimeBlueSpawn", "unlockedMerchantSpawn",
          "unlockedDemolitionistSpawn", "unlockedPartyGirlSpawn", "unlockedDyeTraderSpawn",
          "unlockedTruffleSpawn", "unlockedArmsDealerSpawn", "unlockedNurseSpawn",
          "unlockedPrincessSpawn", "combatBookVolumeTwoWasUsed", "peddlersSatchelWasUsed",
          "unlockedSlimeGreenSpawn", "unlockedSlimeOldSpawn", "unlockedSlimePurpleSpawn",
          "unlockedSlimeRainbowSpawn", "unlockedSlimeRedSpawn", "unlockedSlimeYellowSpawn",
          "unlockedSlimeCopperSpawn", "fastForwardTimeToDusk")
    rd("moondialCooldown", "u8")
    bools("forceHalloweenForever", "forceXMasForever", "vampireSeed", "infectedSeed")
    ints("meteorShowerCount", "coinRain")
    rd("teamBasedSpawnsSeed", "bool")
    off["extraSpawnPoints"] = r.p
    w["extraSpawnPoints"] = [[r.i16(), r.i16()] for _ in range(r.u8())]
    bools("dualDungeonsSeed", "moreLightningSeed", "noLightningSeed")
    off["manifest"] = r.p
    manifest = r.str()
    try:
        w["manifest"] = json.loads(manifest)
    except ValueError:
        w["manifest"] = manifest
    return w, off


class Tiles:
    """Column-major flat arrays, index = x * height + y (the file's own order)."""

    def __init__(self, width, height):
        n = width * height
        self.w, self.h = width, height
        self.type = array.array("H", [NO_TILE]) * n
        self.frame_x = array.array("h", [0]) * n
        self.frame_y = array.array("h", [0]) * n
        self.wall = array.array("H", [0]) * n
        self.liquid = bytearray(n)
        self.liquid_type = bytearray(n)   # 0 none 1 water 2 lava 3 honey 4 shimmer
        self.brick = bytearray(n)         # raw (h2>>4)&7 : 0 none, 1 half, 2..5 = slope 1..4
        self.flags = array.array("H", [0]) * n
        self.color = bytearray(n)
        self.wall_color = bytearray(n)


F_ACTUATOR, F_INACTIVE, F_WIRE1, F_WIRE2, F_WIRE3, F_WIRE4, F_INVIS_BLOCK, F_INVIS_WALL, \
    F_BRIGHT_BLOCK, F_BRIGHT_WALL = (1 << i for i in range(10))


def parse_tiles(r, width, height, important):
    """Mirror of WorldFile.LoadWorldTiles (1.4.5.8).  Slope bits are kept raw; the
    loader additionally gates them on TileID.Sets.SaveSlopes[type] (see fixture notes)."""
    t = Tiles(width, height)
    d = r.d
    p = r.p
    imp = bytearray(max(important) + 2 if important else 1)
    for i in important:
        imp[i] = 1
    nimp = len(imp)
    runs = 0
    for x in range(width):
        base = x * height
        y = 0
        while y < height:
            h1 = d[p]; p += 1
            h2 = h3 = h4 = 0
            if h1 & 1:
                h2 = d[p]; p += 1
                if h2 & 1:
                    h3 = d[p]; p += 1
                    if h3 & 1:
                        h4 = d[p]; p += 1
            ttype = NO_TILE
            fx = fy = -1
            col = wcol = 0
            if h1 & 2:
                if h1 & 32:
                    ttype = d[p] | (d[p + 1] << 8); p += 2
                else:
                    ttype = d[p]; p += 1
                if ttype < nimp and imp[ttype]:
                    fx, fy = struct.unpack_from("<hh", d, p); p += 4
                    if ttype == 144:
                        fy = 0
                if h3 & 8:
                    col = d[p]; p += 1
            wall = 0
            if h1 & 4:
                wall = d[p]; p += 1
                if h3 & 16:
                    wcol = d[p]; p += 1
            liq = lt = 0
            lbits = (h1 & 24) >> 3
            if lbits:
                liq = d[p]; p += 1
                lt = 4 if h3 & 128 else lbits
            brick = (h2 & 112) >> 4 if h2 > 1 else 0
            fl = 0
            if h2 > 1:
                if h2 & 2: fl |= F_WIRE1
                if h2 & 4: fl |= F_WIRE2
                if h2 & 8: fl |= F_WIRE3
            if h3 > 1:
                if h3 & 2: fl |= F_ACTUATOR
                if h3 & 4: fl |= F_INACTIVE
                if h3 & 32: fl |= F_WIRE4
                if h3 & 64:
                    wall |= d[p] << 8; p += 1
            if h4 > 1:
                if h4 & 2: fl |= F_INVIS_BLOCK
                if h4 & 4: fl |= F_INVIS_WALL
                if h4 & 8: fl |= F_BRIGHT_BLOCK
                if h4 & 16: fl |= F_BRIGHT_WALL
            rle = (h1 & 192) >> 6
            if rle == 0:
                k = 0
            elif rle == 1:
                k = d[p]; p += 1
            else:
                k = d[p] | (d[p + 1] << 8); p += 2
                if k >= 0x8000:
                    k -= 0x10000
            n = k + 1
            if n < 1 or y + n > height:
                raise ValueError("bad RLE run %d at x=%d y=%d (offset %d)" % (k, x, y, p))
            i0 = base + y
            if n == 1:
                t.type[i0] = ttype; t.wall[i0] = wall
                if ttype != NO_TILE:
                    t.frame_x[i0] = fx; t.frame_y[i0] = fy
                t.liquid[i0] = liq; t.liquid_type[i0] = lt; t.brick[i0] = brick
                t.flags[i0] = fl; t.color[i0] = col; t.wall_color[i0] = wcol
            else:
                i1 = i0 + n
                if ttype != NO_TILE:
                    t.type[i0:i1] = array.array("H", [ttype]) * n
                    t.frame_x[i0:i1] = array.array("h", [fx]) * n
                    t.frame_y[i0:i1] = array.array("h", [fy]) * n
                if wall:
                    t.wall[i0:i1] = array.array("H", [wall]) * n
                if liq:
                    t.liquid[i0:i1] = bytes([liq]) * n
                    t.liquid_type[i0:i1] = bytes([lt]) * n
                if brick:
                    t.brick[i0:i1] = bytes([brick]) * n
                if fl:
                    t.flags[i0:i1] = array.array("H", [fl]) * n
                if col:
                    t.color[i0:i1] = bytes([col]) * n
                if wcol:
                    t.wall_color[i0:i1] = bytes([wcol]) * n
            y += n
            runs += 1
    r.p = p
    return t, runs


# collision shape codes used by the fixture
SHAPE_LEGEND = {
    ".": "no collision: no tile, non-solid tile, or actuated (inActive) tile",
    "#": "full solid block (tileSolid, not tileSolidTop, brick 0)",
    "=": "half brick (brick 1): lower half of the cell is solid",
    "1": "slope 1 (brick 2): bottom-left corner filled, surface falls to the right",
    "2": "slope 2 (brick 3): bottom-right corner filled, surface rises to the right",
    "3": "slope 3 (brick 4): top-left corner filled (ceiling slope)",
    "4": "slope 4 (brick 5): top-right corner filled (ceiling slope)",
    "^": "solid-top only (tileSolid and tileSolidTop, e.g. platforms): collides from above",
    "-": "solid-top with half-brick or slope bits set (raw value in `brick`)",
}


def shape_of(ttype, brick, flags, solid, solid_top):
    if ttype == NO_TILE or flags & F_INACTIVE or ttype >= len(solid) or not solid[ttype]:
        return "."
    if solid_top[ttype]:
        return "^" if brick == 0 else "-"
    if brick == 0:
        return "#"
    if brick == 1:
        return "="
    return str(brick - 1) if brick <= 5 else "?"


def build(args):
    data = open(args.world, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    r = R(data)
    fh = parse_file_header(r)
    if fh["magic"] != "relogic" or fh["file_type"] != 2:
        sys.exit("not a Terraria world file")
    if fh["version"] != SUPPORTED_VERSION and not args.force:
        sys.exit("file format version %d; this probe was verified for %d only (use --force)" %
                 (fh["version"], SUPPORTED_VERSION))
    offs = fh["section_offsets_raw"]
    checks = {}
    # offsets[i] is the END of block i (file-format header is block 0) = start of the next one
    checks["file_header_ends_at_offset0"] = (fh["end_offset"] == offs[0])

    r.p = offs[0]
    wh, field_off = parse_world_header(r)
    checks["world_header_ends_at_offset1"] = (r.p == offs[1])
    if not checks["world_header_ends_at_offset1"]:
        sys.exit("world header parse ended at %d, expected %d" % (r.p, offs[1]))
    W, H = wh["maxTilesX"], wh["maxTilesY"]

    r.p = offs[1]
    tiles, runs = parse_tiles(r, W, H, fh["frame_important"])
    checks["tiles_end_at_offset2"] = (r.p == offs[2])
    if not checks["tiles_end_at_offset2"]:
        sys.exit("tile parse ended at %d, expected %d" % (r.p, offs[2]))

    r.p = offs[10]
    f_ok, f_name, f_id = r.bool(), r.str(), r.i32()
    checks["footer_matches_header"] = (f_ok and f_name == wh["worldName"] and f_id == wh["worldId"])
    checks["footer_ends_at_eof"] = (r.p == len(data))
    if not (checks["footer_matches_header"] and checks["footer_ends_at_eof"]):
        sys.exit("footer check failed: %r" % ((f_ok, f_name, f_id, r.p, len(data)),))

    # SaveWorld_Version2: offsets[i] = stream position after block i was written
    blocks = ["file_format_header", "world_header", "tiles", "chests", "signs", "npcs",
              "tile_entities", "pressure_plates", "town_manager", "bestiary", "creative_powers"]
    sections = []
    for i, nm in enumerate(blocks):
        s0 = 0 if i == 0 else offs[i - 1]
        sections.append({"name": nm, "start": s0, "end": offs[i], "size": offs[i] - s0})
    sections.append({"name": "footer", "start": offs[10], "end": len(data), "size": len(data) - offs[10]})
    checks["section_offsets_monotonic"] = all(a <= b for a, b in zip(offs, offs[1:])) and offs[10] <= len(data)
    tables = json.load(open(args.tables)) if args.tables else None
    solid = solid_top = None
    if tables:
        ntile = tables["counts"]["TileID"]
        solid = [False] * ntile
        solid_top = [False] * ntile
        for i in tables["tables_true_indices"]["tileSolid"]:
            solid[i] = True
        for i in tables["tables_true_indices"]["tileSolidTop"]:
            solid_top[i] = True
        checks["tile_type_count_matches_assembly"] = (ntile == fh["tile_type_count"])
        checks["frame_important_matches_assembly"] = (
            tables["tables_true_indices"]["tileFrameImportant"] == fh["frame_important"])

    sx, sy = wh["spawnTileX"], wh["spawnTileY"]
    x0, x1 = max(0, sx - args.left), min(W, sx + args.right)
    y0, y1 = max(0, sy - args.up), min(H, sy + args.down)

    def col(arr, x, ya, yb):
        return arr[x * H + ya:x * H + yb]

    def grid(arr, conv=int):
        return [[conv(arr[x * H + y]) for x in range(x0, x1)] for y in range(y0, y1)]

    patch = {
        "origin_tile": [x0, y0],
        "width": x1 - x0, "height": y1 - y0,
        "spawn_in_patch": [sx - x0, sy - y0],
        "layout": "rows[y][x]; row 0 is the top (smallest world y); world x = origin_x + x, world y = origin_y + y",
        "tile_id": grid(tiles.type, lambda v: -1 if v == NO_TILE else v),
        "wall_id": grid(tiles.wall),
        "liquid_amount": grid(tiles.liquid),
        "liquid_type": grid(tiles.liquid_type),
        "brick": grid(tiles.brick),
        "inactive": grid(tiles.flags, lambda v: 1 if v & F_INACTIVE else 0),
        "frame_x": grid(tiles.frame_x), "frame_y": grid(tiles.frame_y),
    }
    used = sorted({v for row in patch["tile_id"] for v in row if v >= 0})
    if solid:
        rows = []
        for y in range(y0, y1):
            rows.append("".join(shape_of(tiles.type[x * H + y], tiles.brick[x * H + y],
                                         tiles.flags[x * H + y], solid, solid_top)
                                for x in range(x0, x1)))
        patch["shape_rows"] = rows
        patch["shape_legend"] = SHAPE_LEGEND
        patch["tile_ids_present"] = {str(t): {"tileSolid": solid[t], "tileSolidTop": solid_top[t],
                                              "frameImportant": t in set(fh["frame_important"])}
                                     for t in used}
        bad = sorted({tiles.type[x * H + y] for x in range(x0, x1) for y in range(y0, y1)
                      if tiles.brick[x * H + y] and tiles.type[x * H + y] != NO_TILE
                      and not solid[tiles.type[x * H + y]]})
        patch["brick_bits_on_non_solid_tile_ids"] = bad
    # first colliding cell from the top of the world for each patch column (surface profile)
    if solid:
        prof = []
        for x in range(x0, x1):
            yy = next((y for y in range(H) if shape_of(tiles.type[x * H + y], tiles.brick[x * H + y],
                                                       tiles.flags[x * H + y], solid, solid_top) != "."), -1)
            prof.append(yy)
        patch["first_colliding_y_per_column"] = prof
    patch_sha = hashlib.sha256(json.dumps(
        [patch["tile_id"], patch["wall_id"], patch["liquid_amount"], patch["liquid_type"],
         patch["brick"], patch["inactive"]], separators=(",", ":")).encode()).hexdigest()
    patch["content_sha256"] = patch_sha

    # whole-world statistics (cheap regression anchors)
    hist = {}
    for v in tiles.type:
        hist[v] = hist.get(v, 0) + 1
    empty = hist.pop(NO_TILE, 0)
    lcount = [0] * 5
    for a, lt in zip(tiles.liquid, tiles.liquid_type):
        if a:
            lcount[lt] += 1
    bcount = [0] * 8
    for b in tiles.brick:
        bcount[b] += 1
    stats = {
        "cells": W * H, "rle_runs": runs, "active_tiles": W * H - empty, "empty_cells": empty,
        "distinct_tile_ids": len(hist),
        "tile_id_histogram_top20": [[k, v] for k, v in sorted(hist.items(), key=lambda kv: -kv[1])[:20]],
        "liquid_cells": {"water": lcount[1], "lava": lcount[2], "honey": lcount[3], "shimmer": lcount[4]},
        "brick_cells": {"half": bcount[1], "slope1": bcount[2], "slope2": bcount[3],
                        "slope3": bcount[4], "slope4": bcount[5], "other": bcount[6] + bcount[7]},
        "inactive_cells": sum(1 for f in tiles.flags if f & F_INACTIVE),
        "tile_ids_with_brick_bits_but_not_tileSolid": sorted(
            {tt for tt, b in zip(tiles.type, tiles.brick) if b and tt != NO_TILE and not solid[tt]}) if solid else None,
        "tiles_section_sha256": hashlib.sha256(data[offs[1]:offs[2]]).hexdigest(),
        "decoded_tiles_sha256": hashlib.sha256(b"".join([
            tiles.type.tobytes(), tiles.wall.tobytes(), bytes(tiles.liquid), bytes(tiles.liquid_type),
            bytes(tiles.brick), tiles.flags.tobytes(), tiles.frame_x.tobytes(), tiles.frame_y.tobytes()])).hexdigest(),
        "walled_cells": sum(1 for v in tiles.wall if v),
    }

    # spawn neighbourhood facts (measured, not assumed)
    def cell(x, y):
        i = x * H + y
        tt = tiles.type[i]
        return {"x": x, "y": y, "tile_id": -1 if tt == NO_TILE else tt, "wall_id": tiles.wall[i],
                "liquid": tiles.liquid[i], "brick": tiles.brick[i],
                "shape": shape_of(tt, tiles.brick[i], tiles.flags[i], solid, solid_top) if solid else None}
    spawn_probe = {
        "column_at_spawn_x": [cell(sx, y) for y in range(sy - 4, sy + 3)],
        "floor_row_cells": [cell(x, sy) for x in range(sx - 2, sx + 3)],
        "note": "Main.spawnTileX/Y as stored; Player.Spawn_* may still adjust the actual position at runtime",
    }

    doc = {
        "fixture_format": 1,
        "sample": {"path": args.world, "size": len(data), "sha256": sha},
        "game": {"release": "1.4.5.8", "file_format_version": fh["version"]},
        "collision_tables": ({"path": args.tables, "source_assembly": tables["source_assembly"],
                              "method": tables["method"]} if tables else None),
        "self_checks": checks,
        "file_format": {
            "version": fh["version"], "magic": fh["magic"], "file_type": fh["file_type"],
            "revision": fh["revision"], "favorite_flags": fh["favorite_flags"],
            "section_count": fh["section_count"], "section_offsets_raw": offs,
            "sections": sections,
            "tile_type_count": fh["tile_type_count"],
            "frame_important_count": len(fh["frame_important"]),
            "frame_important": fh["frame_important"],
        },
        "world": {
            "name": wh["worldName"], "seed_text": wh["seedText"],
            "generator_version": wh["worldGeneratorVersion"],
            "generator_version_hex": "0x%016x" % wh["worldGeneratorVersion"],
            "unique_id": wh["uniqueId"], "world_id": wh["worldId"],
            "width_tiles": W, "height_tiles": H,
            "bounds_px": {"left": wh["leftWorld"], "right": wh["rightWorld"],
                          "top": wh["topWorld"], "bottom": wh["bottomWorld"]},
            "game_mode": wh["gameMode"],
            "spawn_tile": [sx, sy],
            "dungeon_tile": [wh["dungeonX"], wh["dungeonY"]],
            "crimson": wh["crimson"],
        },
        "layers": {
            "world_surface": wh["worldSurface"], "rock_layer": wh["rockLayer"],
            "underworld_layer": H - 200,
            "sources": {"world_surface": "header Main.worldSurface (f64)",
                        "rock_layer": "header Main.rockLayer (f64)",
                        "underworld_layer": "Main.get_UnderworldLayer = maxTilesY - 200 (IL, not stored in file)"},
        },
        "header_field_offsets": field_off,
        "header": wh,
        "worldgen_manifest_passes": ([{"index": i, "name": g.get("Name"), "rand_next": g.get("RandNext"),
                                       "hash": g.get("Hash"), "skipped": g.get("Skipped")}
                                      for i, g in enumerate(wh["manifest"].get("GenPassResults", []))]
                                     if isinstance(wh["manifest"], dict) else None),
        "worldgen_manifest_final_hash": wh["manifest"].get("FinalHash") if isinstance(wh["manifest"], dict) else None,
        "world_stats": stats,
        "spawn_probe": spawn_probe,
        "patch": patch,
        "encoding_notes": {
            "tile_id": "-1 = no active tile, else TileID",
            "liquid_type": "0 none, 1 water, 2 lava, 3 honey, 4 shimmer",
            "brick": "raw (header2 >> 4) & 7 from the file: 0 none, 1 half brick, 2..5 = Tile.slope() 1..4 "
                     "(equals Tile.blockType()). LoadWorldTiles applies it only when TileID.Sets.SaveSlopes[type].",
            "shape": "derived = f(tile_id, brick, inactive, Main.tileSolid, Main.tileSolidTop); see patch.shape_legend",
        },
    }
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("world")
    ap.add_argument("--tables", help="tile_tables_1458.json from tile_tables.py (needed for collision shapes)")
    ap.add_argument("--out")
    ap.add_argument("--left", type=int, default=32)
    ap.add_argument("--right", type=int, default=32)
    ap.add_argument("--up", type=int, default=24)
    ap.add_argument("--down", type=int, default=24)
    ap.add_argument("--summary", action="store_true")
    ap.add_argument("--force", action="store_true", help="try other file format versions")
    args = ap.parse_args()
    doc = build(args)
    if args.out:
        with open(args.out, "w") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
    if args.summary or not args.out:
        w = doc["world"]
        print("sample   %s  (%d bytes, sha256 %s)" % (doc["sample"]["path"], doc["sample"]["size"], doc["sample"]["sha256"]))
        print("format   version %d  revision %d  tile types %d  frame-important %d" % (
            doc["file_format"]["version"], doc["file_format"]["revision"],
            doc["file_format"]["tile_type_count"], doc["file_format"]["frame_important_count"]))
        print("world    name=%r seed=%r size=%dx%d mode=%d genver=%s crimson=%s" % (
            w["name"], w["seed_text"], w["width_tiles"], w["height_tiles"], w["game_mode"],
            w["generator_version_hex"], w["crimson"]))
        print("spawn    %s   dungeon %s" % (w["spawn_tile"], w["dungeon_tile"]))
        print("layers   %s" % {k: v for k, v in doc["layers"].items() if k != "sources"})
        print("sections")
        for s in doc["file_format"]["sections"]:
            print("   %-20s %9d .. %9d  (%d bytes)" % (s["name"], s["start"], s["end"], s["size"]))
        print("checks   %s" % doc["self_checks"])
        print("stats    %s" % {k: v for k, v in doc["world_stats"].items() if k != "tile_id_histogram_top20"})
        print("top ids  %s" % doc["world_stats"]["tile_id_histogram_top20"])
        p = doc["patch"]
        print("patch    origin %s size %dx%d spawn_in_patch %s sha256 %s" % (
            p["origin_tile"], p["width"], p["height"], p["spawn_in_patch"], p["content_sha256"]))
        if "shape_rows" in p:
            print("         tile ids present: %s" % p["tile_ids_present"])
            for i, row in enumerate(p["shape_rows"]):
                mark = " <- spawnTileY" if i == p["spawn_in_patch"][1] else ""
                print("   %4d %s%s" % (p["origin_tile"][1] + i, row, mark))
            print("        " + " " * p["spawn_in_patch"][0] + "^ spawnTileX")


if __name__ == "__main__":
    main()
