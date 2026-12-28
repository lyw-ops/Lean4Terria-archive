using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;

// OriginalHomelessNpc probe (leafkit/1). One case = one declared world (tiles, NPCs, players, statics, Main.rand seed) and ONE
// original call: WorldGen.SpawnHomelessNPC (family != "unspawn") or WorldGen.UnspawnHomelessNPC (family "unspawn"). Ported from the
// legacy HomelessProbe.cs modes hspawn/hunspawn (same world construction); scenario files are cases.ndjson (gen_cases.py).
// Observed: the exception type if the original throws, the newborn NPC, every WorldGen room static, the NPC table afterwards,
// WorldGen.bestX/bestY, homelessSpawnTimeout, a hash of Main.rand's state, the broadcast announcement keys and the progression events.
static partial class Probe
{
    const bool NeedsWorldInit = true;
    static bool ready;
    static Type main, npcT, wg, tileT, rt, playerT;
    static readonly string[] RoomN = { "canSpawn", "roomX1", "roomX2", "roomY1", "roomY2", "numRoomTiles", "hiScore", "bestX", "bestY", "sharedRoomX", "roomCheckFailureReason", "roomChair", "roomDoor", "roomTable", "roomTorch", "roomOccupied", "roomHasStandingSpace", "roomEvil", "roomHasStinkbug", "roomHasEchoStinkbug" };

    public static int assetRequests;
    public static void OnAssetRequest() { assetRequests++; }
    public static List<string> chatTexts = new List<string>();
    public static void OnChatText(object monitor, string text) { chatTexts.Add(text); }
    // observation hooks (Patch.cs inserts the calls at the entry of the original methods; the bodies still run):
    // ChatHelper.BroadcastChatMessage(NetworkText, Color, int) -> the NetworkText's key/literal (`_text`);
    // AchievementsHelper.NotifyProgressionEvent(int) -> the event id
    public static List<string> announceKeys = new List<string>();
    public static void OnBroadcast(object text) { announceKeys.Add(text == null ? null : (string)text.GetType().GetField("_text", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public).GetValue(text)); }
    public static List<int> progressionEvents = new List<int>();
    public static void OnProgressionEvent(int id) { progressionEvents.Add(id); }

    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }

    static Dictionary<string, object> D(object o) => (Dictionary<string, object>)o;
    static List<object> A(object o) => (List<object>)o;
    static bool Bo(object o) => (bool)o;
    static void SS(Type t, string n, object v) { var f = Field(t, n); f.SetValue(null, f.FieldType.IsEnum ? Enum.ToObject(f.FieldType, v) : Convert.ChangeType(v, f.FieldType)); }
    static object GS(Type t, string n) => Field(t, n).GetValue(null);
    static object Inv(object o, string name, params object[] a) => o.GetType().InvokeMember(name, F | BindingFlags.InvokeMethod, null, o, a);
    static void NpcDefaults(object n, int type)
    {
        var m = npcT.GetMethods(F).Where(x => x.Name == "SetDefaults" && x.GetParameters().Length > 0 && x.GetParameters()[0].ParameterType == typeof(int))
            .OrderBy(x => x.GetParameters().Skip(1).Count(p => !p.IsOptional)).ThenBy(x => x.GetParameters().Length).First();
        m.Invoke(n, new object[] { type }.Concat(m.GetParameters().Skip(1).Select(p =>
            p.IsOptional && !(p.DefaultValue is DBNull) && !(p.DefaultValue == null && p.ParameterType.IsValueType) ? p.DefaultValue
            : p.ParameterType.IsValueType ? Activator.CreateInstance(p.ParameterType) : null)).ToArray());
    }
    static string Hash(object r)
    {
        ulong h = 14695981039346656037UL;
        Action<int> mix = v => { for (int k = 0; k < 4; k++) { h ^= (byte)(v >> (8 * k)); h *= 1099511628211UL; } };
        foreach (var v in (int[])G(r, "SeedArray")) mix(v);
        mix(Convert.ToInt32(G(r, "inext")));
        return h.ToString();
    }
    static int DrawsFromSeed(int seed)
    {
        var h = Hash(GS(main, "rand")); var r = New(rt, seed);
        for (int d = 0; d <= 40; d++) { if (Hash(r) == h) return d; Inv(r, "Next", 1); }
        return -1;
    }

    static string Dbg(Exception e) { var s = ""; for (var x = e; x != null; x = x.InnerException) s += x.GetType().Name + ": " + x.Message + " @ " + string.Join(" | ", (x.StackTrace ?? "").Split((char)10).Take(4)) + " // "; return s; }
    static void Ready()
    {
        if (ready) return;
        ready = true;
        main = T("Terraria.Main"); npcT = T("Terraria.NPC"); wg = T("Terraria.WorldGen"); tileT = T("Terraria.Tile");
        rt = T("Terraria.Utilities.UnifiedRandom"); playerT = T("Terraria.Player");
        main.GetMethod("Initialize_TileAndNPCData2", F).Invoke(null, null);
        SS(main, "myPlayer", 0); SS(main, "netMode", 0); SS(main, "dedServ", false); SS(main, "gameMenu", false);
        var pj = (Array)GS(main, "projectile"); for (int k = 0; k < pj.Length; k++) if (pj.GetValue(k) == null) pj.SetValue(New(T("Terraria.Projectile")), k);
        var pl = (Array)GS(main, "player"); for (int k = 0; k < pl.Length; k++) if (pl.GetValue(k) == null) pl.SetValue(New(playerT), k);
        main.GetProperty("GameMode", F).SetValue(null, 0);
        try { T("Terraria.ID.ContentSamples").GetMethod("Initialize", F).Invoke(null, null); } catch (Exception) { }
        try { T("Terraria.Lang").GetMethod("InitializeLegacyLocalization", F).Invoke(null, null); } catch (Exception) { }
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        Ready();
        bool unspawn = (string)c["family"] == "unspawn";
        var w = D(c["world"]);
        SS(main, "eclipse", Bo(w["eclipse"])); SS(main, "dayTime", Bo(w["dayTime"])); SS(main, "invasionType", I(w["invasionType"]));
        SS(main, "invasionDelay", I(w["invasionDelay"])); SS(main, "invasionSize", I(w["invasionSize"]));
        SS(main, "worldSurface", F64(w["worldSurface"])); SS(main, "maxTilesX", I(w["maxTilesX"])); SS(main, "maxTilesY", I(w["maxTilesY"]));
        foreach (var n in new[] { "hardMode", "dontStarveWorld", "tenthAnniversaryWorld", "getGoodWorld" }) SS(main, n, Bo(w[n]));
        SS(wg, "lastMaxTilesY", I(w["maxTilesY"])); SS(main, "rockLayer", F64(w["worldSurface"]) + 100);
        SS(wg, "prioritizedTownNPCType", I(w["prioritized"])); SS(wg, "homelessSpawnTimeout", I(w["timeout"]));
        Field(wg, "LastFoundHouse").SetValue(null, Activator.CreateInstance(Field(wg, "LastFoundHouse").FieldType, I(w["houseX"]), I(w["houseY"])));
        foreach (var n in new[] { "peddlersSatchelWasUsed", "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee", "downedMechBoss1", "downedMechBoss2", "downedMechBoss3", "downedMechBossAny", "downedDeerclops", "downedFrost", "downedMartians", "downedMoonlord" }) SS(npcT, n, Bo(w[n]));
        SS(wg, "shadowOrbSmashed", Bo(w["shadowOrbSmashed"]));
        var players = (Array)GS(main, "player");
        for (int k = 0; k < players.Length; k++) { var p = players.GetValue(k); S(p, "active", false); S(p, "luck", 0f); }
        foreach (var e0 in A(c["players"]))
        {
            var e = A(e0); var p = players.GetValue(I(e[0]));
            S(p, "active", true); S(p, "luck", F32(e[5])); S(p, "width", I(e[3])); S(p, "height", I(e[4]));
            var pos = (Microsoft.Xna.Framework.Vector2)G(p, "position"); pos.X = F32(e[1]); pos.Y = F32(e[2]); S(p, "position", pos);
        }
        var tm = New(T("Terraria.GameContent.TownRoomManager")); SF("Terraria.WorldGen", "TownManager", tm);
        var npcs = (Array)GS(main, "npc");
        for (int k = 0; k < npcs.Length; k++) { var n = New(npcT); S(n, "active", false); S(n, "whoAmI", k); npcs.SetValue(n, k); }
        int idx = 0;
        foreach (var e0 in A(c["npcs"]))   // [type, active, homeless, homeX, homeY, cx, cy, hasRoomX(-1 none), hasRoomY, townNPC, homelessDespawn?]
        {
            var e = A(e0); var n = New(npcT); NpcDefaults(n, I(e[0]));
            S(n, "whoAmI", idx); S(n, "active", Bo(e[1])); S(n, "homeless", Bo(e[2])); S(n, "homeTileX", I(e[3])); S(n, "homeTileY", I(e[4])); S(n, "townNPC", Bo(e[9]));
            if (e.Count > 10) S(n, "homelessDespawn", Bo(e[10]));
            var np = (Microsoft.Xna.Framework.Vector2)G(n, "position"); np.X = F32(e[5]) - (int)G(n, "width") / 2f; np.Y = F32(e[6]) - (int)G(n, "height") / 2f; S(n, "position", np);
            npcs.SetValue(n, idx);
            if (I(e[7]) >= 0) tm.GetType().GetMethod("SetRoom", new[] { typeof(int), typeof(int), typeof(int) }).Invoke(tm, new object[] { I(e[0]), I(e[7]), I(e[8]) });
            idx++;
        }
        // tiles: a window [x0,x1]x[y0,y1] of Tile objects (air); null elsewhere; solid ground, sparse overrides, then the house list
        int W = I(w["maxTilesX"]), H = I(w["maxTilesY"]); var tiles = Array.CreateInstance(tileT, W, H); Field(main, "tile").SetValue(null, tiles);
        var win = A(c["window"]); int x0 = I(win[0]), x1 = I(win[1]), y0 = I(win[2]), y1 = I(win[3]);
        for (int x = Math.Max(0, x0); x <= Math.Min(W - 1, x1); x++) for (int y = Math.Max(0, y0); y <= Math.Min(H - 1, y1); y++) tiles.SetValue(New(tileT), x, y);
        int thick = c.ContainsKey("thick") ? I(c["thick"]) : 12;
        var gr = A(c["ground"]);
        for (int x = 0; x < gr.Count; x++) { int g = I(gr[x]); if (g < 0) continue; for (int y = g; y < g + thick && y < H; y++) { var tl = tiles.GetValue(x, y); S(tl, "type", (ushort)0); Inv(tl, "active", true); } }
        foreach (var t0 in A(c["tiles"]))
        {
            var t = A(t0);
            if (I(t[2]) < 0) { tiles.SetValue(null, I(t[0]), I(t[1])); continue; }
            var tl = tiles.GetValue(I(t[0]), I(t[1]));
            S(tl, "type", (ushort)I(t[2])); Inv(tl, "active", Bo(t[3])); Inv(tl, "inActive", Bo(t[4])); S(tl, "liquid", (byte)I(t[5])); Inv(tl, "halfBrick", Bo(t[6])); Inv(tl, "slope", (byte)I(t[7]));
        }
        if (c.ContainsKey("house"))
            foreach (var t0 in A(c["house"]))
            {
                var t = A(t0); var tl = tiles.GetValue(I(t[0]), I(t[1])); int ty = I(t[2]);
                if (ty < 0) { Inv(tl, "active", false); S(tl, "type", (ushort)0); } else { S(tl, "type", (ushort)ty); Inv(tl, "active", true); }
                S(tl, "frameX", (short)I(t[3])); S(tl, "frameY", (short)I(t[4])); S(tl, "wall", (ushort)I(t[5])); Inv(tl, "inActive", Bo(t[6]));
            }
        var cs = (bool[])GS(main, "townNPCCanSpawn"); Array.Clear(cs, 0, cs.Length);
        if (c.ContainsKey("canSpawn")) foreach (var e in A(c["canSpawn"])) cs[I(e)] = true;
        SF("Terraria.Main", "rand", New(rt, I(c["seed"])));
        var ts = (int[])GS(main, "travelShop"); for (int k = 0; k < ts.Length; k++) ts[k] = -7;
        foreach (var rn in RoomN) { var rf = Field(wg, rn); rf.SetValue(null, rf.FieldType == typeof(bool) ? (object)false : rf.FieldType.IsEnum ? Enum.ToObject(rf.FieldType, 0) : Convert.ChangeType(0, rf.FieldType)); }
        SF("Terraria.WorldGen", "roomTiles", New(T("Terraria.Utilities.BitSet2D")));
        SF("Terraria.WorldGen", "houseTile", new bool[((bool[])GS(wg, "houseTile")).Length]);
        SS(wg, "currentlyTryingToUseAlternateHousingSpot", false); SS(wg, "bestX", 0); SS(wg, "bestY", 0);
        Array.Clear((int[])Field(npcT, "spawnSlotProtected").GetValue(null), 0, ((int[])Field(npcT, "spawnSlotProtected").GetValue(null)).Length);
        var preActive = Enumerable.Range(0, npcs.Length).Select(k => (bool)G(npcs.GetValue(k), "active")).ToArray();
        string failure = null, dbg = null;
        announceKeys.Clear(); progressionEvents.Clear(); chatTexts.Clear();
        try { wg.GetMethod(unspawn ? "UnspawnHomelessNPC" : "SpawnHomelessNPC", F).Invoke(null, null); }
        catch (TargetInvocationException e) { failure = e.InnerException.GetType().Name; dbg = Dbg(e.InnerException); }
        object birth = null;
        for (int k = 0; k < npcs.Length; k++)
        {
            var n = npcs.GetValue(k);
            if ((bool)G(n, "active") && !preActive[k])
            {
                var pp = (Microsoft.Xna.Framework.Vector2)G(n, "position");
                birth = new Dictionary<string, object> { ["slot"] = k, ["x"] = Bits(pp.X + (int)G(n, "width") / 2f), ["y"] = Bits(pp.Y + (int)G(n, "height")),
                    ["homeX"] = I(G(n, "homeTileX")), ["homeY"] = I(G(n, "homeTileY")), ["type"] = I(G(n, "type")), ["homelessDespawn"] = (bool)G(n, "homelessDespawn"),
                    ["homeless"] = (bool)G(n, "homeless"), ["direction"] = I(G(n, "direction")), ["netUpdate"] = (bool)G(n, "netUpdate"), ["life"] = I(G(n, "life")) };
            }
        }
        var after = new List<object>();
        for (int k = 0; k < idx; k++) { var n = npcs.GetValue(k); after.Add(new object[] { (bool)G(n, "active"), I(G(n, "life")) }); }
        var room = new Dictionary<string, object>();
        foreach (var rn in RoomN) { var v = GS(wg, rn); room[rn] = v is bool ? v : (object)Convert.ToInt32(v); }
        var postFull = Enumerable.Range(0, npcs.Length).Where(k => (bool)G(npcs.GetValue(k), "active")).Select(k =>
        {
            var n = npcs.GetValue(k);
            return (object)new object[] { k, I(G(n, "type")), I(G(n, "homeTileX")), I(G(n, "homeTileY")), (bool)G(n, "homeless"), (bool)G(n, "homelessDespawn"), I(G(n, "direction")), I(G(n, "life")), I(G(n, "housingCategory")) };
        }).ToArray();
        return new Dictionary<string, object> { ["failure"] = failure, ["dbg"] = dbg, ["birth"] = birth, ["room"] = room, ["drawsFromSeed"] = DrawsFromSeed(I(c["seed"])),
            ["timeout"] = I(GS(wg, "homelessSpawnTimeout")), ["postFull"] = postFull, ["bestX"] = I(GS(wg, "bestX")), ["bestY"] = I(GS(wg, "bestY")), ["rng"] = Hash(GS(main, "rand")), ["after"] = after,
            ["announce"] = announceKeys.ToArray(), ["events"] = progressionEvents.ToArray() };
    }
}
