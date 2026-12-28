using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Microsoft.Xna.Framework;

// OriginalGnome leafkit probe (Mono host, unmodified 1.4.5.8 except the recording-only Patch.cs hooks).
// kind "spawn" (stage 1): Spawner.SetSpawnFlags + SetSpawnFlagsForChosenTile, then ONE real SpawnAnNPC(x, y, tile, wall,
//   false, 0) on a declared 400x600 world; Patch.cs records Main.rand at IL_74f1 (tag 1, gnome decisions entry) and at
//   IL_75e4 (tag 2, no gnome born -> return). Births (slot order), entry/after random tables are logged.
// kinds "meta" and "ai" (stage 2, AI_003 for NPC 624 + FindFrame): see stage2/AI-CORPUS.md. Each "ai" case rebuilds
//   the whole 512x600 world, NPC/dust/gore/item arrays and player 0, births NPC 624 with NewNPC at a declared Bottom and
//   calls the real NPC.UpdateNPC(slot) `ticks` times, logging per-tick observed-field diffs, Main.rand and new dust.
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
        switch ((string)c["kind"]) { case "spawn": return Spawn(c); case "meta": return AiMeta(c); case "ai": return AiRun(c); default: throw new ArgumentException("kind " + c["kind"]); }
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

// =====================================================================================================================
// Stage 2 (kinds "meta" / "ai"). Names are prefixed Ai* to stay clear of the shared Fixtures.cs helpers.
static partial class Probe
{
    const int AW = 512, AH = 600;
    static Type dustT;
    static bool aiInit;

    static void AiInitOnce()
    {
        if (aiInit) return; aiInit = true;
        dustT = T("Terraria.Dust");
        foreach (var n in new[] { "dust", "gore", "item", "combatText" })
        {
            var a = (Array)SG(main, n); var et = a.GetType().GetElementType();
            for (int i = 0; i < a.Length; i++) a.SetValue(Mk(et), i);
        }
        SS(main, "BestiaryTracker", Mk(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
        Inv(T("Terraria.ObjectData.TileObjectData"), null, "Initialize");   // TileObject.CanPlace / PlaceTile(567)
        Inv(T("Terraria.ID.ContentSamples"), null, "Initialize");           // bestiary credit ids (RegisterKill)
        // empty BestiaryDB: NPCKillsTracker.RegisterKill -> TryGrantingBestiary100PercentAchievement -> GetBestiaryProgressReport
        // only iterates it (the full populator needs NPC names/item DBs and is not part of the gnome AI)
        SS(main, "BestiaryDB", Mk(T("Terraria.GameContent.Bestiary.BestiaryDatabase")));
    }

    static void AiTexture(int w, int h)
    {
        var ta = T("Terraria.GameContent.TextureAssets"); var field = Field(ta, "Npc"); var arr = (Array)field.GetValue(null);
        if (arr == null) { arr = Array.CreateInstance(field.FieldType.GetElementType(), I(SG(T("Terraria.ID.NPCID"), "Count"))); field.SetValue(null, arr); }
        var assetType = field.FieldType.GetElementType();
        var tex = (Microsoft.Xna.Framework.Graphics.Texture2D)System.Runtime.Serialization.FormatterServices.GetUninitializedObject(typeof(Microsoft.Xna.Framework.Graphics.Texture2D));
        GC.SuppressFinalize(tex);
        S(tex, "<Width>k__BackingField", w); S(tex, "<Height>k__BackingField", h);
        var a = New(assetType, "Images/NPC_624"); assetType.GetProperty("Value", F).SetValue(a, tex);
        var st = assetType.GetProperty("State", F); st.SetValue(a, Enum.Parse(st.PropertyType, "Loaded")); arr.SetValue(a, 624);
    }


    static void AiSolid(int x, int y, bool on = true) { var t = tiles.GetValue(x, y); Inv(tileT, t, "active", on); S(t, "type", (ushort)0); }

    /// Declared terrain (AI-CORPUS.md; identical generator in Replay.lean `world`).
    static void AiTerrain(string name, int floor, int wall, int slopeX, int slopeY)
    {
        tiles = Array.CreateInstance(tileT, AW, AH);
        for (int x = 0; x < AW; x++) for (int y = 0; y < AH; y++) tiles.SetValue(Mk(tileT), x, y);
        SS(main, "tile", tiles);
        for (int x = 0; x < AW; x++) for (int y = floor; y < AH; y++)
            if (!(name == "cliff" && x >= 247 && x < 260 && y < floor + 30)) AiSolid(x, y);
        if (wall != 0) for (int x = 200; x < 300; x++) for (int y = 100; y < floor; y++) S(tiles.GetValue(x, y), "wall", (ushort)wall);
        switch (name)
        {
            case "flat": case "cliff": break;
            case "step": AiSolid(248, floor - 1); AiSolid(249, floor - 1); break;
            case "half": AiSolid(248, floor - 1); Inv(tileT, tiles.GetValue(248, floor - 1), "halfBrick", true); break;
            case "low": AiSolid(248, floor - 2); AiSolid(248, floor - 1); break;
            case "wall": for (int y = floor - 8; y < floor; y++) AiSolid(248, y); break;
            case "cave": for (int y = floor - 8; y < floor; y++) AiSolid(248, y); for (int x = 220; x < 248; x++) AiSolid(x, floor - 8); break;
            case "halfstep": AiSolid(248, floor - 1); Inv(tileT, tiles.GetValue(248, floor - 1), "halfBrick", true);
                for (int x = 249; x < 251; x++) { AiSolid(x, floor - 2); AiSolid(x, floor - 1); } break;
            case "pillar": for (int y = floor - 20; y < floor; y++) AiSolid(262, y); break;
            case "bslope": Inv(tileT, tiles.GetValue(slopeX, slopeY), "slope", (byte)3); break;
            case "torch": { var t = tiles.GetValue(slopeX, slopeY); Inv(tileT, t, "active", true); S(t, "type", (ushort)4); break; }
            default: throw new ArgumentException("terrain " + name);
        }
    }

    static readonly HashSet<string> AiObserved = new HashSet<string>(new[] {
        "type","netID","active","position","velocity","oldPosition","oldVelocity","width","height","direction","directionY","oldDirection",
        "oldDirectionY","spriteDirection","target","oldTarget","targetRect","ai","localAI","collideX","collideY","wet","life","lifeMax","damage",
        "defDamage","defense","defDefense","color","value","knockBackResist","alpha","npcSlots","timeLeft","scale","rotation","gfxOffY","stepSpeed",
        "stairFall","soundDelay","aiAction","justHit","netUpdate","despawnEncouraged","frame","frameCounter","lastInteraction","noGravity",
        "noTileCollide","wetCount","lavaWet","honeyWet","shimmerWet","immune","aiStyle","friendly","boss","townNPC","playerInteraction" });

    static object AiV(Vector2 v) => new object[] { Bits(v.X), Bits(v.Y) };
    static Dictionary<string, object> AiBody(object n, bool full)
    {
        var d = new Dictionary<string, object>();
        foreach (var f in n.GetType().GetFields(F).Where(f => !f.IsStatic && (full || AiObserved.Contains(f.Name))).OrderBy(f => f.Name, StringComparer.Ordinal))
        {
            object v = f.GetValue(n);
            if (v is float x) d[f.Name] = Bits(x);
            else if (v is double y) d[f.Name] = Bits(y);
            else if (v is Vector2 p) d[f.Name] = AiV(p);
            else if (v is Rectangle z) d[f.Name] = new object[] { z.X, z.Y, z.Width, z.Height };
            else if (v is Color c) d[f.Name] = new object[] { (int)c.R, (int)c.G, (int)c.B, (int)c.A };
            else if (v is float[] af) d[f.Name] = af.Select(q => (object)Bits(q)).ToArray();
            else if (v is int[] ai) d[f.Name] = ai.Select(q => (object)q).ToArray();
            else if (v is bool[] ab) d[f.Name] = ab.Select(q => (object)q).ToArray();
            else if (v is int || v is bool || v is byte || v is short || v is ushort || v is string) d[f.Name] = v;
        }
        return d;
    }

    static object AiPlayerState(object p) => new Dictionary<string, object>
    {
        ["active"] = G(p, "active"), ["dead"] = G(p, "dead"), ["ghost"] = G(p, "ghost"), ["position"] = AiV((Vector2)G(p, "position")),
        ["width"] = G(p, "width"), ["height"] = G(p, "height"), ["aggro"] = G(p, "aggro"), ["itemAnimation"] = G(p, "itemAnimation"),
        ["npcTypeNoAggro"] = null
    };

    static object[] AiTileRow(int x, int y)
    {
        var t = tiles.GetValue(x, y);
        return new object[] { x, y, (bool)Inv(tileT, t, "active"), (int)(ushort)G(t, "type"), (int)(short)G(t, "frameX"), (int)(short)G(t, "frameY"),
            (int)(byte)Inv(tileT, t, "slope"), (bool)Inv(tileT, t, "halfBrick"), (int)(ushort)G(t, "wall"), (int)(byte)G(t, "liquid") };
    }

    static Dictionary<string, object> AiMeta(Dictionary<string, object> c)
    {
        AiInitOnce();
        var tex = (Dictionary<string, object>)c["texture"];
        AiTexture(I(tex["width"]), I(tex["height"]));
        var aw = (bool[])SG(T("Terraria.ID.WallID+Sets"), "AllowsWind");
        var n = Mk(npcT); Inv(npcT, n, "SetDefaults", 624);
        var npcAsset = ((Array)SG(T("Terraria.GameContent.TextureAssets"), "Npc")).GetValue(624);
        return new Dictionary<string, object> {
            ["allowsWind"] = Enumerable.Range(0, aw.Length).Where(i => aw[i]).Select(i => (object)i).ToArray(), ["wallCount"] = aw.Length,
            ["frameCount"] = ((int[])SG(main, "npcFrameCount"))[624], ["textureInstalled"] = new object[] { I(tex["width"]), I(tex["height"]), tex["sha256"] },
            ["bannerId"] = Inv(npcT, n, "BannerID"), ["tileSolid567"] = ((bool[])SG(main, "tileSolid"))[567], ["tileFrameImportant567"] = ((bool[])SG(main, "tileFrameImportant"))[567],
            ["tileCut4"] = ((bool[])SG(main, "tileCut"))[4], ["tileSolid4"] = ((bool[])SG(main, "tileSolid"))[4] };
    }

    static Dictionary<string, object> AiRun(Dictionary<string, object> c)
    {
        AiInitOnce();
        var o = new Dictionary<string, object>();
        var frames = new List<object>();
        int tick = -1;
        try
        {
            var tex = (List<object>)c["tex"]; AiTexture(I(tex[0]), I(tex[1]));
            // every scene field is explicit in the case (gen_cases_ai.py); no probe-side defaults
            int floor = I(c["floor"]), surface = I(c["surface"]), wall = I(c["wall"]);
            bool remix = B(c["remix"]), day = B(c["day"]);
            int npcX = I(c["npcX"]), npcY = I(c["npcY"]), playerX = I(c["playerX"]), playerY = I(c["playerY"]);
            int slopeX = c.ContainsKey("slopeX") ? I(c["slopeX"]) : -1, slopeY = c.ContainsKey("slopeY") ? I(c["slopeY"]) : -1;
            SS(main, "maxTilesX", AW); SS(main, "maxTilesY", AH);
            SS(main, "leftWorld", 0f); SS(main, "rightWorld", AW * 16f); SS(main, "topWorld", 0f); SS(main, "bottomWorld", AH * 16f);
            SS(main, "worldSurface", (double)surface); SS(main, "rockLayer", 300d); SS(main, "remixWorld", remix);
            SS(main, "dayTime", day); SS(main, "time", 10000d); SS(main, "netMode", 0); SS(main, "gameMenu", false); SS(main, "myPlayer", 0);
            SS(main, "eclipse", false); SS(main, "bloodMoon", false); SS(main, "snowMoon", false); SS(main, "pumpkinMoon", false); SS(main, "slimeRain", false); SS(main, "invasionType", 0);
            main.GetProperty("GameMode", F).SetValue(null, 0);
            SS(main, "screenPosition", new Vector2(3400, 1900)); SS(main, "screenWidth", 1120); SS(main, "screenHeight", 704);
            AiTerrain((string)c["terrain"], floor, wall, slopeX, slopeY);
            SS(main, "Map", New(T("Terraria.Map.WorldMap"), AW, AH));
            ClearNpcs();
            var dusts = (Array)SG(main, "dust"); for (int i = 0; i < dusts.Length; i++) { var d = Mk(dustT); S(d, "dustIndex", i); dusts.SetValue(d, i); }
            foreach (var nm in new[] { "gore", "item", "combatText" }) { var a = (Array)SG(main, nm); var et = a.GetType().GetElementType(); for (int i = 0; i < a.Length; i++) a.SetValue(Mk(et), i); }
            var pls = (Array)SG(main, "player"); for (int i = 0; i < pls.Length; i++) { var q = Mk(playerT); S(q, "whoAmI", i); pls.SetValue(q, i); }
            var p = pls.GetValue(0);
            S(p, "active", true); S(p, "dead", false); S(p, "ghost", false); S(p, "width", 20); S(p, "height", 42);
            S(p, "position", new Vector2(playerX, playerY)); S(p, "statLife", 100); S(p, "statLifeMax", 100); S(p, "statLifeMax2", 100);
            SS(main, "BestiaryTracker", Mk(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
            var bannerT = T("Terraria.GameContent.BannerSystem"); var kc = (int[])SG(bannerT, "killCount"); Array.Clear(kc, 0, kc.Length);
            SS(main, "rand", New(T("Terraria.Utilities.UnifiedRandom"), I(c["seed"])));
            int slot = (int)Inv(npcT, null, "NewNPC", null, npcX, npcY, 624, 0, 0f, 0f, 0f, 0f, 255);
            var n = ((Array)SG(main, "npc")).GetValue(slot);
            var birth = AiBody(n, true);
            o["slot"] = slot; o["birth"] = birth; o["player"] = AiPlayerState(p); o["rng"] = Rng();
            var events = c.ContainsKey("events") ? (Dictionary<string, object>)c["events"] : new Dictionary<string, object>();
            int ticks = I(c["ticks"]);
            var prev = new Dictionary<string, string>();
            foreach (var kv in AiBody(n, false)) prev[kv.Key] = Json.Write(kv.Value);
            var dustWas = new bool[dusts.Length];
            for (tick = 0; tick < ticks; tick++)
            {
                if (events.ContainsKey(tick.ToString()))
                {
                    var ev = ((string)events[tick.ToString()]).Split(':');
                    switch (ev[0])
                    {
                        case "day": SS(main, "dayTime", true); break;
                        case "night": SS(main, "dayTime", false); break;
                        case "playerAt": S(p, "position", new Vector2(int.Parse(ev[1]), int.Parse(ev[2]))); break;
                        case "playerDead": S(p, "dead", true); break;
                        case "hit": S(n, "justHit", true); S(n, "velocity", new Vector2(-3, -2)); S(n, "life", 20); break;
                        default: throw new ArgumentException("event " + ev[0]);
                    }
                }
                bool wasActive = (bool)G(n, "active");
                var ctr = (Vector2)Inv(npcT, n, "get_Center"); var bot = (Vector2)Inv(npcT, n, "get_Bottom");
                int cx = (int)(ctr.X / 16), by = (int)(bot.Y / 16);
                var win = new List<object[]>();
                for (int x = cx - 2; x <= cx + 2; x++) for (int y = by - 4; y <= by + 1; y++) if (x >= 0 && y >= 0 && x < AW && y < AH) win.Add(AiTileRow(x, y));
                for (int i = 0; i < dusts.Length; i++) dustWas[i] = (bool)G(dusts.GetValue(i), "active");
                Inv(npcT, n, "UpdateNPC", slot);
                var body = AiBody(n, false); var diff = new Dictionary<string, object>();
                foreach (var kv in body) { var j = Json.Write(kv.Value); string old; if (!prev.TryGetValue(kv.Key, out old) || old != j) { diff[kv.Key] = kv.Value; prev[kv.Key] = j; } }
                var r = SG(main, "rand"); var table = (int[])G(r, "SeedArray"); uint sum = 0; foreach (var v in table) sum = unchecked(sum * 31 + (uint)v);
                int dcount = 0; var nd = new List<object>();
                for (int i = 0; i < dusts.Length; i++)
                {
                    var d = dusts.GetValue(i); if (!(bool)G(d, "active")) continue; dcount++;
                    if (dustWas[i]) continue;
                    var pos = (Vector2)G(d, "position"); var vel = (Vector2)G(d, "velocity"); var col = (Color)G(d, "color"); var fr = (Rectangle)G(d, "frame");
                    nd.Add(new object[] { i, G(d, "type"), Bits(pos.X), Bits(pos.Y), Bits(vel.X), Bits(vel.Y), Bits((float)G(d, "scale")), G(d, "alpha"),
                        new object[] { (int)col.R, (int)col.G, (int)col.B, (int)col.A }, G(d, "noGravity"), fr.X, fr.Y });
                }
                var f = new Dictionary<string, object> { ["b"] = diff, ["ri"] = G(r, "inext"), ["rs"] = (long)sum, ["d"] = dcount };
                if (nd.Count > 0) f["nd"] = nd;
                var tl = new List<object>();
                foreach (var w in win) { var now = AiTileRow((int)w[0], (int)w[1]); if (Json.Write(now) != Json.Write(w)) tl.Add(now); }
                if (tl.Count > 0 || (wasActive && !(bool)G(n, "active"))) f["tl"] = tl;
                if (tick % 100 == 99 || tick == ticks - 1) f["rt"] = table.ToArray();
                frames.Add(f);
            }
            var banner = (int)Inv(npcT, n, "BannerID");
            int bidx = (int)Inv(bannerT, null, "NPCtoBanner", banner);
            o["bannerId"] = banner; o["bannerIndex"] = bidx; o["killCount"] = bidx > 0 ? kc[bidx] : 0;
            var kills = G(SG(main, "BestiaryTracker"), "Kills");
            o["bestiaryKills"] = Inv(kills.GetType(), kills, "GetKillCount", n);
        }
        catch (TargetInvocationException e)
        {
            o["throws"] = e.InnerException.GetType().FullName + ": " + e.InnerException.Message; o["throwsTick"] = tick;
            o["throwsAt"] = string.Join(" | ", (e.InnerException.StackTrace ?? "").Split(new[] { (char)10 }, StringSplitOptions.RemoveEmptyEntries).Take(6).Select(s => s.Trim()));
        }
        o["frames"] = frames;
        return o;
    }
}
