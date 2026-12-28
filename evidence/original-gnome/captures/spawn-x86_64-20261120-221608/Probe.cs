using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Microsoft.Xna.Framework;

// OriginalGnome leafkit probe (Mono host, unmodified 1.4.5.8 except the recording-only Patch.cs hooks).
// kind "spawn" (stage 1): Spawner.SetSpawnFlags + SetSpawnFlagsForChosenTile, then ONE real SpawnAnNPC(x, y, tile, wall,
//   false, 0) on a declared 400x600 world; Patch.cs records Main.rand at IL_74f1 (tag 1, gnome decisions entry) and at
//   IL_75e4 (tag 2, no gnome born -> return). Births (slot order), entry/after random tables are logged.
static partial class Probe
{
    const bool NeedsWorldInit = true;

    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }

    // ---------------- recorder called by the Cecil hooks ----------------
    static List<object> points = new List<object>();
    public static void CapturePoint(int tag) { points.Add(new Dictionary<string, object> { ["tag"] = tag, ["random"] = Rng() }); }

    static Type main, npcT, playerT, spawnerT, tileT;
    static object Rng()
    {
        var r = Field(main, "rand").GetValue(null);
        return new Dictionary<string, object> { ["table"] = ((int[])G(r, "SeedArray")).Select(v => (object)(long)v).ToList(), ["index"] = Convert.ToInt32(G(r, "inext")) };
    }
    static object SG(Type t, string n) => Field(t, n).GetValue(null);
    static void SS(Type t, string n, object v) => Field(t, n).SetValue(null, v);
    static object Inv(Type t, object o, string n, params object[] a) => t.InvokeMember(n, F | BindingFlags.InvokeMethod | BindingFlags.OptionalParamBinding, null, o, a);
    static object Mk(Type t) => Activator.CreateInstance(t, true);

    // ---------------- spawn world (identical to the stage-1 GnomeProbe world) ----------------
    const int SW = 400, SH = 600, Ground = 150;
    static Array tiles;
    static bool ready;
    static object GTile(int x, int y) => tiles.GetValue(x, y);
    static void Put(int x, int y, int type, int wall = 0) { var t = GTile(x, y); Inv(tileT, t, "active", true); S(t, "type", (ushort)type); S(t, "wall", (ushort)wall); }
    static int GroundAt(int x) => x >= 300 && x < 390 ? 180 : x >= 100 && x < 160 ? 230 : Ground;

    static void Ready()
    {
        if (ready) return;
        main = T("Terraria.Main"); npcT = T("Terraria.NPC"); playerT = T("Terraria.Player"); spawnerT = T("Terraria.NPC+Spawner"); tileT = T("Terraria.Tile");
        Inv(main, null, "Initialize_TileAndNPCData2");
        SS(main, "myPlayer", 0); SS(main, "netMode", 0);
        SS(main, "dedServ", true); Inv(T("Terraria.Lighting"), null, "Initialize");
        // texture-free static init (LegacyNPCProfile loads head textures unless dedServ; NewNPC touches TownNPCProfiles)
        System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle);
        SS(main, "dedServ", false);
        SS(main, "gameMenu", false);
        SS(npcT, "savedBartender", true); SS(npcT, "savedAngler", true); SS(npcT, "downedBoss3", false);
        SS(main, "maxTilesX", SW); SS(main, "maxTilesY", SH); SS(main, "worldSurface", 200d); SS(main, "rockLayer", 300d);
        tiles = Array.CreateInstance(tileT, SW, SH);
        for (int x = 0; x < SW; x++) for (int y = 0; y < SH; y++) tiles.SetValue(Mk(tileT), x, y);
        SS(main, "tile", tiles);
        for (int x = 0; x < SW; x++) { int g = GroundAt(x); Put(x, g, 2); for (int y = g + 1; y < SH; y++) Put(x, y, 0); }
        ClearNpcs();
        var projs = (Array)SG(main, "projectile"); for (int i = 0; i < projs.Length; i++) { var q = Mk(T("Terraria.Projectile")); S(q, "whoAmI", i); projs.SetValue(q, i); }
        var pls = (Array)SG(main, "player"); for (int i = 0; i < pls.Length; i++) { var q = Mk(playerT); S(q, "whoAmI", i); pls.SetValue(q, i); }
        ready = true;
    }

    static void ClearNpcs()
    {
        Array.Clear((int[])SG(npcT, "spawnSlotProtected"), 0, ((int[])SG(npcT, "spawnSlotProtected")).Length);
        var a = (Array)SG(main, "npc"); for (int i = 0; i < a.Length; i++) { var n = Mk(npcT); S(n, "whoAmI", i); a.SetValue(n, i); }
    }

    static List<object> Npcs()
    {
        var a = (Array)SG(main, "npc"); var l = new List<object>();
        for (int i = 0; i < a.Length; i++)
        {
            var n = a.GetValue(i); if (!(bool)G(n, "active")) continue;
            var p = (Vector2)G(n, "position"); int w = (int)G(n, "width"), h = (int)G(n, "height"); var ai = (float[])G(n, "ai");
            l.Add(new Dictionary<string, object> {
                ["slot"] = i, ["type"] = (int)G(n, "type"), ["netID"] = (int)G(n, "netID"), ["position"] = new List<object> { (long)Bits(p.X), (long)Bits(p.Y) },
                ["width"] = w, ["height"] = h, ["ai2"] = (long)Bits(ai[2]), ["target"] = (int)G(n, "target"), ["life"] = (int)G(n, "life"), ["lifeMax"] = (int)G(n, "lifeMax"),
                ["damage"] = (int)G(n, "damage"), ["defense"] = (int)G(n, "defense"), ["aiStyle"] = (int)G(n, "aiStyle"), ["knockBackResist"] = (long)Bits((float)G(n, "knockBackResist")),
                ["rarity"] = (int)G(n, "rarity"), ["scale"] = (long)Bits((float)G(n, "scale")), ["alpha"] = (int)G(n, "alpha"), ["value"] = (long)Bits((float)G(n, "value")),
                ["npcSlots"] = (long)Bits((float)G(n, "npcSlots")), ["direction"] = (int)G(n, "direction"), ["spriteDirection"] = (int)G(n, "spriteDirection"), ["timeLeft"] = (int)G(n, "timeLeft") });
        }
        return l;
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        Ready();
        switch ((string)c["kind"]) { case "spawn": return Spawn(c); default: throw new ArgumentException("kind " + c["kind"]); }
    }

    static Dictionary<string, object> Spawn(Dictionary<string, object> c)
    {
        var st = (Dictionary<string, object>)c["statics"];
        ClearNpcs();
        SS(main, "moonPhase", I(st["moonPhase"])); SS(main, "raining", B(st["raining"])); SS(main, "windSpeedTarget", F32(st["windSpeedTarget"]));
        SS(main, "bloodMoon", B(st["bloodMoon"])); SS(main, "halloween", false); SS(main, "xMas", false);
        main.GetProperty("GameMode", F).SetValue(null, B(st["expert"]) ? 1 : 0);
        SS(npcT, "fireFlyChance", I(st["fireFlyChance"])); SS(npcT, "fireFlyMultiple", I(st["fireFlyMultiple"])); SS(spawnerT, "fairyLog", B(st["fairyLog"]));
        SS(T("Terraria.Main+CurrentFrameFlags"), "ActivePlayersCount", 1);
        bool day = B(c["day"]); SS(main, "dayTime", day); SS(main, "time", day ? 27000d : 3600d);
        points = new List<object>();
        int gnomes = I(c["gnomes"]);
        { var arr = (Array)SG(main, "npc"); for (int g = 0; g < gnomes; g++) { var gn = arr.GetValue(100 + g); S(gn, "active", true); S(gn, "type", 624); S(gn, "netID", 624); } }
        int x = I(c["x"]), tileType = I(c["tileType"]), wallAtTile = I(c["wallAtTile"]), playerWall = I(c["playerWall"]), zone = I(c["zone"]);
        float luck = F32(c["luck"]);
        int gy = GroundAt(x); Put(x, gy, tileType, wallAtTile);
        int px = x < 300 ? x + 60 : x - 120; var pt = GTile(px, Ground - 2); S(pt, "wall", (ushort)playerWall);
        var p = Mk(playerT); S(p, "active", true); S(p, "whoAmI", 0); S(p, "position", new Vector2(px * 16 + 8 - 10, (Ground - 2) * 16 + 8 - 21));
        S(p, "luck", luck); S(p, "statLifeMax", 100); S(p, "statLifeMax2", 100);
        if (zone == 1) Inv(playerT, p, "set_ZoneCorrupt", true); if (zone == 2) Inv(playerT, p, "set_ZoneCrimson", true);
        ((Array)SG(main, "player")).SetValue(p, 0);
        var r = New(T("Terraria.Utilities.UnifiedRandom"), I(c["seed"])); int burn = I(c["burn"]);
        for (int k = 0; k < burn; k++) Inv(r.GetType(), r, "Next");
        SS(main, "rand", r);
        var sp = Mk(spawnerT);
        var o = new Dictionary<string, object>();
        try
        {
            Inv(spawnerT, sp, "SetSpawnFlags", p); Inv(spawnerT, sp, "SetSpawnFlagsForChosenTile", x, gy, gy, tileType, wallAtTile); S(sp, "spawnFriendly", false);
            o["fields"] = new Dictionary<string, object> {
                ["luck"] = (long)Bits((float)G(sp, "luck")), ["waterTile"] = (bool)G(sp, "waterTile"), ["livingTree"] = (bool)G(sp, "livingTree"),
                ["zoneCorrupt"] = (bool)G(sp, "ZoneCorrupt"), ["zoneCrimson"] = (bool)G(sp, "ZoneCrimson"), ["expert"] = (bool)Inv(main, null, "get_expertMode"),
                ["worldSurface"] = (long)Bits((double)SG(main, "worldSurface")), ["wallAtTile"] = (int)(ushort)G(GTile(x, gy), "wall"), ["bloodMoon"] = (bool)SG(main, "bloodMoon"),
                ["eclipse"] = (bool)SG(main, "eclipse"), ["remixWorld"] = (bool)SG(main, "remixWorld") };
            o["y"] = gy;
            o["entry"] = Rng(); o["before"] = Npcs();
            Inv(spawnerT, sp, "SpawnAnNPC", x, gy, tileType, wallAtTile, false, 0);
            o["births"] = Npcs(); o["after"] = Rng(); o["points"] = points;
        }
        finally { Put(x, gy, 2, 0); S(pt, "wall", (ushort)0); }
        return o;
    }
}
