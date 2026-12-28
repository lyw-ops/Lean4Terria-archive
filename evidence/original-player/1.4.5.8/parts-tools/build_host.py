#!/usr/bin/env python3
"""Assemble Probe.exe: a command-stream host that calls the *vanilla*
Terraria.Collision methods inside the game's own Mono runtime.

    Probe.exe <commands.bin> <results.bin> <scratch-save-dir>

Program.SavePath is set to <scratch-save-dir> before Terraria.Main is first touched
(Main's type initializer derives its Worlds/Players paths from it), so the game's
static state never points at the user's real save folder.

Command stream (little endian, BinaryReader conventions):
  0 END
  1 INIT          run Main.Initialize_TileAndNPCData1/2 via reflection    -> u8 1
                  (creates Main.rand = new UnifiedRandom(0) first if it is null)
  2 SETTILE       i32 x, i32 y, u16 type, bool active, bool halfBrick, u8 slope,
                  bool inActive, i16 frameX, i16 frameY     (Main.tile[x,y] = new Tile{...})
  3 TILECOLLISION f32 posX,posY,velX,velY, i32 width,height, bool fallThrough, bool fall2,
                  i32 gravDir, bool ignoreDoors, bool ignoreAetheriumPlatforms, bool hoik
                  -> f32 X, f32 Y, 8 x bool Collision flags
  4 SLOPECOLLISION f32 posX,posY,velX,velY, i32 width,height, f32 gravity, bool fall,
                  bool ignoreAetheriumPlatforms
                  -> f32 X,Y,Z,W, 8 x bool Collision flags
  5 SETBOOL       u8 which (0 tileSolid, 1 tileSolidTop), i32 index, bool value
  6 DUMPBOOLS     u8 which                                   -> i32 length, length x bool
  7 CLEARTILE     i32 x, i32 y                               (Main.tile[x,y] = null)
  8 INFO                                                     -> i32 maxTilesX, i32 maxTilesY, f32 Collision.Epsilon
  9 RESETFLAGS    all 8 Collision flags = false
Flags order: up, down, stair, stairFall, honey, shimmer, sloping, landMine.

usage: build_host.py <out/Probe.exe>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ilasm_mini import *  # noqa: F401,F403

FLAGS = ["up", "down", "stair", "stairFall", "honey", "shimmer", "sloping", "landMine"]


def build():
    a = Asm("Probe")
    ms = a.asmref("mscorlib", (4, 0, 0, 0), bytes.fromhex("b77a5c561934e089"))
    ter = a.asmref("TerrariaServer", (1, 4, 5, 8))
    fna = a.asmref("FNA", (26, 3, 0, 0))

    T = lambda asm, ns, n: a.typeref(asm, ns, n)
    File, FileStream, Stream = T(ms, "System.IO", "File"), T(ms, "System.IO", "FileStream"), T(ms, "System.IO", "Stream")
    BR, BW = T(ms, "System.IO", "BinaryReader"), T(ms, "System.IO", "BinaryWriter")
    Type, RTH = T(ms, "System", "Type"), T(ms, "System", "RuntimeTypeHandle")
    MethodInfo, MethodBase = T(ms, "System.Reflection", "MethodInfo"), T(ms, "System.Reflection", "MethodBase")
    BindingFlags = T(ms, "System.Reflection", "BindingFlags")
    Main, Tile, Collision = T(ter, "Terraria", "Main"), T(ter, "Terraria", "Tile"), T(ter, "Terraria", "Collision")
    Program = T(ter, "Terraria", "Program")
    URand = T(ter, "Terraria.Utilities", "UnifiedRandom")
    V2, V4 = T(fna, "Microsoft.Xna.Framework", "Vector2"), T(fna, "Microsoft.Xna.Framework", "Vector4")

    tile_arr = b"\x14" + a.cls(Tile) + b"\x02\x00\x02\x00\x00"       # Tile[0...,0...] exactly as in Main.tile's signature
    tile_arr_spec = a.typespec(tile_arr)
    bool_arr = szarray(BOOL)

    m = a.member
    open_read = m(File, "OpenRead", msig(a.cls(FileStream), [STRING]))
    create = m(File, "Create", msig(a.cls(FileStream), [STRING]))
    br_ctor = m(BR, ".ctor", msig(VOID, [a.cls(Stream)], True))
    bw_ctor = m(BW, ".ctor", msig(VOID, [a.cls(Stream)], True))
    rd = {k: m(BR, n, msig(t, [], True)) for k, n, t in [
        ("u8", "ReadByte", U1), ("bool", "ReadBoolean", BOOL), ("i16", "ReadInt16", I2),
        ("u16", "ReadUInt16", U2), ("i32", "ReadInt32", I4), ("f32", "ReadSingle", R4)]}
    wr = {k: m(BW, "Write", msig(VOID, [t], True)) for k, t in [
        ("u8", U1), ("bool", BOOL), ("i32", I4), ("f32", R4)]}
    bw_flush = m(BW, "Flush", msig(VOID, [], True))
    bw_close = m(BW, "Close", msig(VOID, [], True))
    get_type = m(Type, "GetTypeFromHandle", msig(a.cls(Type), [a.vt(RTH)]))
    get_method = m(Type, "GetMethod", msig(a.cls(MethodInfo), [STRING, a.vt(BindingFlags)], True))
    invoke = m(MethodBase, "Invoke", msig(OBJECT, [OBJECT, szarray(OBJECT)], True))

    f_tile = m(Main, "tile", fsig(tile_arr))
    f_rand = m(Main, "rand", fsig(a.cls(URand)))
    f_solid = m(Main, "tileSolid", fsig(bool_arr))
    f_solidtop = m(Main, "tileSolidTop", fsig(bool_arr))
    f_maxx, f_maxy = m(Main, "maxTilesX", fsig(I4)), m(Main, "maxTilesY", fsig(I4))
    tile_set = m(tile_arr_spec, "Set", msig(VOID, [I4, I4, a.cls(Tile)], True), spec=True)
    tile_ctor = m(Tile, ".ctor", msig(VOID, [], True))
    t_type, t_fx, t_fy = m(Tile, "type", fsig(U2)), m(Tile, "frameX", fsig(I2)), m(Tile, "frameY", fsig(I2))
    t_active = m(Tile, "active", msig(VOID, [BOOL], True))
    t_half = m(Tile, "halfBrick", msig(VOID, [BOOL], True))
    t_slope = m(Tile, "slope", msig(VOID, [U1], True))
    t_inactive = m(Tile, "inActive", msig(VOID, [BOOL], True))
    v2, v4 = a.vt(V2), a.vt(V4)
    v2_ctor = m(V2, ".ctor", msig(VOID, [R4, R4], True))
    v2x, v2y = m(V2, "X", fsig(R4)), m(V2, "Y", fsig(R4))
    v4f = [m(V4, n, fsig(R4)) for n in "XYZW"]
    tile_collision = m(Collision, "TileCollision",
                       msig(v2, [v2, v2, I4, I4, BOOL, BOOL, I4, BOOL, BOOL, BOOL]))
    slope_collision = m(Collision, "SlopeCollision", msig(v4, [v2, v2, I4, I4, R4, BOOL, BOOL]))
    walk = m(Collision, "WalkDownSlope", msig(v4, [v2, v2, I4, I4, R4]))
    liquid_field = m(Tile, "liquid", fsig(U1))
    lava_set = m(Tile, "lava", msig(VOID, [BOOL], True))
    water = m(Collision, "WaterCollision", msig(v2, [v2, v2, I4, I4, BOOL, BOOL, BOOL]))
    byref = lambda t: b"\x10" + t
    step_base = [byref(v2), byref(v2), I4, I4, byref(R4), byref(R4), I4, BOOL]
    step_up = m(Collision, "StepUp", msig(VOID, step_base + [I4]))
    step_down = m(Collision, "StepDown", msig(VOID, step_base))
    f_bottom = m(Main, "bottomWorld", fsig(R4))
    c_flags = [m(Collision, n, fsig(BOOL)) for n in FLAGS]
    c_eps = m(Collision, "Epsilon", fsig(R4))

    L_BR, L_BW, L_OP, L_TILE, L_V2, L_V4, L_ARR, L_I, L_X, L_Y, L_VEL, L_SPEED, L_GFX = range(13)
    locals_sig = lsig([a.cls(BR), a.cls(BW), I4, a.cls(Tile), v2, v4, bool_arr, I4, I4, I4, v2, R4, R4])

    il = IL()
    e = il.e

    def read(kind):
        e("ldloc", L_BR).e("callvirt", rd[kind])

    def write_flags():
        for f in c_flags:
            e("ldloc", L_BW).e("ldsfld", f).e("callvirt", wr["bool"])

    def pick_array(tag):
        read("u8")
        e("brtrue", tag + "_top").e("ldsfld", f_solid).e("stloc", L_ARR).e("br", tag + "_go")
        il.label(tag + "_top")
        e("ldsfld", f_solidtop).e("stloc", L_ARR)
        il.label(tag + "_go")

    e("ldarg", 0).e("ldc.i4", 0).e("ldelem.ref").e("call", open_read).e("newobj", br_ctor).e("stloc", L_BR)
    e("ldarg", 0).e("ldc.i4", 1).e("ldelem.ref").e("call", create).e("newobj", bw_ctor).e("stloc", L_BW)

    il.label("LOOP")
    read("u8")
    e("stloc", L_OP).e("ldloc", L_OP)
    e("switch", ["END", "INIT", "SETTILE", "TILECOL", "SLOPECOL", "SETBOOL", "DUMPBOOLS", "CLEARTILE",
                 "INFO", "RESETFLAGS", "WALKDOWN", "LIQUID", "WATER", "STEPUP", "STEPDOWN", "BOTTOM"])
    e("br", "END")

    il.label("INIT")
    # Initialize_TileAndNPCData2 animates critter cages once and needs Main.rand, which the real
    # game creates earlier during startup; give it one if it is still null (does not touch tile flags).
    e("ldsfld", f_rand).e("brtrue", "have_rand")
    e("ldc.i4", 0).e("newobj", m(URand, ".ctor", msig(VOID, [I4], True))).e("stsfld", f_rand)
    il.label("have_rand")
    for name in ("Initialize_TileAndNPCData1", "Initialize_TileAndNPCData2"):
        e("ldtoken", a.tref_token(Main)).e("call", get_type)
        e("ldstr", a.ldstr(name)).e("ldc.i4", 0x28).e("callvirt", get_method)   # NonPublic | Static
        e("ldnull").e("ldnull").e("callvirt", invoke).e("pop")
    e("ldloc", L_BW).e("ldc.i4", 1).e("callvirt", wr["u8"]).e("br", "LOOP")

    il.label("SETTILE")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    e("newobj", tile_ctor).e("stloc", L_TILE)
    e("ldloc", L_TILE); read("u16"); e("stfld", t_type)
    e("ldloc", L_TILE); read("bool"); e("callvirt", t_active)
    e("ldloc", L_TILE); read("bool"); e("callvirt", t_half)
    e("ldloc", L_TILE); read("u8"); e("callvirt", t_slope)
    e("ldloc", L_TILE); read("bool"); e("callvirt", t_inactive)
    e("ldloc", L_TILE); read("i16"); e("stfld", t_fx)
    e("ldloc", L_TILE); read("i16"); e("stfld", t_fy)
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("ldloc", L_TILE).e("call", tile_set)
    e("br", "LOOP")

    il.label("CLEARTILE")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("ldnull").e("call", tile_set)
    e("br", "LOOP")

    il.label("TILECOL")
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("i32"); read("i32"); read("bool"); read("bool"); read("i32"); read("bool"); read("bool"); read("bool")
    e("call", tile_collision).e("stloc", L_V2)
    e("ldloc", L_BW).e("ldloca", L_V2).e("ldfld", v2x).e("callvirt", wr["f32"])
    e("ldloc", L_BW).e("ldloca", L_V2).e("ldfld", v2y).e("callvirt", wr["f32"])
    write_flags()
    e("br", "LOOP")

    il.label("SLOPECOL")
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("i32"); read("i32"); read("f32"); read("bool"); read("bool")
    e("call", slope_collision).e("stloc", L_V4)
    for f in v4f:
        e("ldloc", L_BW).e("ldloca", L_V4).e("ldfld", f).e("callvirt", wr["f32"])
    write_flags()
    e("br", "LOOP")

    il.label("WALKDOWN")
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("i32"); read("i32"); read("f32")
    e("call", walk).e("stloc", L_V4)
    for f in v4f:
        e("ldloc", L_BW).e("ldloca", L_V4).e("ldfld", f).e("callvirt", wr["f32"])
    write_flags()
    e("br", "LOOP")

    il.label("LIQUID")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    e("newobj", tile_ctor).e("stloc", L_TILE)
    e("ldloc", L_TILE); read("u8"); e("stfld", liquid_field)
    e("ldloc", L_TILE); read("bool"); e("callvirt", lava_set)
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("ldloc", L_TILE).e("call", tile_set)
    e("br", "LOOP")

    il.label("WATER")
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("f32"); read("f32"); e("newobj", v2_ctor)
    read("i32"); read("i32"); read("bool"); e("ldc.i4", 0); read("bool")
    e("call", water).e("stloc", L_V2)
    for field in (v2x, v2y):
        e("ldloc", L_BW).e("ldloca", L_V2).e("ldfld", field).e("callvirt", wr["f32"])
    e("br", "LOOP")

    for label, method, is_up in (("STEPUP", step_up, True), ("STEPDOWN", step_down, False)):
        il.label(label)
        read("f32"); read("f32"); e("newobj", v2_ctor).e("stloc", L_V2)
        read("f32"); read("f32"); e("newobj", v2_ctor).e("stloc", L_VEL)
        read("f32"); e("stloc", L_SPEED)
        read("f32"); e("stloc", L_GFX)
        e("ldloca", L_V2).e("ldloca", L_VEL)
        read("i32"); read("i32")
        e("ldloca", L_SPEED).e("ldloca", L_GFX)
        read("i32"); read("bool")
        if is_up: e("ldc.i4", 0)
        e("call", method)
        for local in (L_V2, L_VEL):
            for field in (v2x, v2y):
                e("ldloc", L_BW).e("ldloca", local).e("ldfld", field).e("callvirt", wr["f32"])
        for local in (L_SPEED, L_GFX):
            e("ldloc", L_BW).e("ldloc", local).e("callvirt", wr["f32"])
        e("br", "LOOP")

    il.label("BOTTOM")
    read("f32"); e("stsfld", f_bottom).e("br", "LOOP")

    il.label("SETBOOL")
    pick_array("sb")
    e("ldloc", L_ARR); read("i32"); read("bool"); e("stelem.i1")
    e("br", "LOOP")

    il.label("DUMPBOOLS")
    pick_array("db")
    e("ldloc", L_BW).e("ldloc", L_ARR).e("ldlen").e("conv.i4").e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("db_chk")
    e("ldloc", L_I).e("ldloc", L_ARR).e("ldlen").e("conv.i4").e("bge", "LOOP")
    e("ldloc", L_BW).e("ldloc", L_ARR).e("ldloc", L_I).e("ldelem.u1").e("callvirt", wr["bool"])
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "db_chk")

    il.label("INFO")
    e("ldloc", L_BW).e("ldsfld", f_maxx).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldsfld", f_maxy).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldsfld", c_eps).e("callvirt", wr["f32"])
    e("br", "LOOP")

    il.label("RESETFLAGS")
    for f in c_flags:
        e("ldc.i4", 0).e("stsfld", f)
    e("br", "LOOP")

    il.label("END")
    e("ldloc", L_BW).e("callvirt", bw_flush).e("ldloc", L_BW).e("callvirt", bw_close).e("ret")

    # Entry point: set Program.SavePath, then call Run.  They are separate methods on purpose:
    # Mono runs Terraria.Main's (beforefieldinit) type initializer when it JITs a method that
    # touches Main's statics, so the path must already be set before Run is compiled.
    boot = IL()
    boot.e("ldarg", 0).e("ldc.i4", 2).e("ldelem.ref").e("stsfld", m(Program, "SavePath", fsig(STRING)))
    boot.e("ldarg", 0).e("call", 0x06000002).e("ret")
    t_main = a.method("Main", msig(VOID, [szarray(STRING)]), boot.finish())
    t_run = a.method("Run", msig(VOID, [szarray(STRING)]), il.finish(), locals_sig, maxstack=24)
    assert (t_main, t_run) == (0x06000001, 0x06000002)
    return a.build()


if __name__ == "__main__":
    data = build()
    with open(sys.argv[1], "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (sys.argv[1], len(data)))
