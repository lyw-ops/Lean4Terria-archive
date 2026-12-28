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
T_RUN, T_FIELDOF, T_TARGETOF, T_WRITEVAL, T_FINDM = 0x06000002, 0x06000003, 0x06000004, 0x06000005, 0x06000006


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
    Item, HitTile = T(ter, "Terraria", "Item"), T(ter, "Terraria", "HitTile")
    SVM0 = T(ter, "Terraria.Graphics", "SpriteViewMatrix")
    WorldItem0 = T(ter, "Terraria", "WorldItem")
    MemberInfo, ParameterInfo = T(ms, "System.Reflection", "MemberInfo"), T(ms, "System.Reflection", "ParameterInfo")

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
        ("u8", U1), ("bool", BOOL), ("i32", I4), ("f32", R4), ("f64", R8), ("u16", U2), ("i16", I2), ("str", STRING)]}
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
    item_arr = szarray(a.cls(Item))
    p_inv = m(Player, "inventory", fsig(item_arr))
    p_hit = m(Player, "hitTile", fsig(a.cls(HitTile)))
    WorldItem = T(ter, "Terraria", "WorldItem")
    witem_arr = szarray(a.cls(WorldItem))
    f_items = m(Main, "item", fsig(witem_arr))
    wi_active = m(WorldItem, "get_active", msig(BOOL, [], True))
    wi_type = m(WorldItem, "get_type", msig(I4, [], True))
    wi_stack = m(WorldItem, "get_stack", msig(I4, [], True))
    wi_air = m(WorldItem, "TurnToAir", msig(VOID, [], True))
    i_type, i_stack = m(Item, "type", fsig(I4)), m(Item, "stack", fsig(I4))
    e_active = m(Entity, "active", fsig(BOOL))
    get_methods = m(Type, "GetMethods", msig(szarray(a.cls(MethodInfo)), [a.vt(BindingFlags)], True))
    mi_name = m(MemberInfo, "get_Name", msig(STRING, [], True))
    mb_params = m(MethodBase, "GetParameters", msig(szarray(a.cls(ParameterInfo)), [], True))
    str_eq = m(SysString, "op_Equality", msig(BOOL, [STRING, STRING]))
    obj_gettype = m(SysObject, "GetType", msig(a.cls(Type), [], True))

    (L_BR, L_BW, L_OP, L_TILE, L_V2, L_V4, L_ARR, L_I, L_X, L_Y, L_P, L_FI, L_VAL, L_KIND,
     L_X1, L_Y1, L_F, L_FIS, L_TG, L_KD, L_N, L_IARR,
     L_TYPE, L_NAME, L_ARGS, L_AK, L_MI, L_J, L_ITEMS, L_ITEM, L_OBJ, L_NA, L_REG) = range(33)
    locals_sig = lsig([a.cls(BR), a.cls(BW), I4, a.cls(Tile), v2, v4, bool_arr, I4, I4, I4,
                       a.cls(Player), a.cls(FieldInfo), OBJECT, I4, I4, I4, R4,
                       szarray(a.cls(FieldInfo)), szarray(U1), szarray(U1), I4, szarray(I4),
                       a.cls(Type), STRING, szarray(OBJECT), szarray(U1), a.cls(MethodInfo), I4,
                       witem_arr, a.cls(WorldItem), OBJECT, I4, OBJECT])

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
    table = ["END"] * 90
    for code, lab in [(1, "INIT"), (2, "SETTILE"), (3, "TILECOL"), (4, "SLOPECOL"), (8, "INFO"),
                      (9, "RESETFLAGS"), (20, "NEWPLAYER"), (21, "SETF"), (22, "GETF"), (30, "DRY"),
                      (31, "SLOPING"), (32, "SLOPEDOWN"), (33, "SNAP"), (35, "FILL"), (38, "TICKVEL"),
                      (40, "DEFSNAP"), (41, "SNAPX"), (42, "CALL0"), (43, "CALLI"), (44, "REGISTER"),
                      (45, "CALLSTATIC"), (46, "NEWMAIN"), (47, "CALLMAIN"),
                      (48, "SETWORLD"), (49, "SPAWN"), (50, "DUMPTILES"), (51, "DUMPARR"),
                      (52, "CALLM"), (53, "ITEMS"), (54, "CLEARITEMS"), (55, "VIEWMATRIX"), (56, "DUMPTILES2"), (57, "SEEDRAND"), (58, "SETFN"), (59, "NEWINTO"), (60, "SNAPI"), (61, "DUMPINV"), (62, "SETINV"), (63, "SETWALL"), (64, "GETS"), (65, "ARRLEN"), (66, "INVPREFIX"), (67, "RECIPE"), (68, "SF2REG"), (69, "REGF2REG"), (70, "RECIPE2REG"), (71, "MOUSEITEM"), (72, "SETMOUSE"), (73, "PBOOLAT"), (74, "DECSPLIT"), (75, "SETS"), (76, "REGIDX"), (77, "STACKACCEL"), (78, "REGSETF"), (79, "CHESTLIST"), (80, "UNINIT"), (81, "REG2SF"), (82, "REGVAL"), (83, "MELEEBOX"), (84, "LOS")]:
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
    e("ldloc", L_KIND).e("switch", ["sk0", "sk1", "sk2", "sk3", "sk4", "END", "sk6", "sk7"]).e("br", "END")
    il.label("sk7"); read("str"); e("stloc", L_VAL).e("br", "sk_set")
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
    e("ldloc", L_KIND).e("switch", ["gk0", "gk1", "gk2", "gk3", "gk4", "gk5", "gk6", "gk7"]).e("br", "END")
    il.label("gk7"); e("ldloc", L_BW).e("ldloc", L_VAL).e("ldc.i4", 7).e("call", T_WRITEVAL).e("br", "LOOP")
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

    il.label("TICKVEL")                            # host arithmetic on the player's velocity
    e("ldloc", L_P).e("ldflda", e_vel); read("f32"); e("stfld", v2x)
    e("ldloc", L_P).e("ldflda", e_vel).e("ldloc", L_P).e("ldflda", e_vel).e("ldfld", v2y); read("f32")
    e("add").e("stfld", v2y)
    read("f32"); e("stloc", L_F)
    e("ldloc", L_P).e("ldflda", e_vel).e("ldfld", v2y).e("ldloc", L_F).e("ble", "LOOP")
    e("ldloc", L_P).e("ldflda", e_vel).e("ldloc", L_F).e("stfld", v2y)
    e("br", "LOOP")

    # 52 CALLM: u8 target [string type if 2], string name, u8 n, n x (u8 kind, value), u8 retkind
    il.label("CALLM")
    read("u8"); e("stloc", L_X)
    e("ldloc", L_X).e("ldc.i4", 2).e("bne", "cm_inst")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL]))).e("stloc", L_TYPE)
    e("ldnull").e("stloc", L_OBJ).e("br", "cm_name")
    il.label("cm_inst")
    e("ldloc", L_X).e("ldc.i4", 10).e("bne", "cm_n10")
    e("ldloc", L_REG).e("stloc", L_OBJ).e("br", "cm_gt")
    il.label("cm_n10")
    e("ldloc", L_X).e("ldc.i4", 11).e("bne", "cm_n11")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field).e("ldnull").e("callvirt", fi_get).e("stloc", L_OBJ).e("br", "cm_gt")
    il.label("cm_n11")
    e("ldloc", L_X).e("ldloc", L_P).e("call", T_TARGETOF).e("stloc", L_OBJ)
    il.label("cm_gt")
    e("ldloc", L_OBJ).e("callvirt", obj_gettype).e("stloc", L_TYPE)
    il.label("cm_name")
    read("str"); e("stloc", L_NAME)
    read("u8"); e("stloc", L_NA)
    e("ldloc", L_NA).e("newarr", a.tref_token(SysObject)).e("stloc", L_ARGS)
    e("ldloc", L_NA).e("newarr", a.tref_token(SysByte)).e("stloc", L_AK)
    e("ldc.i4", 0).e("stloc", L_J)
    il.label("cm_arg")
    e("ldloc", L_J).e("ldloc", L_NA).e("bge", "cm_call")
    read("u8"); e("stloc", L_KIND)
    e("ldloc", L_AK).e("ldloc", L_J).e("ldloc", L_KIND).e("stelem.i1")
    e("ldloc", L_ARGS).e("ldloc", L_J)
    e("ldloc", L_KIND).e("switch", ["ca0", "ca1", "ca2", "cab", "cab", "cab", "cab", "ca7", "ca8", "ca9", "ca10", "ca11", "ca12", "ca13"]).e("br", "cab")
    il.label("ca12"); e("ldloc", L_REG).e("br", "ca_st")
    il.label("ca13"); e("ldloc", L_P).e("br", "ca_st")
    il.label("ca11"); read("str"); e("br", "ca_st")
    il.label("ca10"); e("ldloc", L_P).e("ldfld", p_inv).e("ldc.i4", 0).e("ldelem.ref").e("br", "ca_st")
    il.label("cab"); e("pop").e("pop").e("br", "END")
    il.label("ca0"); read("bool"); e("box", a.tref_token(SysBool)).e("br", "ca_st")
    il.label("ca1"); read("i32"); e("box", a.tref_token(SysInt)).e("br", "ca_st")
    il.label("ca2"); read("f32"); e("box", a.tref_token(SysSingle)).e("br", "ca_st")
    il.label("ca7"); e("ldsfld", f_tile); read("i32"); read("i32"); e("call", tile_get).e("br", "ca_st")
    il.label("ca8"); e("ldloc", L_P).e("ldfld", p_hit).e("br", "ca_st")
    il.label("ca9"); e("ldnull")
    il.label("ca_st")
    e("stelem.ref")
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "cm_arg")
    il.label("cm_call")
    e("ldloc", L_TYPE).e("ldloc", L_NAME).e("ldloc", L_NA).e("call", T_FINDM)
    e("ldloc", L_OBJ).e("ldloc", L_ARGS).e("callvirt", invoke).e("stloc", L_VAL)
    read("u8"); e("stloc", L_KIND)
    e("ldloc", L_KIND).e("ldc.i4", 255).e("beq", "cm_back")
    e("ldloc", L_KIND).e("ldc.i4", 20).e("bne", "cm_r21")
    e("ldloc", L_VAL).e("stloc", L_REG).e("br", "cm_back")
    il.label("cm_r21")
    e("ldloc", L_KIND).e("ldc.i4", 21).e("bne", "cm_rw")
    e("ldloc", L_VAL).e("castclass", a.tref_token(Player)).e("stloc", L_P).e("br", "cm_back")
    il.label("cm_rw")
    e("ldloc", L_BW).e("ldloc", L_VAL).e("ldloc", L_KIND).e("call", T_WRITEVAL)
    il.label("cm_back")
    e("ldc.i4", 0).e("stloc", L_J)
    il.label("cm_bl")
    e("ldloc", L_J).e("ldloc", L_NA).e("bge", "LOOP")
    e("ldloc", L_AK).e("ldloc", L_J).e("ldelem.u1").e("ldc.i4", 1).e("bne", "cm_bn")
    e("ldloc", L_BW).e("ldloc", L_ARGS).e("ldloc", L_J).e("ldelem.ref").e("ldc.i4", 1).e("call", T_WRITEVAL)
    il.label("cm_bn")
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "cm_bl")

    # 53 ITEMS: active Main.item entries -> (i32 index, i32 type, i32 stack)*, i32 -1
    il.label("ITEMS")
    e("ldsfld", f_items).e("stloc", L_ITEMS).e("ldc.i4", 0).e("stloc", L_J)
    il.label("it_l")
    e("ldloc", L_J).e("ldloc", L_ITEMS).e("ldlen").e("conv.i4").e("bge", "it_end")
    e("ldloc", L_ITEMS).e("ldloc", L_J).e("ldelem.ref").e("stloc", L_ITEM)
    e("ldloc", L_ITEM).e("brfalse", "it_n")
    e("ldloc", L_ITEM).e("callvirt", wi_active).e("brfalse", "it_n")
    e("ldloc", L_BW).e("ldloc", L_J).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_ITEM).e("callvirt", wi_type).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_ITEM).e("callvirt", wi_stack).e("callvirt", wr["i32"])
    il.label("it_n")
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "it_l")
    il.label("it_end")
    e("ldloc", L_BW).e("ldc.i4", -1).e("callvirt", wr["i32"]).e("br", "LOOP")

    # 54 CLEARITEMS: Main.item[i].active = false for all
    il.label("CLEARITEMS")
    e("ldsfld", f_items).e("stloc", L_ITEMS).e("ldc.i4", 0).e("stloc", L_J)
    il.label("ci_l")
    e("ldloc", L_J).e("ldloc", L_ITEMS).e("ldlen").e("conv.i4").e("bge", "LOOP")
    e("ldloc", L_ITEMS).e("ldloc", L_J).e("ldelem.ref").e("stloc", L_ITEM)
    e("ldloc", L_ITEM).e("brfalse", "ci_n")
    e("ldloc", L_ITEM).e("callvirt", wi_air)
    il.label("ci_n")
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "ci_l")

    # 55 VIEWMATRIX: Main.GameViewMatrix = new SpriteViewMatrix(null)  (server never creates one)
    il.label("VIEWMATRIX")
    SVM, GD = SVM0, T(fna, "Microsoft.Xna.Framework.Graphics", "GraphicsDevice")
    e("ldnull").e("newobj", m(SVM, ".ctor", msig(VOID, [a.cls(GD)], True)))
    e("stsfld", m(Main, "GameViewMatrix", fsig(a.cls(SVM)))).e("br", "LOOP")

    # 57 SEEDRAND i32: Main.rand = new UnifiedRandom(seed)   (WorldGen.genRand returns Main.rand outside worldgen)
    il.label("SEEDRAND")
    read("i32"); e("newobj", m(URand, ".ctor", msig(VOID, [I4], True))).e("stsfld", f_rand).e("br", "LOOP")

    # 56 DUMPTILES2 x0,y0,x1,y1 column-major, 24 bytes/cell:
    #   u16 type, u8 flags(1 active,2 half,4 inActive,8 actuator,128 null), u8 slope, u8 liquid, u8 liquidType,
    #   i16 frameX, i16 frameY, u16 wall, i32 wallFrameX, i32 wallFrameY, u8 frameNumber, u8 wallFrameNumber, u8 color, u8 wallColor
    il.label("DUMPTILES2")
    read("i32"); e("stloc", L_X)
    read("i32"); e("stloc", L_I)
    read("i32"); e("stloc", L_X1)
    read("i32"); e("stloc", L_Y1)
    il.label("d2_x")
    e("ldloc", L_X).e("ldloc", L_X1).e("bgt", "LOOP")
    e("ldloc", L_I).e("stloc", L_Y)
    il.label("d2_y")
    e("ldloc", L_Y).e("ldloc", L_Y1).e("bgt", "d2_nx")
    e("ldsfld", f_tile).e("ldloc", L_X).e("ldloc", L_Y).e("call", tile_get).e("stloc", L_TILE)
    e("ldloc", L_TILE).e("brtrue", "d2_have")
    e("ldloc", L_BW).e("ldc.i4", 0).e("callvirt", wr["u16"]).e("ldloc", L_BW).e("ldc.i4", 128).e("callvirt", wr["u8"])
    for k in ["u8", "u8", "u8", "i16", "i16", "u16", "i32", "i32", "u8", "u8", "u8", "u8"]:
        e("ldloc", L_BW).e("ldc.i4", 0).e("callvirt", wr[k])
    e("br", "d2_next")
    il.label("d2_have")
    tm = lambda n, r: m(Tile, n, msig(r, [], True))
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", t_type).e("callvirt", wr["u16"])
    e("ldloc", L_BW)
    e("ldloc", L_TILE).e("callvirt", tm("active", BOOL))
    e("ldloc", L_TILE).e("callvirt", tm("halfBrick", BOOL)).e("ldc.i4", 1).e("shl").e("or")
    e("ldloc", L_TILE).e("callvirt", tm("inActive", BOOL)).e("ldc.i4", 2).e("shl").e("or")
    e("ldloc", L_TILE).e("callvirt", tm("actuator", BOOL)).e("ldc.i4", 3).e("shl").e("or")
    e("conv.u1").e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("slope", U1)).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", m(Tile, "liquid", fsig(U1))).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("liquidType", U1)).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", t_fx).e("callvirt", wr["i16"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", t_fy).e("callvirt", wr["i16"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("ldfld", m(Tile, "wall", fsig(U2))).e("callvirt", wr["u16"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("wallFrameX", I4)).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("wallFrameY", I4)).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("frameNumber", U1)).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("wallFrameNumber", U1)).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("color", U1)).e("callvirt", wr["u8"])
    e("ldloc", L_BW).e("ldloc", L_TILE).e("callvirt", tm("wallColor", U1)).e("callvirt", wr["u8"])
    il.label("d2_next")
    e("ldloc", L_Y).e("ldc.i4", 1).e("add").e("stloc", L_Y).e("br", "d2_y")
    il.label("d2_nx")
    e("ldloc", L_X).e("ldc.i4", 1).e("add").e("stloc", L_X).e("br", "d2_x")

    # 58 SETFN i32 x, i32 y, u8 frameNumber, u8 wallFrameNumber   (Tile.frameNumber(byte) / wallFrameNumber(byte))
    il.label("SETFN")
    e("ldsfld", f_tile); read("i32"); read("i32"); e("call", tile_get).e("stloc", L_TILE)
    e("ldloc", L_TILE); read("u8"); e("callvirt", m(Tile, "frameNumber", msig(VOID, [U1], True)))
    e("ldloc", L_TILE); read("u8"); e("callvirt", m(Tile, "wallFrameNumber", msig(VOID, [U1], True)))
    e("br", "LOOP")

    # 59 NEWINTO string aqType, u8 target, string field: field = Activator.CreateInstance(type)
    il.label("NEWINTO")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    e("call", m(T(ms, "System", "Activator"), "CreateInstance", msig(OBJECT, [a.cls(Type)]))).e("stloc", L_OBJ)
    read("u8"); e("stloc", L_X)
    e("ldloc", L_X); read("str"); e("call", T_FIELDOF).e("stloc", L_FI)
    e("ldloc", L_FI).e("ldloc", L_X).e("ldloc", L_P).e("call", T_TARGETOF).e("ldloc", L_OBJ).e("callvirt", fi_set).e("br", "LOOP")

    # 60 SNAPI i32 index: the DEFSNAP field values read from Main.item[index] (ignores per-field targets)
    il.label("SNAPI")
    e("ldsfld", f_items); read("i32"); e("ldelem.ref").e("stloc", L_OBJ)
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("si_loop")
    e("ldloc", L_I).e("ldloc", L_N).e("bge", "LOOP")
    e("ldloc", L_BW)
    e("ldloc", L_FIS).e("ldloc", L_I).e("ldelem.ref").e("ldloc", L_OBJ).e("callvirt", fi_get)
    e("ldloc", L_KD).e("ldloc", L_I).e("ldelem.u1").e("call", T_WRITEVAL)
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "si_loop")

    # 61 DUMPINV: player.inventory -> i32 n, n x (i32 type, i32 stack)
    il.label("DUMPINV")
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_inv).e("ldlen").e("conv.i4").e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_J)
    il.label("di_l")
    e("ldloc", L_J).e("ldloc", L_P).e("ldfld", p_inv).e("ldlen").e("conv.i4").e("bge", "LOOP")
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_inv).e("ldloc", L_J).e("ldelem.ref").e("ldfld", i_type).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_inv).e("ldloc", L_J).e("ldelem.ref").e("ldfld", i_stack).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_P).e("ldfld", p_inv).e("ldloc", L_J).e("ldelem.ref").e("ldfld", m(Item, "prefix", fsig(U1))).e("callvirt", wr["u8"])
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "di_l")

    # 62 SETINV i32 slot, i32 type, i32 stack: inventory[slot].SetDefaults(type, null); .stack = stack
    il.label("SETINV")
    read("i32"); e("stloc", L_J)
    e("ldtoken", a.tref_token(Item)).e("call", get_type).e("ldstr", a.ldstr("SetDefaults")).e("ldc.i4", 2).e("call", T_FINDM)
    e("ldloc", L_P).e("ldfld", p_inv).e("ldloc", L_J).e("ldelem.ref")
    e("ldc.i4", 2).e("newarr", a.tref_token(SysObject)).e("dup").e("ldc.i4", 0); read("i32"); e("box", a.tref_token(SysInt)).e("stelem.ref")
    e("callvirt", invoke).e("pop")
    e("ldloc", L_P).e("ldfld", p_inv).e("ldloc", L_J).e("ldelem.ref"); read("i32"); e("stfld", i_stack)
    e("br", "LOOP")

    # 63 SETWALL i32 x, i32 y, u16 wall   (Main.tile[x,y].wall = wall)
    il.label("SETWALL")
    e("ldsfld", f_tile); read("i32"); read("i32"); e("call", tile_get); read("u16"); e("stfld", m(Tile, "wall", fsig(U2))).e("br", "LOOP")

    # 64 GETS string aqType, string field, u8 kind -> value of a static field (kinds as WriteVal)
    il.label("GETS")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field).e("ldnull").e("callvirt", fi_get).e("stloc", L_VAL)
    e("ldloc", L_BW).e("ldloc", L_VAL); read("u8"); e("call", T_WRITEVAL).e("br", "LOOP")

    # 65 ARRLEN u8 target, string field -> i32 length of an array field
    il.label("ARRLEN")
    read("u8"); e("stloc", L_X)
    e("ldloc", L_X); read("str"); e("call", T_FIELDOF)
    e("ldloc", L_X).e("ldloc", L_P).e("call", T_TARGETOF).e("callvirt", fi_get)
    e("castclass", a.tref_token(T(ms, "System", "Array"))).e("callvirt", m(T(ms, "System", "Array"), "get_Length", msig(I4, [], True))).e("stloc", L_J)
    e("ldloc", L_BW).e("ldloc", L_J).e("callvirt", wr["i32"]).e("br", "LOOP")

    # 66 INVPREFIX i32 slot, i32 pre -> bool  (player.inventory[slot].Prefix(pre))
    il.label("INVPREFIX")
    read("i32"); e("stloc", L_J)
    e("ldtoken", a.tref_token(Item)).e("call", get_type).e("ldstr", a.ldstr("Prefix")).e("ldc.i4", 1).e("call", T_FINDM)
    e("ldloc", L_P).e("ldfld", p_inv).e("ldloc", L_J).e("ldelem.ref")
    e("ldc.i4", 1).e("newarr", a.tref_token(SysObject)).e("dup").e("ldc.i4", 0); read("i32"); e("box", a.tref_token(SysInt)).e("stelem.ref")
    e("callvirt", invoke).e("stloc", L_VAL)
    e("ldloc", L_BW).e("ldloc", L_VAL).e("ldc.i4", 0).e("call", T_WRITEVAL).e("br", "LOOP")

    # 67 RECIPE i32 index -> i32 createType, i32 createStack, i32 requiredTile, i32 n, n x (i32 type, i32 stack), n x i32 acceptedGroup
    il.label("RECIPE")
    Recipe = T(ter, "Terraria", "Recipe")
    r_arr = szarray(a.cls(Recipe))
    f_recipe = m(Main, "recipe", fsig(r_arr))
    rc_create = m(Recipe, "createItem", fsig(a.cls(Item))); rc_req = m(Recipe, "requiredItem", fsig(item_arr))
    rc_tile = m(Recipe, "requiredTile", fsig(I4)); rc_groups = m(Recipe, "acceptedGroups", fsig(szarray(I4)))
    e("ldsfld", f_recipe); read("i32"); e("ldelem.ref").e("stloc", L_OBJ)
    e("ldloc", L_BW).e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_create).e("ldfld", i_type).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_create).e("ldfld", i_stack).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_tile).e("callvirt", wr["i32"])
    e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_req).e("ldlen").e("conv.i4").e("stloc", L_NA)
    e("ldloc", L_BW).e("ldloc", L_NA).e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_J)
    il.label("rc_l")
    e("ldloc", L_J).e("ldloc", L_NA).e("bge", "rc_g")
    e("ldloc", L_BW).e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_req).e("ldloc", L_J).e("ldelem.ref").e("ldfld", i_type).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_req).e("ldloc", L_J).e("ldelem.ref").e("ldfld", i_stack).e("callvirt", wr["i32"])
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "rc_l")
    il.label("rc_g")
    e("ldc.i4", 0).e("stloc", L_J)
    il.label("rc_gl")
    e("ldloc", L_J).e("ldloc", L_NA).e("bge", "LOOP")
    e("ldloc", L_BW).e("ldloc", L_OBJ).e("castclass", a.tref_token(Recipe)).e("ldfld", rc_groups).e("ldloc", L_J).e("ldelem.i4").e("callvirt", wr["i32"])
    e("ldloc", L_J).e("ldc.i4", 1).e("add").e("stloc", L_J).e("br", "rc_gl")

    # 68 SF2REG str aqType, str field : L_REG = static field value
    il.label("SF2REG")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field).e("ldnull").e("callvirt", fi_get).e("stloc", L_REG).e("br", "LOOP")
    # 69 REGF2REG str field : L_REG = L_REG.<field>
    il.label("REGF2REG")
    e("ldloc", L_REG).e("callvirt", obj_gettype); read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field)
    e("ldloc", L_REG).e("callvirt", fi_get).e("stloc", L_REG).e("br", "LOOP")
    # 70 RECIPE2REG i32 index : L_REG = Main.recipe[index]
    il.label("RECIPE2REG")
    e("ldsfld", m(Main, "recipe", fsig(szarray(a.cls(T(ter, "Terraria", "Recipe")))))); read("i32"); e("ldelem.ref").e("stloc", L_REG).e("br", "LOOP")
    # 71 MOUSEITEM -> i32 type, i32 stack, u8 prefix of Main.mouseItem
    f_mouse = m(Main, "mouseItem", fsig(a.cls(Item)))
    il.label("MOUSEITEM")
    e("ldloc", L_BW).e("ldsfld", f_mouse).e("ldfld", i_type).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldsfld", f_mouse).e("ldfld", i_stack).e("callvirt", wr["i32"])
    e("ldloc", L_BW).e("ldsfld", f_mouse).e("ldfld", m(Item, "prefix", fsig(U1))).e("callvirt", wr["u8"]).e("br", "LOOP")
    # 72 SETMOUSE i32 type, i32 stack : Main.mouseItem = new Item(); SetDefaults(type, null); stack
    il.label("SETMOUSE")
    e("newobj", m(Item, ".ctor", msig(VOID, [], True))).e("stsfld", f_mouse)
    e("ldtoken", a.tref_token(Item)).e("call", get_type).e("ldstr", a.ldstr("SetDefaults")).e("ldc.i4", 2).e("call", T_FINDM)
    e("ldsfld", f_mouse).e("ldc.i4", 2).e("newarr", a.tref_token(SysObject)).e("dup").e("ldc.i4", 0); read("i32"); e("box", a.tref_token(SysInt)).e("stelem.ref")
    e("callvirt", invoke).e("pop")
    e("ldsfld", f_mouse); read("i32"); e("stfld", i_stack).e("br", "LOOP")
    # 73 PBOOLAT str field, i32 index -> bool  (player bool[] element)
    il.label("PBOOLAT")
    e("ldtoken", a.tref_token(Player)).e("call", get_type); read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field)
    e("ldloc", L_P).e("callvirt", fi_get).e("castclass", 0x1B000000 | a.typespec(bool_arr)).e("stloc", L_ARR)
    e("ldloc", L_BW).e("ldloc", L_ARR); read("i32"); e("ldelem.u1").e("callvirt", wr["bool"]).e("br", "LOOP")

    # 74 DECSPLIT : the per-frame lines of Main.DoDraw -> if (Main.stackSplit > 0) Main.stackSplit--
    f_split = m(Main, "stackSplit", fsig(I4))
    il.label("DECSPLIT")
    e("ldsfld", f_split).e("ldc.i4", 0).e("ble", "LOOP")
    e("ldsfld", f_split).e("ldc.i4", 1).e("sub").e("stsfld", f_split).e("br", "LOOP")

    # 75 SETS string aqType, string field, u8 kind (0 bool, 1 i32), value : static field write
    il.label("SETS")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field).e("stloc", L_FI)
    read("u8"); e("brtrue", "sets_i")
    read("bool"); e("box", a.tref_token(SysBool)).e("stloc", L_VAL).e("br", "sets_do")
    il.label("sets_i"); read("i32"); e("box", a.tref_token(SysInt)).e("stloc", L_VAL)
    il.label("sets_do"); e("ldloc", L_FI).e("ldnull").e("ldloc", L_VAL).e("callvirt", fi_set).e("br", "LOOP")

    # 76 REGIDX i32 i : L_REG = ((object[])L_REG)[i]   (reference-type arrays, by array covariance)
    il.label("REGIDX")
    # bank-removal round: System.Array.GetValue(int) so that arrays of structs (HitTileObject[]) box their element
    SysArray = T(ms, "System", "Array")
    arr_get = m(SysArray, "GetValue", msig(OBJECT, [I4], True))
    e("ldloc", L_REG).e("castclass", a.tref_token(SysArray)); read("i32"); e("callvirt", arr_get).e("stloc", L_REG).e("br", "LOOP")

    # 77 STACKACCEL : transcription of Main.DoDraw IL_01d0-IL_0298 (start of every drawn frame): the hold-to-repeat
    #    acceleration of Main.stackDelay / superFastStack driven by Main.stackSplit, stackCounter, timesTriedToFastStack
    f_cnt = m(Main, "stackCounter", fsig(I4)); f_dly = m(Main, "stackDelay", fsig(I4))
    f_sfs = m(Main, "superFastStack", fsig(I4)); f_tt = m(Main, "timesTriedToFastStack", fsig(I4))
    il.label("STACKACCEL")
    e("ldsfld", f_split).e("brtrue", "sa_on")
    e("ldc.i4", 0).e("stsfld", f_tt).e("ldc.i4", 0).e("stsfld", f_cnt).e("ldc.i4", 7).e("stsfld", f_dly).e("ldc.i4", 0).e("stsfld", f_sfs).e("br", "LOOP")
    il.label("sa_on")
    e("ldsfld", f_cnt).e("ldc.i4", 1).e("add").e("stsfld", f_cnt)
    for d, n in ((7, 30), (6, 25), (5, 20), (4, 15), (3, 10)):
        e("ldsfld", f_dly).e("ldc.i4", d).e("bne", "sa_n%d" % d).e("ldc.i4", n).e("stloc", L_J).e("br", "sa_thr")
        il.label("sa_n%d" % d)
    e("ldc.i4", 5).e("stloc", L_J)
    il.label("sa_thr")
    e("ldsfld", f_cnt).e("ldloc", L_J).e("blt", "LOOP")
    e("ldsfld", f_dly).e("ldc.i4", 1).e("sub").e("stsfld", f_dly)
    e("ldsfld", f_dly).e("ldc.i4", 2).e("bge", "sa_tt")
    e("ldc.i4", 2).e("stsfld", f_dly).e("ldsfld", f_sfs).e("ldc.i4", 1).e("add").e("stsfld", f_sfs)
    il.label("sa_tt")
    e("ldsfld", f_tt).e("ldc.i4", 10).e("bge", "sa_inc").e("ldc.i4", 0).e("stsfld", f_sfs)
    il.label("sa_inc")
    e("ldsfld", f_tt).e("ldc.i4", 1).e("add").e("stsfld", f_tt).e("ldc.i4", 0).e("stsfld", f_cnt).e("br", "LOOP")

    # 78 REGSETF str field, u8 kind (0 bool, 1 i32, 2 f32, 3 Vector2, 4 u8, 7 string), value : L_REG.<field> = value (reflection)
    il.label("REGSETF")
    e("ldloc", L_REG).e("callvirt", obj_gettype); read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field).e("stloc", L_FI)
    read("u8"); e("stloc", L_KIND)
    e("ldloc", L_KIND).e("ldc.i4", 1).e("beq", "rs_i").e("ldloc", L_KIND).e("ldc.i4", 4).e("beq", "rs_b").e("ldloc", L_KIND).e("ldc.i4", 7).e("beq", "rs_s")
    e("ldloc", L_KIND).e("ldc.i4", 2).e("beq", "rs_f").e("ldloc", L_KIND).e("ldc.i4", 3).e("beq", "rs_v")   # void-overflow round: f32 / Vector2
    read("bool"); e("box", a.tref_token(SysBool)).e("stloc", L_VAL).e("br", "rs_do")
    il.label("rs_i"); read("i32"); e("box", a.tref_token(SysInt)).e("stloc", L_VAL).e("br", "rs_do")
    il.label("rs_b"); read("u8"); e("box", a.tref_token(SysByte)).e("stloc", L_VAL).e("br", "rs_do")
    il.label("rs_s"); read("str"); e("stloc", L_VAL).e("br", "rs_do")
    il.label("rs_f"); read("f32"); e("box", a.tref_token(SysSingle)).e("stloc", L_VAL).e("br", "rs_do")
    il.label("rs_v"); read("f32"); read("f32"); e("newobj", v2_ctor).e("box", a.tref_token(V2)).e("stloc", L_VAL)
    il.label("rs_do"); e("ldloc", L_FI).e("ldloc", L_REG).e("ldloc", L_VAL).e("callvirt", fi_set).e("br", "LOOP")

    # 79 CHESTLIST : Recipe._recipeChests -> i32 n, n x (i32 index, u8 bankChest, i32 x, i32 y)
    IList = T(ms, "System.Collections", "IList"); ChestT = T(ter, "Terraria", "Chest")
    il_count = m(T(ms, "System.Collections", "ICollection"), "get_Count", msig(I4, [], True))
    il_item = m(IList, "get_Item", msig(OBJECT, [I4], True))
    f_rc = m(T(ter, "Terraria", "Recipe"), "_recipeChests", fsig(OBJECT))
    il.label("CHESTLIST")
    e("ldtoken", a.tref_token(T(ter, "Terraria", "Recipe"))).e("call", get_type).e("ldstr", a.ldstr("_recipeChests")).e("ldc.i4", 0x3C).e("callvirt", get_field)
    e("ldnull").e("callvirt", fi_get).e("castclass", a.tref_token(IList)).e("stloc", L_OBJ)
    e("ldloc", L_OBJ).e("callvirt", il_count).e("stloc", L_N)
    e("ldloc", L_BW).e("ldloc", L_N).e("callvirt", wr["i32"])
    e("ldc.i4", 0).e("stloc", L_I)
    il.label("cl_loop")
    e("ldloc", L_I).e("ldloc", L_N).e("bge", "LOOP")
    e("ldloc", L_OBJ).e("ldloc", L_I).e("callvirt", il_item).e("castclass", a.tref_token(ChestT)).e("stloc", L_REG)
    for f, k in (("index", I4), ("bankChest", BOOL), ("x", I4), ("y", I4)):
        e("ldloc", L_BW).e("ldloc", L_REG).e("castclass", a.tref_token(ChestT)).e("ldfld", m(ChestT, f, fsig(k))).e("callvirt", wr["bool" if k is BOOL else "i32"])
    e("ldloc", L_I).e("ldc.i4", 1).e("add").e("stloc", L_I).e("br", "cl_loop")

    # 80 UNINIT str aqType, str mainField : Main.<mainField> = FormatterServices.GetUninitializedObject(Type(aqType))
    #    (a placeholder object that is only ever compared by reference)
    FS = T(ms, "System.Runtime.Serialization", "FormatterServices")
    get_uninit = m(FS, "GetUninitializedObject", msig(OBJECT, [a.cls(Type)]))
    il.label("UNINIT")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL]))).e("call", get_uninit).e("stloc", L_VAL)
    e("ldtoken", a.tref_token(Main)).e("call", get_type); read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field)
    e("ldnull").e("ldloc", L_VAL).e("callvirt", fi_set).e("br", "LOOP")

    # starter-melee round:
    # 81 REG2SF str aqType, str field : static field = L_REG (a boxed struct edited with REGSETF is written back)
    il.label("REG2SF")
    read("str"); e("ldc.i4", 1).e("call", m(Type, "GetType", msig(a.cls(Type), [STRING, BOOL])))
    read("str"); e("ldc.i4", 0x3C).e("callvirt", get_field).e("ldnull").e("ldloc", L_REG).e("callvirt", fi_set).e("br", "LOOP")
    # 82 REGVAL u8 kind -> L_REG written as WriteVal kind (0 bool, 1 i32, 2 f32, 3 Vector2, 4 u8, 6 f64, 7 string)
    il.label("REGVAL")
    e("ldloc", L_BW).e("ldloc", L_REG); read("u8"); e("call", T_WRITEVAL).e("br", "LOOP")

    # 83 MELEEBOX : player.ItemCheck_GetMeleeHitbox(item = L_REG, heldItemFrame = IngameOptions._GUIHover, ref dontAttack, ref itemRectangle)
    #    (by reflection; the method only writes its two ref arguments) -> bool dontAttack, i32 X, Y, Width, Height
    Rect = T(fna, "Microsoft.Xna.Framework", "Rectangle")
    il.label("MELEEBOX")
    e("ldc.i4", 4).e("newarr", a.tref_token(SysObject)).e("stloc", L_ARGS)
    e("ldtoken", a.tref_token(T(ter, "Terraria", "IngameOptions"))).e("call", get_type).e("ldstr", a.ldstr("_GUIHover")).e("ldc.i4", 0x3C).e("callvirt", get_field)
    e("ldnull").e("callvirt", fi_get).e("stloc", L_VAL)
    e("ldloc", L_ARGS).e("ldc.i4", 0).e("ldloc", L_REG).e("stelem.ref")
    e("ldloc", L_ARGS).e("ldc.i4", 1).e("ldloc", L_VAL).e("stelem.ref")
    e("ldloc", L_ARGS).e("ldc.i4", 2).e("ldc.i4", 0).e("box", a.tref_token(SysBool)).e("stelem.ref")
    e("ldloc", L_ARGS).e("ldc.i4", 3).e("ldloc", L_VAL).e("stelem.ref")
    e("ldtoken", a.tref_token(Player)).e("call", get_type).e("ldstr", a.ldstr("ItemCheck_GetMeleeHitbox")).e("ldc.i4", 4).e("call", T_FINDM)
    e("ldloc", L_P).e("ldloc", L_ARGS).e("callvirt", invoke).e("pop")
    e("ldloc", L_BW).e("ldloc", L_ARGS).e("ldc.i4", 2).e("ldelem.ref").e("unbox.any", a.tref_token(SysBool)).e("callvirt", wr["bool"])
    for f in ("X", "Y", "Width", "Height"):
        e("ldloc", L_BW).e("ldloc", L_ARGS).e("ldc.i4", 3).e("ldelem.ref").e("unbox", a.tref_token(Rect)).e("ldfld", m(Rect, f, fsig(I4))).e("callvirt", wr["i32"])
    e("br", "LOOP")

    # line-of-sight round:
    # 84 LOS u8 sub -> bool
    #   0 Collision.CanHit(Vector2,int,int,Vector2,int,int)   : f32 x1, y1, i32 w1, h1, f32 x2, y2, i32 w2, h2
    #   1 Collision.CanHitLine(Vector2,int,int,Vector2,int,int): same arguments
    #   2 Collision.CanHit(Point,int,int,Point,int,int)       : i32 x1, y1, w1, h1, x2, y2, w2, h2
    #   3 player.CanHit(Main.npc[0])     : player f32 px, py, i32 pw, ph, direction, f32 gravDir ; npc f32 x, y, i32 w, h
    #   4 Main.projectile[0].CanHitWithMeleeWeapon(Main.npc[0]) : projectile f32 x, y, i32 w, h, f32 ownerHitCheckDistance
    #     (owner = player.whoAmI), then the player and npc fields as in 3
    #   (the sub 3 / 4 fields are written with stfld into the live objects before the call)
    Point = T(fna, "Microsoft.Xna.Framework", "Point")
    NPC, Proj = T(ter, "Terraria", "NPC"), T(ter, "Terraria", "Projectile")
    pt = a.vt(Point)
    pt_ctor = m(Point, ".ctor", msig(VOID, [I4, I4], True))
    c_canhit_v = m(Collision, "CanHit", msig(BOOL, [v2, I4, I4, v2, I4, I4]))
    c_canhit_p = m(Collision, "CanHit", msig(BOOL, [pt, I4, I4, pt, I4, I4]))
    c_canhitline = m(Collision, "CanHitLine", msig(BOOL, [v2, I4, I4, v2, I4, I4]))
    p_canhit = m(Player, "CanHit", msig(BOOL, [a.cls(Entity)], True))
    j_canmelee = m(Proj, "CanHitWithMeleeWeapon", msig(BOOL, [a.cls(Entity)], True))
    e_w, e_h, e_dir = m(Entity, "width", fsig(I4)), m(Entity, "height", fsig(I4)), m(Entity, "direction", fsig(I4))
    p_grav = m(Player, "gravDir", fsig(R4))
    j_owner, j_ohcd = m(Proj, "owner", fsig(I4)), m(Proj, "ownerHitCheckDistance", fsig(R4))
    f_npcs = m(Main, "npc", fsig(szarray(a.cls(NPC))))
    f_projs = m(Main, "projectile", fsig(szarray(a.cls(Proj))))

    def ent_fields(load):
        load(); read("f32"); read("f32"); e("newobj", v2_ctor).e("stfld", e_pos)
        load(); read("i32"); e("stfld", e_w)
        load(); read("i32"); e("stfld", e_h)
    ld_p = lambda: e("ldloc", L_P)
    ld_n = lambda: e("ldsfld", f_npcs).e("ldc.i4", 0).e("ldelem.ref")
    ld_j = lambda: e("ldsfld", f_projs).e("ldc.i4", 0).e("ldelem.ref")
    def player_fields_in():
        ent_fields(ld_p)
        ld_p(); read("i32"); e("stfld", e_dir)
        ld_p(); read("f32"); e("stfld", p_grav)

    il.label("LOS")
    read("u8"); e("stloc", L_KIND)
    e("ldloc", L_KIND).e("switch", ["los0", "los1", "los2", "los3", "los4"]).e("br", "END")
    for lab, fn in (("los0", c_canhit_v), ("los1", c_canhitline)):
        il.label(lab)
        e("ldloc", L_BW)
        read("f32"); read("f32"); e("newobj", v2_ctor); read("i32"); read("i32")
        read("f32"); read("f32"); e("newobj", v2_ctor); read("i32"); read("i32")
        e("call", fn).e("callvirt", wr["bool"]).e("br", "LOOP")
    il.label("los2")
    e("ldloc", L_BW)
    read("i32"); read("i32"); e("newobj", pt_ctor); read("i32"); read("i32")
    read("i32"); read("i32"); e("newobj", pt_ctor); read("i32"); read("i32")
    e("call", c_canhit_p).e("callvirt", wr["bool"]).e("br", "LOOP")
    il.label("los3")
    player_fields_in(); ent_fields(ld_n)
    e("ldloc", L_BW).e("ldloc", L_P); ld_n(); e("callvirt", p_canhit).e("callvirt", wr["bool"]).e("br", "LOOP")
    il.label("los4")
    ent_fields(ld_j)
    ld_j(); read("f32"); e("stfld", j_ohcd)
    ld_j(); e("ldloc", L_P).e("ldfld", e_whoami).e("stfld", j_owner)
    player_fields_in(); ent_fields(ld_n)
    e("ldloc", L_BW); ld_j(); ld_n(); e("callvirt", j_canmelee).e("callvirt", wr["bool"]).e("br", "LOOP")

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
    fo.e("ldarg", 0).e("switch", ["t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7", "t8", "t9"]).e("br", "t0")
    for lab, typ in (("t0", Player), ("t1", Main), ("t2", Collision), ("t3", Mount), ("t4", Item), ("t5", HitTile), ("t6", SVM0), ("t7", Main), ("t8", WorldItem0), ("t9", URand)):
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
    to.e("ldarg", 0).e("switch", ["p", "nul", "nul", "mount", "item0", "hit", "svm", "maininst", "nul", "rng"]).e("br", "nul")
    to.label("rng"); to.e("ldsfld", f_rand).e("ret")
    to.label("maininst"); to.e("ldsfld", m(Main, "instance", fsig(a.cls(Main)))).e("ret")
    to.label("svm"); to.e("ldsfld", m(Main, "GameViewMatrix", fsig(a.cls(SVM0)))).e("ret")
    to.label("nul"); to.e("ldnull").e("ret")
    to.label("p"); to.e("ldarg", 1).e("ret")
    to.label("mount"); to.e("ldarg", 1).e("ldfld", p_mount).e("ret")
    to.label("item0"); to.e("ldarg", 1).e("ldfld", p_inv).e("ldc.i4", 0).e("ldelem.ref").e("ret")
    to.label("hit"); to.e("ldarg", 1).e("ldfld", p_hit).e("ret")
    t_to = a.method("TargetOf", msig(OBJECT, [I4, a.cls(Player)]), to.finish())
    # static void WriteVal(BinaryWriter bw, object val, int kind)
    wv = IL()
    wv.e("ldarg", 2).e("switch", ["k0", "k1", "k2", "k3", "k4", "k1", "k6", "k7"]).e("br", "k1")
    wv.label("k7"); wv.e("ldarg", 1).e("brtrue", "k7s").e("ldarg", 0).e("ldstr", a.ldstr("<null>")).e("callvirt", wr["str"]).e("ret")
    wv.label("k7s"); wv.e("ldarg", 0).e("ldarg", 1).e("castclass", a.tref_token(SysString)).e("callvirt", wr["str"]).e("ret")
    wv.label("k6"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysDouble)).e("callvirt", wr["f64"]).e("ret")
    wv.label("k0"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysBool)).e("callvirt", wr["bool"]).e("ret")
    wv.label("k1"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysInt)).e("callvirt", wr["i32"]).e("ret")
    wv.label("k2"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysSingle)).e("callvirt", wr["f32"]).e("ret")
    wv.label("k3"); wv.e("ldarg", 1).e("unbox.any", a.tref_token(V2)).e("stloc", 0)
    wv.e("ldarg", 0).e("ldloca", 0).e("ldfld", v2x).e("callvirt", wr["f32"])
    wv.e("ldarg", 0).e("ldloca", 0).e("ldfld", v2y).e("callvirt", wr["f32"]).e("ret")
    wv.label("k4"); wv.e("ldarg", 0).e("ldarg", 1).e("unbox.any", a.tref_token(SysByte)).e("callvirt", wr["u8"]).e("ret")
    t_wv = a.method("WriteVal", msig(VOID, [a.cls(BW), OBJECT, I4]), wv.finish(), lsig([v2]))
    # static MethodInfo FindMethod(Type t, string name, int nparams)
    fm = IL()
    fm.e("ldarg", 0).e("ldc.i4", 0x3C).e("callvirt", get_methods).e("stloc", 0)
    fm.e("ldc.i4", 0).e("stloc", 1)
    fm.label("l")
    fm.e("ldloc", 1).e("ldloc", 0).e("ldlen").e("conv.i4").e("bge", "nf")
    fm.e("ldloc", 0).e("ldloc", 1).e("ldelem.ref").e("callvirt", mi_name).e("ldarg", 1).e("call", str_eq).e("brfalse", "n")
    fm.e("ldloc", 0).e("ldloc", 1).e("ldelem.ref").e("callvirt", mb_params).e("ldlen").e("conv.i4").e("ldarg", 2).e("bne", "n")
    fm.e("ldloc", 0).e("ldloc", 1).e("ldelem.ref").e("ret")
    fm.label("n")
    fm.e("ldloc", 1).e("ldc.i4", 1).e("add").e("stloc", 1).e("br", "l")
    fm.label("nf")
    fm.e("ldstr", a.ldstr("method not found: ")).e("ldarg", 1).e("call", concat).e("newobj", exc_ctor).e("throw")
    t_fm = a.method("FindMethod", msig(a.cls(MethodInfo), [a.cls(Type), STRING, I4]), fm.finish(),
                    lsig([szarray(a.cls(MethodInfo)), I4]))
    assert (t_main, t_run, t_fo, t_to, t_wv, t_fm) == (0x06000001, T_RUN, T_FIELDOF, T_TARGETOF, T_WRITEVAL, T_FINDM)
    return a.build()


if __name__ == "__main__":
    data = build()
    with open(sys.argv[1], "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (sys.argv[1], len(data)))
