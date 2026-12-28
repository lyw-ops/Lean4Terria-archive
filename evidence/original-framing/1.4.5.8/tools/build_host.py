#!/usr/bin/env python3
"""Assemble Probe.exe (v2): command-stream host that drives a real Terraria.Player
inside the game's own Mono runtime.

    Probe.exe <commands.bin> <results.bin> <scratch-save-dir>

Program.SavePath is set to <scratch-save-dir> before Terraria.Main is first touched.

Command stream (little endian, BinaryReader conventions; strings are BinaryReader strings):
   0 END
   1 INIT           Main.rand = new UnifiedRandom(0) if null; invoke
                    Main.Initialize_TileAndNPCData1/2 by reflection                 -> u8 1
   2 SETTILE        i32 x, i32 y, u16 type, bool active, bool halfBrick, u8 slope,
                    bool inActive, i16 frameX, i16 frameY       (Main.tile[x,y] = new Tile{...})
   3 TILECOLLISION  (as v1) -> f32 X, f32 Y, 8 flags
   4 SLOPECOLLISION (as v1) -> f32 X,Y,Z,W, 8 flags
   8 INFO           -> i32 maxTilesX, i32 maxTilesY, f32 Collision.Epsilon
   9 RESETFLAGS     all 8 Collision flags = false
  20 NEWPLAYER      player = new Terraria.Player()
  21 SETF           u8 target, string field, u8 kind, value     (FieldInfo.SetValue)
  22 GETF           u8 target, string field, u8 kind [, i32 index for kind 5] -> value
                    target: 0 Player (instance or static), 1 Main (static), 2 Collision (static),
                            3 player.mount (Mount instance)
                    kind:   0 bool, 1 i32, 2 f32, 3 Vector2 (2 x f32), 4 u8, 5 int[] element (GETF only), 6 f64
  30 DRY            bool fallThrough, bool ignorePlats   player.DryCollision(a, b)
  31 SLOPING        bool fallThrough, bool ignorePlats   player.SlopingCollision(a, b)
  32 SLOPEDOWN                                           player.SlopeDownMovement()
  33 SNAP           -> f32 position.X, position.Y, velocity.X, velocity.Y, bool stairFall,
                       f32 gfxOffY, f32 stepSpeed, bool sloping, i32 jump, i32 fallStart, 8 flags
  35 FILL           i32 x0, y0, x1, y1 (inclusive)       Main.tile[x,y] = new Tile() for the box
  40 DEFSNAP        u8 n, then n x (u8 target, string field, u8 kind)   define the snapshot field list
  41 SNAPX          -> the n values, in order (kinds 0..4 only)
  42 CALL0          string name      typeof(Player).GetMethod(name).Invoke(player, null)
  43 CALLI          string name, i32 arg                 ... .Invoke(player, new object[]{arg})
  44 REGISTER       i32 index        Main.player[index] = player; player.whoAmI = index
  45 CALLSTATIC     string assemblyQualifiedType, string method
                    Type.GetType(type, true).GetMethod(method, any static).Invoke(null, null)
  46 NEWMAIN        Main.instance = new Terraria.Main()      (what Program.RunGame does first)
  47 CALLMAIN       string method    typeof(Main).GetMethod(method, any).Invoke(Main.instance, null)
  48 SETWORLD       string path      Main.ActiveWorldFileData = WorldFile.GetAllMetadata(path, false)
  49 SPAWN          i32 context      player.Spawn((PlayerSpawnContext)context)
  50 DUMPTILES      i32 x0, y0, x1, y1 (inclusive), column-major -> per cell 12 bytes:
                    u16 type, u8 flags (1 active, 2 halfBrick, 4 inActive, 128 cell is null), u8 slope,
                    u8 liquid, u8 liquidType, i16 frameX, i16 frameY, u16 wall
  51 DUMPARR        string assemblyQualifiedType, string field, u8 kind (0 bool[], 1 int[])
                    -> i32 length, then the elements (u8 or i32)
  38 TICKVEL        f32 vx, f32 addY, f32 capY           HOST arithmetic, not game code:
                    velocity.X = vx; velocity.Y += addY; if (velocity.Y > capY) velocity.Y = capY
Flags order: up, down, stair, stairFall, honey, shimmer, sloping, landMine.

usage: build_host.py <out/Probe.exe>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ilasm_mini import *  # noqa: F401,F403

FLAGS = ["up", "down", "stair", "stairFall", "honey", "shimmer", "sloping", "landMine"]
T_RUN, T_FIELDOF, T_TARGETOF, T_WRITEVAL = 0x06000002, 0x06000003, 0x06000004, 0x06000005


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
    FieldInfo, BindingFlags = T(ms, "System.Reflection", "FieldInfo"), T(ms, "System.Reflection", "BindingFlags")
    SysBool, SysInt, SysSingle, SysByte = (T(ms, "System", n) for n in ("Boolean", "Int32", "Single", "Byte"))
    SysString, SysException = T(ms, "System", "String"), T(ms, "System", "Exception")
    SysObject = T(ms, "System", "Object")
    SysDouble = T(ms, "System", "Double")
    Main, Tile, Collision = T(ter, "Terraria", "Main"), T(ter, "Terraria", "Tile"), T(ter, "Terraria", "Collision")
    Program, Player, Entity, Mount = (T(ter, "Terraria", n) for n in ("Program", "Player", "Entity", "Mount"))
    URand = T(ter, "Terraria.Utilities", "UnifiedRandom")
    WorldFile, WorldFileData = T(ter, "Terraria.IO", "WorldFile"), T(ter, "Terraria.IO", "WorldFileData")
    SpawnCtx = T(ter, "Terraria", "PlayerSpawnContext")
    V2, V4 = T(fna, "Microsoft.Xna.Framework", "Vector2"), T(fna, "Microsoft.Xna.Framework", "Vector4")

    tile_arr = b"\x14" + a.cls(Tile) + b"\x02\x00\x02\x00\x00"
    tile_arr_spec = a.typespec(tile_arr)
    int_arr_spec_tok = 0x1B000000 | a.typespec(szarray(I4))
    bool_arr = szarray(BOOL)

    m = a.member
    open_read = m(File, "OpenRead", msig(a.cls(FileStream), [STRING]))
    create = m(File, "Create", msig(a.cls(FileStream), [STRING]))
    br_ctor = m(BR, ".ctor", msig(VOID, [a.cls(Stream)], True))
    bw_ctor = m(BW, ".ctor", msig(VOID, [a.cls(Stream)], True))
    rd = {k: m(BR, n, msig(t, [], True)) for k, n, t in [
        ("u8", "ReadByte", U1), ("bool", "ReadBoolean", BOOL), ("i16", "ReadInt16", I2),
        ("u16", "ReadUInt16", U2), ("i32", "ReadInt32", I4), ("f32", "ReadSingle", R4),
        ("str", "ReadString", STRING), ("f64", "ReadDouble", R8)]}
    wr = {k: m(BW, "Write", msig(VOID, [t], True)) for k, t in [
        ("u8", U1), ("bool", BOOL), ("i32", I4), ("f32", R4), ("f64", R8), ("u16", U2), ("i16", I2)]}
    bw_flush = m(BW, "Flush", msig(VOID, [], True))
    bw_close = m(BW, "Close", msig(VOID, [], True))
    get_type = m(Type, "GetTypeFromHandle", msig(a.cls(Type), [a.vt(RTH)]))
    get_method = m(Type, "GetMethod", msig(a.cls(MethodInfo), [STRING, a.vt(BindingFlags)], True))
    get_field = m(Type, "GetField", msig(a.cls(FieldInfo), [STRING, a.vt(BindingFlags)], True))
    invoke = m(MethodBase, "Invoke", msig(OBJECT, [OBJECT, szarray(OBJECT)], True))
    fi_set = m(FieldInfo, "SetValue", msig(VOID, [OBJECT, OBJECT], True))
    fi_get = m(FieldInfo, "GetValue", msig(OBJECT, [OBJECT], True))
    concat = m(SysString, "Concat", msig(STRING, [STRING, STRING]))
    exc_ctor = m(SysException, ".ctor", msig(VOID, [STRING], True))

    f_tile = m(Main, "tile", fsig(tile_arr))
    f_rand = m(Main, "rand", fsig(a.cls(URand)))
    f_maxx, f_maxy = m(Main, "maxTilesX", fsig(I4)), m(Main, "maxTilesY", fsig(I4))
    tile_set = m(tile_arr_spec, "Set", msig(VOID, [I4, I4, a.cls(Tile)], True), spec=True)
    tile_ctor = m(Tile, ".ctor", msig(VOID, [], True))
    tile_get = m(tile_arr_spec, "Get", msig(a.cls(Tile), [I4, I4], True), spec=True)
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
    c_flags = [m(Collision, n, fsig(BOOL)) for n in FLAGS]
    c_eps = m(Collision, "Epsilon", fsig(R4))

    p_ctor = m(Player, ".ctor", msig(VOID, [], True))
    p_dry = m(Player, "DryCollision", msig(VOID, [BOOL, BOOL], True))
    p_sloping = m(Player, "SlopingCollision", msig(VOID, [BOOL, BOOL], True))
    p_slopedown = m(Player, "SlopeDownMovement", msig(VOID, [], True))
    e_pos, e_vel = m(Entity, "position", fsig(v2)), m(Entity, "velocity", fsig(v2))
    p_stairfall, p_slopingf = m(Player, "stairFall", fsig(BOOL)), m(Player, "sloping", fsig(BOOL))
    p_gfx, p_step = m(Player, "gfxOffY", fsig(R4)), m(Player, "stepSpeed", fsig(R4))
    p_jump, p_fallstart = m(Player, "jump", fsig(I4)), m(Player, "fallStart", fsig(I4))
    p_mount = m(Player, "mount", fsig(a.cls(Mount)))
    f_players = m(Main, "player", fsig(szarray(a.cls(Player))))
    f_instance = m(Main, "instance", fsig(a.cls(Main)))
    e_whoami = m(Entity, "whoAmI", fsig(I4))

    (L_BR, L_BW, L_OP, L_TILE, L_V2, L_V4, L_ARR, L_I, L_X, L_Y, L_P, L_FI, L_VAL, L_KIND,
     L_X1, L_Y1, L_F, L_FIS, L_TG, L_KD, L_N, L_IARR) = range(22)
    locals_sig = lsig([a.cls(BR), a.cls(BW), I4, a.cls(Tile), v2, v4, bool_arr, I4, I4, I4,
                       a.cls(Player), a.cls(FieldInfo), OBJECT, I4, I4, I4, R4,
                       szarray(a.cls(FieldInfo)), szarray(U1), szarray(U1), I4, szarray(I4)])

    il = IL()
    e = il.e

    def read(kind):
        e("ldloc", L_BR).e("callvirt", rd[kind])

    def write_flags():
        for f in c_flags:
            e("ldloc", L_BW).e("ldsfld", f).e("callvirt", wr["bool"])

    e("ldarg", 0).e("ldc.i4", 0).e("ldelem.ref").e("call", open_read).e("newobj", br_ctor).e("stloc", L_BR)
    e("ldarg", 0).e("ldc.i4", 1).e("ldelem.ref").e("call", create).e("newobj", bw_ctor).e("stloc", L_BW)

    il.label("LOOP")
    read("u8")
    e("stloc", L_OP).e("ldloc", L_OP)
    table = ["END"] * 66
    for code, lab in [(1, "INIT"), (2, "SETTILE"), (3, "TILECOL"), (4, "SLOPECOL"), (8, "INFO"),
                      (9, "RESETFLAGS"), (20, "NEWPLAYER"), (21, "SETF"), (22, "GETF"), (30, "DRY"),
                      (31, "SLOPING"), (32, "SLOPEDOWN"), (33, "SNAP"), (35, "FILL"), (38, "TICKVEL"),
                      (40, "DEFSNAP"), (41, "SNAPX"), (42, "CALL0"), (43, "CALLI"), (44, "REGISTER"),
                      (45, "CALLSTATIC"), (46, "NEWMAIN"), (47, "CALLMAIN"),
                      (48, "SETWORLD"), (49, "SPAWN"), (50, "DUMPTILES"), (51, "DUMPARR"), (52, "PICKDAMAGE"), (53, "PICK"),
                      (54, "PICKCACHE"), (55, "PRUNEPICK"), (56, "CANKILL"), (57, "DUMPITEMS"), (58, "GIVEITEM"), (59, "INRANGE"), (60, "ITEMSTATS"), (61, "SETVIEW"), (62, "FRAME"), (63, "READFRAME"),
                      (64, "SETFRAMEVAR"), (65, "WALLFRAME")]:
        table[code] = lab
    e("switch", table)
    e("br", "END")

    il.label("INIT")
    e("ldsfld", f_rand).e("brtrue", "have_rand")
    e("ldc.i4", 0).e("newobj", m(URand, ".ctor", msig(VOID, [I4], True))).e("stsfld", f_rand)
    il.label("have_rand")
    for name in ("Initialize_TileAndNPCData1", "Initialize_TileAndNPCData2"):
        e("ldtoken", a.tref_token(Main)).e("call", get_type)
        e("ldstr", a.ldstr(name)).e("ldc.i4", 0x28).e("callvirt", get_method)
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

    il.label("FILL")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_I)                  # y0
    read("i32"); e("stloc", L_X1)
    read("i32"); e("stloc", L_Y1)
    il.label("fill_x")
    e("ldloc", L_X).e("ldloc", L_X1).e("bgt", "LOOP")
    e("ldloc", L_I).e("stloc", L_Y)
    il.label("fill_y")
    e("ldloc", L_Y).e("ldloc", L_Y1).e("bgt", "fill_nx")
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("newobj", tile_ctor).e("call", tile_set)
    e("ldloc", L_Y).e("ldc.i4", 1).e("add").e("stloc", L_Y).e("br", "fill_y")
    il.label("fill_nx")
    e("ldloc", L_X).e("ldc.i4", 1).e("add").e("stloc", L_X).e("br", "fill_x")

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

    il.label("INFO")
    e("ldloc", L_BW).e("ldsfld", f_maxx).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldsfld", f_maxy).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldsfld", c_eps).e("callvirt", wr["f32"])
    e("br", "LOOP")

    il.label("RESETFLAGS")
    for f in c_flags:
        e("ldc.i4", 0).e("stsfld", f)
    e("br", "LOOP")

    il.label("NEWPLAYER")
    e("newobj", p_ctor).e("stloc", L_P).e("br", "LOOP")

    def resolve_field():                           # u8 target, string name -> L_X (target), L_FI
        read("u8"); e("stloc", L_X)
        e("ldloc", L_X); read("str"); e("call", T_FIELDOF).e("stloc", L_FI)
        read("u8"); e("stloc", L_KIND)

    il.label("SETF")
    resolve_field()
    e("ldloc", L_KIND).e("switch", ["sk0", "sk1", "sk2", "sk3", "sk4", "END", "sk6"]).e("br", "END")
    il.label("sk6"); read("f64"); e("box", a.tref_token(SysDouble)).e("stloc", L_VAL).e("br", "sk_set")
    il.label("sk0"); read("bool"); e("box", a.tref_token(SysBool)).e("stloc", L_VAL).e("br", "sk_set")
    il.label("sk1"); read("i32"); e("box", a.tref_token(SysInt)).e("stloc", L_VAL).e("br", "sk_set")
    il.label("sk2"); read("f32"); e("box", a.tref_token(SysSingle)).e("stloc", L_VAL).e("br", "sk_set")
    il.label("sk3"); read("f32"); read("f32"); e("newobj", v2_ctor).e("box", a.tref_token(V2)).e("stloc", L_VAL).e("br", "sk_set")
    il.label("sk4"); read("u8"); e("box", a.tref_token(SysByte)).e("stloc", L_VAL)
    il.label("sk_set")
    e("ldloc", L_FI).e("ldloc", L_X).e("ldloc", L_P).e("call", T_TARGETOF).e("ldloc", L_VAL).e("callvirt", fi_set)
    e("br", "LOOP")

    il.label("GETF")
    resolve_field()
    e("ldloc", L_FI).e("ldloc", L_X).e("ldloc", L_P).e("call", T_TARGETOF).e("callvirt", fi_get).e("stloc", L_VAL)
    e("ldloc", L_KIND).e("switch", ["gk0", "gk1", "gk2", "gk3", "gk4", "gk5", "gk6"]).e("br", "END")
    il.label("gk6"); e("ldloc", L_BW).e("ldloc", L_VAL).e("unbox.any", a.tref_token(SysDouble)).e("callvirt", wr["f64"]).e("br", "LOOP")
    il.label("gk0"); e("ldloc", L_BW).e("ldloc", L_VAL).e("unbox.any", a.tref_token(SysBool)).e("callvirt", wr["bool"]).e("br", "LOOP")
    il.label("gk1"); e("ldloc", L_BW).e("ldloc", L_VAL).e("unbox.any", a.tref_token(SysInt)).e("callvirt", wr["i32"]).e("br", "LOOP")
    il.label("gk2"); e("ldloc", L_BW).e("ldloc", L_VAL).e("unbox.any", a.tref_token(SysSingle)).e("callvirt", wr["f32"]).e("br", "LOOP")
    il.label("gk3"); e("ldloc", L_VAL).e("unbox.any", a.tref_token(V2)).e("stloc", L_V2)
    e("ldloc", L_BW).e("ldloca", L_V2).e("ldfld", v2x).e("callvirt", wr["f32"])
    e("ldloc", L_BW).e("ldloca", L_V2).e("ldfld", v2y).e("callvirt", wr["f32"]).e("br", "LOOP")
    il.label("gk4"); e("ldloc", L_BW).e("ldloc", L_VAL).e("unbox.any", a.tref_token(SysByte)).e("callvirt", wr["u8"]).e("br", "LOOP")
    il.label("gk5"); e("ldloc", L_BW).e("ldloc", L_VAL).e("castclass", int_arr_spec_tok); read("i32")
    e("ldelem.i4").e("callvirt", wr["i32"]).e("br", "LOOP")

    il.label("DRY")
    e("ldloc", L_P); read("bool"); read("bool"); e("callvirt", p_dry).e("br", "LOOP")
    il.label("SLOPING")
    e("ldloc", L_P); read("bool"); read("bool"); e("callvirt", p_sloping).e("br", "LOOP")
    il.label("SLOPEDOWN")
    e("ldloc", L_P).e("callvirt", p_slopedown).e("br", "LOOP")

    il.label("SNAP")
    for fld, sub in ((e_pos, v2x), (e_pos, v2y), (e_vel, v2x), (e_vel, v2y)):
        e("ldloc", L_BW).e("ldloc", L_P).e("ldflda", fld).e("ldfld", sub).e("callvirt", wr["f32"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_stairfall).e("callvirt", wr["bool"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_gfx).e("callvirt", wr["f32"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_step).e("callvirt", wr["f32"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_slopingf).e("callvirt", wr["bool"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_jump).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_fallstart).e("callvirt", wr["i32"])
    write_flags()
    e("br", "LOOP")

    il.label("DEFSNAP")
    read("u8"); e("stloc", L_N)
    e("ldloc", L_N).e("newarr", a.tref_token(FieldInfo)).e("stloc", L_FIS)
    e("ldloc", L_N).e("newarr", a.tref_token(SysByte)).e("stloc", L_TG)
    e("ldloc", L_N).e("newarr", a.tref_token(SysByte)).e("stloc", L_KD)
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("ds_loop")
    e("ldloc", L_I).e("ldloc", L_N).e("bge", "LOOP")
    read("u8"); e("stloc", L_X)
    e("ldloc", L_TG).e("ldloc", L_I).e("ldloc", L_X).e("stelem.i1")
    e("ldloc", L_FIS).e("ldloc", L_I).e("ldloc", L_X); read("str"); e("call", T_FIELDOF).e("stelem.ref")
    e("ldloc", L_KD).e("ldloc", L_I); read("u8"); e("stelem.i1")
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "ds_loop")

    il.label("SNAPX")
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("sx_loop")
    e("ldloc", L_I).e("ldloc", L_N).e("bge", "LOOP")
    e("ldloc", L_BW)
    e("ldloc", L_FIS).e("ldloc", L_I).e("ldelem.ref")
    e("ldloc", L_TG).e("ldloc", L_I).e("ldelem.u1").e("ldloc", L_P).e("call", T_TARGETOF).e("callvirt", fi_get)
    e("ldloc", L_KD).e("ldloc", L_I).e("ldelem.u1").e("call", T_WRITEVAL)
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "sx_loop")

    il.label("CALL0")
    e("ldtoken", a.tref_token(Player)).e("call", get_type); read("str")
    e("ldc.i4", 0x34).e("callvirt", get_method).e("ldloc", L_P).e("ldnull").e("callvirt", invoke).e("pop").e("br", "LOOP")

    il.label("CALLI")
    e("ldtoken", a.tref_token(Player)).e("call", get_type); read("str")
    e("ldc.i4", 0x34).e("callvirt", get_method).e("ldloc", L_P)
    e("ldc.i4", 1).e("newarr", a.tref_token(SysObject)).e("dup").e("ldc.i4", 0); read("i32")
    e("box", a.tref_token(SysInt)).e("stelem.ref").e("callvirt", invoke).e("pop").e("br", "LOOP")

    il.label("CALLSTATIC")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x38).e("callvirt", get_method).e("ldnull").e("ldnull").e("callvirt", invoke).e("pop").e("br", "LOOP")

    il.label("NEWMAIN")
    e("newobj", m(Main, ".ctor", msig(VOID, [], True))).e("stsfld", f_instance).e("br", "LOOP")

    il.label("CALLMAIN")
    e("ldtoken", a.tref_token(Main)).e("call", get_type); read("str")
    e("ldc.i4", 0x3C).e("callvirt", get_method).e("ldsfld", f_instance).e("ldnull").e("callvirt", invoke).e("pop").e("br", "LOOP")

    il.label("SETWORLD")
    read("str"); e("ldc.i4", 0).e("call", m(WorldFile, "GetAllMetadata", msig(a.cls(WorldFileData), [STRING, BOOL])))
    e("stsfld", m(Main, "ActiveWorldFileData", fsig(a.cls(WorldFileData)))).e("br", "LOOP")

    il.label("SPAWN")
    e("ldloc", L_P); read("i32")
    e("callvirt", m(Player, "Spawn", msig(VOID, [a.vt(SpawnCtx)], True))).e("br", "LOOP")

    il.label("DUMPTILES")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_I)
    read("i32"); e("stloc", L_X1)
    read("i32"); e("stloc", L_Y1)
    il.label("dt_x")
    e("ldloc", L_X).e("ldloc", L_X1).e("bgt", "LOOP")
    e("ldloc", L_I).e("stloc", L_Y)
    il.label("dt_y")
    e("ldloc", L_Y).e("ldloc", L_Y1).e("bgt", "dt_nx")
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("call", tile_get).e("stloc", L_TILE)
    e("ldloc", L_TILE).e("brtrue", "dt_have")
    e("ldloc", L_BW).e("ldc.i4", 0).e("callvirt", wr["u16"]).e("ldloc", L_BW).e("ldc.i4", 128).e("callvirt", wr["u8"])
    for _ in range(3):
        e("ldloc", L_BW).e("ldc.i4", 0).e("callvirt", wr["u8"])
    for _ in range(3):
        e("ldloc", L_BW).e("ldc.i4", 0).e("callvirt", wr["u16"])
    e("br", "dt_next")
    il.label("dt_have")
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", t_type).e("callvirt", wr["u16"])
    e("ldloc", L_BW)
    e("ldloc", L_TILE).e("callvirt", m(Tile, "active", msig(BOOL, [], True)))
    e("ldloc", L_TILE).e("callvirt", m(Tile, "halfBrick", msig(BOOL, [], True))).e("ldc.i4", 1).e("shl").e("or")
    e("ldloc", L_TILE).e("callvirt", m(Tile, "inActive", msig(BOOL, [], True))).e("ldc.i4", 2).e("shl").e("or")
    e("conv.u1").e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", m(Tile, "slope", msig(U1, [], True))).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", m(Tile, "liquid", fsig(U1))).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", m(Tile, "liquidType", msig(U1, [], True))).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", t_fx).e("callvirt", wr["i16"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", t_fy).e("callvirt", wr["i16"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", m(Tile, "wall", fsig(U2))).e("callvirt", wr["u16"])
    il.label("dt_next")
    e("ldloc", L_Y).e("ldc.i4", 1).e("add").e("stloc", L_Y).e("br", "dt_y")
    il.label("dt_nx")
    e("ldloc", L_X).e("ldc.i4", 1).e("add").e("stloc", L_X).e("br", "dt_x")

    il.label("DUMPARR")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x38).e("callvirt", get_field).e("ldnull").e("callvirt", fi_get).e("stloc", L_VAL)
    read("u8"); e("brtrue", "da_int")
    e("ldloc", L_VAL).e("castclass", 0x1B000000 | a.typespec(bool_arr)).e("stloc", L_ARR)
    e("ldloc", L_BW).e("ldloc", L_ARR).e("ldlen").e("conv.i4").e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("da_b")
    e("ldloc", L_I).e("ldloc", L_ARR).e("ldlen").e("conv.i4").e("bge", "LOOP")
    e("ldloc", L_BW).e("ldloc", L_ARR).e("ldloc", L_I).e("ldelem.u1").e("callvirt", wr["u8"])
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "da_b")
    il.label("da_int")
    e("ldloc", L_VAL).e("castclass", int_arr_spec_tok).e("stloc", L_IARR)
    e("ldloc", L_BW).e("ldloc", L_IARR).e("ldlen").e("conv.i4").e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("da_i")
    e("ldloc", L_I).e("ldloc", L_IARR).e("ldlen").e("conv.i4").e("bge", "LOOP")
    e("ldloc", L_BW).e("ldloc", L_IARR).e("ldloc", L_I).e("ldelem.i4").e("callvirt", wr["i32"])
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "da_i")

    il.label("REGISTER")
    read("i32"); e("stloc", L_X)
    e("ldsfld", f_players).e("ldloc", L_X).e("ldloc", L_P).e("stelem.ref")
    e("ldloc", L_P).e("ldloc", L_X).e("stfld", e_whoami).e("br", "LOOP")

    # Original mining methods. All mutation stays inside the probe process.
    HitTile = T(ter, "Terraria", "HitTile")
    WorldGen = T(ter, "Terraria", "WorldGen")
    hit_tile = m(Player, "hitTile", fsig(a.cls(HitTile)))
    hit_object = m(HitTile, "HitObject", msig(I4, [I4, I4, I4], True))
    hit_damage = m(HitTile, "AddDamage", msig(I4, [I4, I4, BOOL], True))
    hit_prune = m(HitTile, "Prune", msig(VOID, [], True))
    pick = m(Player, "PickTile", msig(VOID, [I4, I4, I4, I4], True))
    can_kill = m(WorldGen, "CanKillTile", msig(BOOL, [I4, I4]))

    il.label("PICKDAMAGE")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    read("i32"); e("stloc", L_X1)
    e("ldloc", L_BW)
    e("ldtoken", a.tref_token(Player)).e("call", get_type)
    e("ldstr", a.ldstr("GetPickaxeDamage")).e("ldc.i4", 0x34).e("callvirt", get_method)
    e("ldloc", L_P).e("ldc.i4", 5).e("newarr", a.tref_token(SysObject))
    for i, value in enumerate((L_X, L_Y, L_X1, None)):
        e("dup").e("ldc.i4", i)
        if value is None:
            e("ldc.i4", 0)
        else:
            e("ldloc", value)
        e("box", a.tref_token(SysInt)).e("stelem.ref")
    e("dup").e("ldc.i4", 4)
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("call", tile_get).e("stelem.ref")
    e("callvirt", invoke).e("unbox.any", a.tref_token(SysInt)).e("callvirt", wr["i32"]).e("br", "LOOP")

    il.label("PICK")
    e("ldloc", L_P)
    for _ in range(4):
        read("i32")
    e("callvirt", pick).e("br", "LOOP")

    il.label("PICKCACHE")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", hit_tile).e("dup")
    e("ldloc", L_X).e("ldloc", L_Y).e("ldc.i4", 1).e("callvirt", hit_object)
    e("ldc.i4", 0).e("ldc.i4", 0).e("callvirt", hit_damage)
    e("callvirt", wr["i32"]).e("br", "LOOP")

    il.label("PRUNEPICK")
    e("ldloc", L_P).e("ldfld", hit_tile).e("callvirt", hit_prune).e("br", "LOOP")

    il.label("CANKILL")
    e("ldloc", L_BW)
    read("i32"); read("i32")
    e("call", can_kill).e("callvirt", wr["bool"]).e("br", "LOOP")

    WorldItem = T(ter, "Terraria", "WorldItem")
    f_items = m(Main, "item", fsig(szarray(a.cls(WorldItem))))
    f_item_active = m(WorldItem, "get_active", msig(BOOL, [], True))
    f_item_type = m(WorldItem, "get_type", msig(I4, [], True))
    f_item_stack = m(WorldItem, "get_stack", msig(I4, [], True))
    il.label("DUMPITEMS")
    e("ldloc", L_BW).e("ldsfld", f_items).e("ldlen").e("conv.i4").e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("di_loop")
    e("ldloc", L_I).e("ldsfld", f_items).e("ldlen").e("conv.i4").e("bge", "LOOP")
    e("ldsfld", f_items).e("ldloc", L_I).e("ldelem.ref").e("callvirt", f_item_active).e("brfalse", "di_empty")
    for field in (f_item_type, f_item_stack):
        e("ldloc", L_BW).e("ldsfld", f_items).e("ldloc", L_I).e("ldelem.ref").e("callvirt", field).e("callvirt", wr["i32"])
    e("br", "di_next")
    il.label("di_empty")
    for _ in range(2):
        e("ldloc", L_BW).e("ldc.i4", 0).e("callvirt", wr["i32"])
    il.label("di_next")
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "di_loop")

    Item = T(ter, "Terraria", "Item")
    ItemVariant = T(ter, "Terraria.GameContent.Items", "ItemVariant")
    inventory = m(Player, "inventory", fsig(szarray(a.cls(Item))))
    item_ctor = m(Item, ".ctor", msig(VOID, [I4, a.cls(ItemVariant)], True))

    def inventory_first():
        e("ldloc", L_P).e("ldfld", inventory).e("ldc.i4", 0).e("ldelem.ref")

    il.label("GIVEITEM")
    e("ldloc", L_P).e("ldfld", inventory).e("ldc.i4", 0)
    read("i32"); e("ldnull").e("newobj", item_ctor).e("stelem.ref").e("br", "LOOP")

    il.label("INRANGE")
    e("ldloc", L_BW)
    e("ldtoken", a.tref_token(Player)).e("call", get_type)
    e("ldstr", a.ldstr("IsTargetTileInItemRange")).e("ldc.i4", 0x34).e("callvirt", get_method)
    e("ldloc", L_P).e("ldc.i4", 1).e("newarr", a.tref_token(SysObject))
    e("dup").e("ldc.i4", 0)
    inventory_first()
    e("stelem.ref").e("callvirt", invoke).e("unbox.any", a.tref_token(SysBool)).e("callvirt", wr["bool"]).e("br", "LOOP")

    il.label("ITEMSTATS")
    for field in ("type", "pick", "tileBoost", "useTime", "useAnimation"):
        e("ldloc", L_BW)
        inventory_first()
        e("ldfld", m(Item, field, fsig(I4))).e("callvirt", wr["i32"])
    e("br", "LOOP")

    SpriteViewMatrix = T(ter, "Terraria.Graphics", "SpriteViewMatrix")
    GraphicsDevice = T(fna, "Microsoft.Xna.Framework.Graphics", "GraphicsDevice")
    Viewport = T(fna, "Microsoft.Xna.Framework.Graphics", "Viewport")
    viewport_ctor = m(Viewport, ".ctor", msig(VOID, [I4, I4, I4, I4], True))
    view_ctor = m(SpriteViewMatrix, ".ctor", msig(VOID, [a.cls(GraphicsDevice)], True))
    set_viewport = m(SpriteViewMatrix, "SetViewportOverride", msig(VOID, [a.vt(Viewport)], True))
    game_view = m(Main, "GameViewMatrix", fsig(a.cls(SpriteViewMatrix)))

    il.label("SETVIEW")
    e("ldnull").e("newobj", view_ctor).e("dup")
    e("ldc.i4", 0).e("ldc.i4", 0)
    read("i32"); read("i32")
    e("newobj", viewport_ctor).e("callvirt", set_viewport).e("stsfld", game_view).e("br", "LOOP")

    Framing = T(ter, "Terraria", "Framing")
    tile_frame = m(WorldGen, "TileFrameCosmetic", msig(VOID, [I4, I4, a.cls(Tile), BOOL]))
    wall_frame = m(Framing, "WallFrame", msig(VOID, [I4, I4, BOOL]))
    wall_x = m(Tile, "wallFrameX", msig(I4, [], True))
    wall_y = m(Tile, "wallFrameY", msig(I4, [], True))
    frame_number = m(Tile, "frameNumber", msig(VOID, [U1], True))

    def frame_tile_args():
        e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("call", tile_get)

    il.label("FRAME")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    e("ldloc", L_X).e("ldloc", L_Y)
    frame_tile_args()
    e("ldc.i4", 0).e("call", tile_frame).e("br", "LOOP")

    il.label("WALLFRAME")
    read("i32"); read("i32")
    e("ldc.i4", 0).e("call", wall_frame).e("br", "LOOP")

    il.label("SETFRAMEVAR")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    frame_tile_args()
    read("i32"); e("conv.u1").e("callvirt", frame_number).e("br", "LOOP")

    il.label("READFRAME")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_Y)
    frame_tile_args()
    e("stloc", L_TILE)
    for name in ("frameX", "frameY"):
        e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", m(Tile, name, fsig(I2))).e("callvirt", wr["i32"])
    for method in (wall_x, wall_y):
        e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", method).e("callvirt", wr["i32"])
    e("br", "LOOP")

    il.label("TICKVEL")                            # host arithmetic on the player's velocity
    e("ldloc", L_P).e("ldflda", e_vel); read("f32"); e("stfld", v2x)
    e("ldloc", L_P).e("ldflda", e_vel).e("ldloc", L_P).e("ldflda", e_vel).e("ldfld", v2y); read("f32")
    e("add").e("stfld", v2y)
    read("f32"); e("stloc", L_F)
    e("ldloc", L_P).e("ldflda", e_vel).e("ldfld", v2y).e("ldloc", L_F).e("ble", "LOOP")
    e("ldloc", L_P).e("ldflda", e_vel).e("ldloc", L_F).e("stfld", v2y)
    e("br", "LOOP")

    il.label("END")
    e("ldloc", L_BW).e("callvirt", bw_flush).e("ldloc", L_BW).e("callvirt", bw_close).e("ret")

    # Entry point: set Program.SavePath first, then call Run (separate method so that Mono
    # does not run Terraria.Main's type initializer before the path is set).
    boot = IL()
    boot.e("ldarg", 0).e("ldc.i4", 2).e("ldelem.ref").e("stsfld", m(Program, "SavePath", fsig(STRING)))
    boot.e("ldarg", 0).e("call", T_RUN).e("ret")
    t_main = a.method("Main", msig(VOID, [szarray(STRING)]), boot.finish())
    t_run = a.method("Run", msig(VOID, [szarray(STRING)]), il.finish(), locals_sig, maxstack=24)

    # static FieldInfo FieldOf(int target, string name)
    fo = IL()
    fo.e("ldarg", 0).e("switch", ["t0", "t1", "t2", "t3"]).e("br", "t0")
    for lab, typ in (("t0", Player), ("t1", Main), ("t2", Collision), ("t3", Mount)):
        fo.label(lab)
        fo.e("ldtoken", a.tref_token(typ)).e("br", "got")
    fo.label("got")
    fo.e("call", get_type).e("ldarg", 1).e("ldc.i4", 0x3C).e("callvirt", get_field)   # Instance|Static|Public|NonPublic
    fo.e("dup").e("brtrue", "ok").e("pop")
    fo.e("ldstr", a.ldstr("field not found: ")).e("ldarg", 1).e("call", concat).e("newobj", exc_ctor).e("throw")
    fo.label("ok")
    fo.e("ret")
    t_fo = a.method("FieldOf", msig(a.cls(FieldInfo), [I4, STRING]), fo.finish())

    # static object TargetOf(int target, Player p)
    to = IL()
    to.e("ldarg", 0).e("brfalse", "p").e("ldarg", 0).e("ldc.i4", 3).e("beq", "mount").e("ldnull").e("ret")
    to.label("p"); to.e("ldarg", 1).e("ret")
    to.label("mount"); to.e("ldarg", 1).e("ldfld", p_mount).e("ret")
    t_to = a.method("TargetOf", msig(OBJECT, [I4, a.cls(Player)]), to.finish())
    # static void WriteVal(BinaryWriter bw, object val, int kind)
    wv = IL()
    wv.e("ldarg", 2).e("switch", ["k0", "k1", "k2", "k3", "k4", "k1", "k6"]).e("br", "k1")
    wv.label("k6"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysDouble)).e("callvirt", wr["f64"]).e("ret")
    wv.label("k0"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysBool)).e("callvirt", wr["bool"]).e("ret")
    wv.label("k1"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysInt)).e("callvirt", wr["i32"]).e("ret")
    wv.label("k2"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysSingle)).e("callvirt", wr["f32"]).e("ret")
    wv.label("k3"); wv.e("ldarg", 1).e("unbox.any", a.tref_token(V2)).e("stloc", 0)
    wv.e("ldarg", 0).e("ldloca", 0).e("ldfld", v2x).e("callvirt", wr["f32"])
    wv.e("ldarg", 0).e("ldloca", 0).e("ldfld", v2y).e("callvirt", wr["f32"]).e("ret")
    wv.label("k4"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysByte)).e("callvirt", wr["u8"]).e("ret")
    t_wv = a.method("WriteVal", msig(VOID, [a.cls(BW), OBJECT, I4]), wv.finish(), lsig([v2]))
    assert (t_main, t_run, t_fo, t_to, t_wv) == (0x06000001, T_RUN, T_FIELDOF, T_TARGETOF, T_WRITEVAL)
    return a.build()


if __name__ == "__main__":
    data = build()
    with open(sys.argv[1], "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (sys.argv[1], len(data)))
