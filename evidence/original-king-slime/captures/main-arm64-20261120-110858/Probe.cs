using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

// King Slime leaf probe (leafkit, shipped macOS Mono). One case = one declared scenario:
//   summon  : Player.SummonItemCheck + Player.ItemCheck_UseBossSpawners(item 560)
//   rain    : NPC.DoDeathEvents_AdvanceSlimeRain(player) for a slime killed during slime rain (natural spawn)
//   surface : NPC.SpawnOnPlayer(0, 50) (the callee of the surface outer-third spawn in Spawner.SpawnAnNPC)
//   fight   : NPC.SpawnOnPlayer(0, 50), then per tick scripted life changes / checkDead, NPC.UpdateProtectedSpawnSlots,
//             Main.UpdateWorld_NPCs (King Slime and its Blue Slimes)
//   loot    : NPC.NewNPC(50) + NPC.checkDead with life 0, varied seed / luck / needs / unlocked town slime
// Output: "trace" = text lines (floats as IEEE bits) that Replay.lean regenerates. Every original method body runs
// unchanged; resources are projected (uninitialized Main, texture-size metadata, no audio device, no GPU).
static partial class Probe
{
    const bool NeedsWorldInit = false;   // the probe does its own (larger) world bootstrap below

    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }

    static Type main, npc, random; static object instance, player0;
    const int W = 1000, H = 600, Floor = 250;
    static object Call(Type t, object o, string n, params object[] a)
    {
        try { return t.InvokeMember(n, F | BindingFlags.InvokeMethod | BindingFlags.OptionalParamBinding, null, o, a); }
        catch (TargetInvocationException e) when (e.InnerException != null) { throw new TargetInvocationException(e.InnerException); }
    }
    static object G(Type t, string n) => Field(t, n).GetValue(null);
    static void S(Type t, string n, object v) => Field(t, n).SetValue(null, v);
    static object P(object o, string n) => o.GetType().GetProperty(n, F).GetValue(o, null);
    static Array A(string n) => (Array)G(main, n);
    static void Fill(string n) { var a = A(n); for (int i = 0; i < a.Length; i++) a.SetValue(New(a.GetType().GetElementType()), i); }
    static object Uninit(Type t) { var o = FormatterServices.GetUninitializedObject(t); GC.SuppressFinalize(o); return o; }
    static string b01(object v) => (bool)v ? "1" : "0";
    static string fb(float x) => Bits(x).ToString();
    static string V(Vector2 v) => fb(v.X) + " " + fb(v.Y);

    // ---------- bootstrap ----------
    static void Assets(string path)
    {
        var rf = Field(main, "Assets"); var rt = rf.FieldType.Assembly.GetType("ReLogic.Content.AssetRepository", true);
        var repo = New(rt, null, null, false);
        var request = rt.GetMethods(F).Single(m => m.Name == "Request" && m.IsGenericMethodDefinition && m.GetParameters().Length == 2).MakeGenericMethod(typeof(Texture2D));
        var mode = Enum.ToObject(request.GetParameters()[1].ParameterType, 0);
        var npcs = (Array)G(T("Terraria.GameContent.TextureAssets"), "Npc"); var gores = (Array)G(T("Terraria.GameContent.TextureAssets"), "Gore");
        // texture-metadata.json: {"Images/NPC_4": {"width":110,"height":996,...}, ...}; tiny line-based reader
        foreach (var line in File.ReadAllLines(path))
        {
            var l = line.Trim(); if (!l.StartsWith("\"Images/")) continue;
            var name = l.Substring(1, l.IndexOf('"', 1) - 1);
            int Num(string key) { int k = l.IndexOf("\"" + key + "\":"); int s = k + key.Length + 3; int e = s; while (e < l.Length && char.IsDigit(l[e])) e++; return int.Parse(l.Substring(s, e - s)); }
            var asset = request.Invoke(repo, new[] { (object)name, mode });
            var tex = (Texture2D)Uninit(typeof(Texture2D));
            S(tex, "<Width>k__BackingField", Num("width")); S(tex, "<Height>k__BackingField", Num("height"));
            asset.GetType().GetProperty("Value", F).SetValue(asset, tex, null);
            var state = asset.GetType().GetProperty("State", F); state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"), null);
            if (name.StartsWith("Images/NPC_") && int.TryParse(name.Substring(11), out int id)) npcs.SetValue(asset, id);
            if (name.StartsWith("Images/Gore_") && int.TryParse(name.Substring(12), out int gore)) gores.SetValue(asset, gore);
        }
        rf.SetValue(null, repo);
    }
    static void Font()
    {
        var ft = Field(main, "Assets").FieldType.Assembly.GetType("ReLogic.Graphics.DynamicSpriteFont", true);
        var font = New(ft, 0f, 18, 'x'); var glyphType = Field(ft, "_defaultCharacterData").FieldType; var glyph = Uninit(glyphType);
        foreach (var f in glyphType.GetFields(F).Where(f => !f.IsStatic)) { if (f.FieldType == typeof(Rectangle)) f.SetValue(glyph, new Rectangle(0, 0, 8, 16)); if (f.FieldType == typeof(Vector3)) f.SetValue(glyph, new Vector3(0, 8, 0)); }
        S(font, "_defaultCharacterData", glyph); S(font, "_spriteCharacters", Array.CreateInstance(glyphType, 0));
        var fonts = T("Terraria.GameContent.FontAssets"); var af = Field(fonts, "MouseText"); var asset = New(af.FieldType, "Declared/MonospaceFixture");
        asset.GetType().GetProperty("Value", F).SetValue(asset, font, null); var state = asset.GetType().GetProperty("State", F); state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"), null);
        af.SetValue(null, asset); S(fonts, "ItemStack", asset);
        var texts = Array.CreateInstance(af.FieldType, 5); for (int i = 0; i < 5; i++) texts.SetValue(asset, i); S(fonts, "CombatText", texts); S(fonts, "DeathText", asset);
    }
    static bool ready;
    static void Init(string metadata, string runDir)
    {
        main = T("Terraria.Main"); npc = T("Terraria.NPC"); random = T("Terraria.Utilities.UnifiedRandom");
        Directory.CreateDirectory(Path.Combine(runDir, "save")); S(T("Terraria.Program"), "SavePath", Path.Combine(runDir, "save"));
        instance = Uninit(main); S(main, "instance", instance);
        S(main, "dedServ", true); S(main, "rand", New(random, 42));
        Call(main, null, "Initialize_TileAndNPCData1"); Call(main, null, "Initialize_TileAndNPCData2"); Assets(metadata);
        S(main, "maxTilesX", W); S(main, "maxTilesY", H); S(main, "leftWorld", 0f); S(main, "rightWorld", W * 16f); S(main, "topWorld", 0f); S(main, "bottomWorld", H * 16f);
        S(main, "worldSurface", 300d); S(main, "rockLayer", 400d); S(main, "netMode", 0); S(main, "gameMenu", false); S(main, "ignoreErrors", false); S(main, "myPlayer", 0);
        S(main, "screenWidth", 1920); S(main, "screenHeight", 1080); S(main, "dayTime", false); S(main, "time", 10000d); S(main, "hardMode", false); S(main, "halloween", false); S(main, "xMas", false);
        var tt = T("Terraria.Tile"); var tiles = Array.CreateInstance(tt, W, H); var active = tt.GetMethod("active", F, null, new[] { typeof(bool) }, null);
        for (int x = 0; x < W; x++) for (int y = 0; y < H; y++) { var tile = New(tt); if (y >= Floor) { active.Invoke(tile, new object[] { true }); S(tile, "type", (ushort)0); } tiles.SetValue(tile, x, y); }
        S(main, "tile", tiles); S(main, "Map", New(T("Terraria.Map.WorldMap"), W, H));
        foreach (var name in new[] { "player", "npc", "projectile", "dust", "item", "gore", "combatText" }) Fill(name);
        player0 = A("player").GetValue(0); S(player0, "whoAmI", 0); S(player0, "active", true); S(player0, "width", 20); S(player0, "height", 42);
        S(main, "dedServ", false);
        S(main, "chatMonitor", New(T("Terraria.GameContent.UI.Chat.RemadeChatMonitor")));
        foreach (var name in new[] { "sittingManager", "sleepingManager" }) if (G(main, name) == null) S(main, name, New(Field(main, name).FieldType));
        Font(); S(main, "BestiaryTracker", New(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker"))); S(main, "ShopHelper", New(T("Terraria.GameContent.ShopHelper")));
        Call(T("Terraria.ID.ContentSamples"), null, "Initialize"); var lm = T("Terraria.Localization.LanguageManager"); Call(lm, G(lm, "Instance"), "SetLanguage", 1); Call(T("Terraria.Lang"), null, "InitializeLegacyLocalization");
        var db = New(T("Terraria.GameContent.ItemDropRules.ItemDropDatabase")); S(main, "ItemDropsDB", db); S(main, "ItemDropSolver", New(T("Terraria.GameContent.ItemDropRules.ItemDropResolver"), db)); Call(db.GetType(), db, "Populate");
        var bestiary = New(T("Terraria.GameContent.Bestiary.BestiaryDatabase")); S(main, "BestiaryDB", bestiary); var populator = New(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator")); Call(populator.GetType(), populator, "Populate", bestiary);
        // Main.StopSlimeRain calls SkyManager.Instance.Deactivate("Slime"); the headless host has no loaded skies, so the
        // "Slime" sky is registered as an uninitialized SlimeSky (drawing state only; no gameplay field, no Main.rand use).
        var skyType = T("Terraria.Graphics.Effects.SkyManager"); var sky = G(skyType, "Instance");
        if (sky == null) { sky = New(skyType); S(skyType, "Instance", sky); }
        var effects = (IDictionary)Field(sky.GetType(), "_effects").GetValue(sky);
        if (!effects.Contains("Slime")) effects["Slime"] = Uninit(T("Terraria.GameContent.Skies.SlimeSky"));
        ready = true;
    }

    // ---------- trace lines ----------
    static string Rng() { var r = G(main, "rand"); return "rng " + G(r, "inext") + " " + string.Join(",", ((int[])G(r, "SeedArray"))); }
    static string Npc(object n, int slot)
    {
        var tr = (Rectangle)G(n, "targetRect"); var fr = (Rectangle)G(n, "frame");
        var parts = new List<string> { slot.ToString(), G(n, "type").ToString(), b01(G(n, "active")), V((Vector2)G(n, "position")), V((Vector2)G(n, "velocity")),
            V((Vector2)G(n, "oldPosition")), V((Vector2)G(n, "oldVelocity")), G(n, "direction").ToString(), G(n, "directionY").ToString(), G(n, "oldDirection").ToString(),
            G(n, "oldDirectionY").ToString(), G(n, "spriteDirection").ToString(), G(n, "target").ToString(), G(n, "oldTarget").ToString() };
        parts.AddRange(((float[])G(n, "ai")).Select(fb)); parts.AddRange(((float[])G(n, "localAI")).Select(fb));
        parts.AddRange(new[] { fb((float)G(n, "rotation")), G(n, "life").ToString(), G(n, "lifeMax").ToString(), G(n, "damage").ToString(), G(n, "defense").ToString(),
            G(n, "timeLeft").ToString(), fr.Y.ToString(), Bits((double)G(n, "frameCounter")).ToString(), b01(G(n, "netUpdate")), G(n, "netSpam").ToString(), b01(G(n, "justHit")),
            b01(G(n, "despawnEncouraged")), tr.X.ToString(), tr.Y.ToString(), tr.Width.ToString(), tr.Height.ToString(), b01(G(n, "reflectsProjectiles")),
            G(n, "soundDelay").ToString(), fb((float)G(n, "gfxOffY")), ((int[])G(n, "immune")).Sum().ToString() });
        parts.AddRange(((Vector2[])G(n, "oldPos")).Select(V)); parts.AddRange(((float[])G(n, "oldRot")).Select(fb)); parts.Add(G(n, "targetSetFrame").ToString());
        parts.AddRange(new[] { fb((float)G(n, "scale")), G(n, "width").ToString(), G(n, "height").ToString(), b01(G(n, "hide")), b01(G(n, "dontTakeDamage")), G(n, "aiAction").ToString(),
            b01(G(n, "collideX")), b01(G(n, "collideY")), G(n, "netID").ToString(), fb((float)G(n, "knockBackResist")), G(n, "alpha").ToString(), fb((float)G(n, "stepSpeed")), b01(G(n, "stairFall")) });
        return "npc " + string.Join(" ", parts);
    }
    static IEnumerable<string> Npcs() { for (int i = 0; i < 200; i++) { var n = A("npc").GetValue(i); if ((bool)G(n, "active") || (int)G(n, "type") != 0) yield return Npc(n, i); } }
    static IEnumerable<string> Dusts()
    {
        for (int i = 0; i < 6000; i++)
        {
            var d = A("dust").GetValue(i); if (!(bool)G(d, "active")) continue; var fr = (Rectangle)G(d, "frame");
            yield return "dust " + string.Join(" ", G(d, "dustIndex"), G(d, "type"), V((Vector2)G(d, "position")), V((Vector2)G(d, "velocity")), fb((float)G(d, "scale")), G(d, "alpha"), b01(G(d, "noGravity")), fr.X, fr.Y, fr.Width, fr.Height, fb((float)G(d, "rotation")), ((Color)G(d, "color")).PackedValue);
        }
    }
    static IEnumerable<string> Gores()
    {
        for (int i = 0; i < 600; i++) { var g = A("gore").GetValue(i); if ((bool)G(g, "active")) yield return "gore " + string.Join(" ", i, G(g, "type"), V((Vector2)G(g, "position")), V((Vector2)G(g, "velocity")), fb((float)G(g, "scale"))); }
    }
    static IEnumerable<string> Items()
    {
        var items = A("item");
        for (int i = 0; i < items.Length; i++)
        {
            var it = items.GetValue(i); if (!(bool)P(it, "active")) continue;
            var c = (Vector2)G(it, "position") + new Vector2((int)G(it, "width") / 2, (int)G(it, "height") / 2);
            yield return "item " + string.Join(" ", P(it, "type"), P(it, "stack"), P(it, "prefix"), V(c), V((Vector2)G(it, "velocity")));
        }
    }
    static IEnumerable<string> Chat()
    {
        var monitor = G(main, "chatMonitor"); var msgs = (IEnumerable)G(monitor, "_messages"); var list = new List<string>();
        foreach (var m in msgs) list.Add("chat " + G(m, "OriginalText"));
        Call(monitor.GetType(), monitor, "Clear");
        return list;
    }

    static void Reset(long seed, bool day, double time)
    {
        Array.Clear((int[])G(npc, "spawnSlotProtected"), 0, 200);
        foreach (var name in new[] { "npc", "dust", "gore", "item" }) Fill(name);
        for (int i = 0; i < A("dust").Length; i++) S(A("dust").GetValue(i), "dustIndex", i);
        S(main, "rand", New(random, (int)seed)); S(main, "dayTime", day); S(main, "time", time);
        S(npc, "downedSlimeKing", false); S(npc, "unlockedSlimeBlueSpawn", false); S(main, "slimeRain", false); S(main, "slimeRainKillCount", 0); S(npc, "downedBoss1", false); S(T("Terraria.WorldGen"), "spawnEye", false); S(T("Terraria.WorldGen"), "crimson", false); S(npc, "EoCKilledToday", false); S(npc, "WoFKilledToday", false);
        S(player0, "dead", false); S(player0, "ghost", false); S(player0, "active", true); S(player0, "velocity", Vector2.Zero);
        S(player0, "statLife", 400); S(player0, "statLifeMax", 400); S(player0, "statLifeMax2", 400); S(player0, "statMana", 20); S(player0, "statManaMax", 20); S(player0, "statManaMax2", 20);
        S(player0, "statDefense", 20); S(player0, "luck", 0f); S(player0, "itemTime", 0); S(player0, "itemTimeMax", 0); S(player0, "itemAnimation", 0);
        Place(new Vector2(8000, Floor * 16 - 42)); Chat();
    }
    // Declared terrain variants inside x 400..600, y 150..350 (restored to flat after the case).
    static bool Solid(string terrain, int x, int y)
    {
        if (terrain == "roofed") return y >= 250 || (y == 225 && x >= 420 && x <= 580);
        if (terrain == "pillar") return y >= 250 || (x >= 530 && x <= 534 && y >= 230);
        return y >= 250;
    }
    static void Terrain(string terrain)
    {
        var tiles = (Array)G(main, "tile"); var tt = T("Terraria.Tile"); var active = tt.GetMethod("active", F, null, new[] { typeof(bool) }, null);
        for (int x = 400; x <= 600; x++) for (int y = 150; y <= 350; y++) { var t = tiles.GetValue(x, y); active.Invoke(t, new object[] { Solid(terrain, x, y) }); S(t, "type", (ushort)0); }
    }
    static string TerrainOf(Dictionary<string, object> c) => c.ContainsKey("terrain") ? (string)c["terrain"] : "flat";
    static void Place(Vector2 pos) { S(player0, "position", pos); var c = pos + new Vector2(10, 21); S(main, "screenPosition", new Vector2(c.X - 960, c.Y - 540)); }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        if (!ready) Init((string)c["metadata"], Path.GetFullPath("."));
        var trace = new List<string>();
        switch ((string)c["kind"])
        {
            case "summon": Summon(c, trace); break;
            case "rain": Rain(c, trace); break;
            case "surface": Surface(c, trace); break;
            case "fight": Fight(c, trace); break;
            case "loot": Loot(c, trace); break;
            default: throw new ArgumentException("kind");
        }
        return new Dictionary<string, object> { ["trace"] = trace };
    }

    static void Summon(Dictionary<string, object> c, List<string> trace)
    {
        bool day = B(c["day"]); Reset(L(c["seed"]), day, day ? 20000d : 12000d); Terrain(TerrainOf(c));
        if (B(c["present"])) Call(npc, null, "NewNPC", null, 7000, 3000, 50, 0, 0f, 0f, 0f, 0f, 255);
        var item = New(T("Terraria.Item")); Call(item.GetType(), item, "SetDefaults", 560); ((Array)G(player0, "inventory")).SetValue(item, 0);
        S(player0, "itemAnimation", 30); S(player0, "itemAnimationMax", 30); S(player0, "itemTime", 0);
        bool canUse = (bool)Call(player0.GetType(), player0, "SummonItemCheck", item);
        Call(player0.GetType(), player0, "ItemCheck_UseBossSpawners", 0, item);
        trace.Add("summon canUse " + (canUse ? "1" : "0") + " itemTime " + G(player0, "itemTime"));
        trace.Add(Rng()); trace.AddRange(Npcs()); trace.AddRange(Chat()); Terrain("flat");
    }

    static void Rain(Dictionary<string, object> c, List<string> trace)
    {
        Reset(L(c["seed"]), B(c["day"]), 30000d); Terrain(TerrainOf(c));
        S(npc, "downedSlimeKing", B(c["downed"])); S(main, "slimeRain", B(c["slimeRain"])); S(main, "slimeRainKillCount", I(c["kills"]));
        if (B(c["present"])) Call(npc, null, "NewNPC", null, 7000, 3000, 50, 0, 0f, 0f, 0f, 0f, 255);
        int slot = (int)Call(npc, null, "NewNPC", null, 8100, 3990, I(c["victim"]), 0, 0f, 0f, 0f, 0f, 255);
        var victim = A("npc").GetValue(slot);
        Call(npc, victim, "DoDeathEvents_AdvanceSlimeRain", player0);
        trace.Add("rain kills " + G(main, "slimeRainKillCount")); trace.Add(Rng()); trace.AddRange(Npcs()); trace.AddRange(Chat()); Terrain("flat");
    }

    static void Surface(Dictionary<string, object> c, List<string> trace)
    {
        Reset(L(c["seed"]), true, 30000d); Terrain(TerrainOf(c));
        Call(npc, null, "SpawnOnPlayer", 0, 50, 0f, 0f, 0f, 0f);
        trace.Add("surface"); trace.Add(Rng()); trace.AddRange(Npcs()); trace.AddRange(Chat()); Terrain("flat");
    }

    static void Fight(Dictionary<string, object> c, List<string> trace)
    {
        Reset(L(c["seed"]), false, 12000d);
        S(main, "dayTime", B(c["day"])); S(npc, "unlockedSlimeBlueSpawn", true);
        Call(npc, null, "SpawnOnPlayer", 0, 50, 0f, 0f, 0f, 0f);
        trace.Add("spawn"); trace.Add(Rng()); trace.AddRange(Npcs()); trace.AddRange(Chat());
        var pos = (List<object>)c["pos"]; var events = (Dictionary<string, object>)c["events"];
        int eye = -1; for (int i = 0; i < 200; i++) { var n = A("npc").GetValue(i); if ((bool)G(n, "active") && (int)G(n, "type") == 50) eye = i; }
        for (int tick = 0; tick < pos.Count; tick++)
        {
            foreach (var d in A("dust")) S(d, "active", false); foreach (var g in A("gore")) S(g, "active", false);
            var p = (List<object>)pos[tick]; Place(new Vector2(I(p[0]), I(p[1])));
            trace.Add("tick " + tick);
            string ev = events.ContainsKey(tick.ToString()) ? (string)events[tick.ToString()] : null;
            if (ev == "dawn") { S(main, "dayTime", true); S(main, "time", 0d); }
            if (ev == "playerDead") S(player0, "dead", true);
            if (ev != null && ev.StartsWith("life") && eye >= 0) S(A("npc").GetValue(eye), "life", int.Parse(ev.Substring(4)));
            int kill = -1;
            if (ev == "kill") kill = eye;
            if (ev == "slimeKill") for (int i = 0; i < 200 && kill < 0; i++) { var n = A("npc").GetValue(i); if ((bool)G(n, "active") && (int)G(n, "type") == 1) kill = i; }
            if (kill >= 0)
            {
                var dn = A("npc").GetValue(kill); S(dn, "life", 0); Call(npc, dn, "checkDead");
                trace.Add("death " + kill); trace.Add(Rng()); trace.AddRange(Items());
                trace.Add("downed " + b01(G(npc, "downedSlimeKing")) + " " + b01(G(npc, "unlockedSlimeBlueSpawn"))); trace.AddRange(Chat());
            }
            Call(npc, null, "UpdateProtectedSpawnSlots");
            Call(main, instance, "UpdateWorld_NPCs");
            trace.Add(Rng()); trace.AddRange(Npcs()); trace.AddRange(Dusts()); trace.AddRange(Gores()); trace.AddRange(Chat());
            trace.Add("nearby " + fb((float)G(player0, "nearbyActiveNPCs")));
        }
    }

    static void Loot(Dictionary<string, object> c, List<string> trace)
    {
        Reset(L(c["seed"]), false, 12000d);
        S(npc, "downedSlimeKing", B(c["downed"])); S(npc, "unlockedSlimeBlueSpawn", B(c["unlocked"])); S(main, "slimeRain", B(c["slimeRain"]));
        S(player0, "luck", F32(c["luck"])); S(player0, "statLife", I(c["statLife"])); S(player0, "statMana", I(c["statMana"]));
        Place(new Vector2(I(c["px"]), I(c["py"])));
        int slot = (int)Call(npc, null, "NewNPC", null, I(c["x"]), I(c["y"]), I(c["type"]), 0, 0f, 0f, 0f, 0f, 255);
        var n = A("npc").GetValue(slot); S(n, "life", 0);
        Call(npc, n, "checkDead");
        trace.Add("death " + slot); trace.Add(Rng()); trace.AddRange(Items());
        trace.Add("downed " + b01(G(npc, "downedSlimeKing")) + " " + b01(G(npc, "unlockedSlimeBlueSpawn")) + " rain " + b01(G(main, "slimeRain"))); trace.AddRange(Chat());
        trace.AddRange(Npcs());
    }
}
