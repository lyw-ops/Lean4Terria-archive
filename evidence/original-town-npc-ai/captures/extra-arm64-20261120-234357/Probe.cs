using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Microsoft.Xna.Framework;

// OriginalTownNpcAI probe. Case kinds:
//  "survey": static tables the Lean replay reads (no state);
//  "frames": a declared world, town NPCs, players and statics, then `frames` × (NPC.UpdateNPC for every town slot in
//            ascending order); every modelled field of every town NPC, Main.rand / WorldGen.genRand and the watched
//            tiles are recorded after each frame;
//  "heal":   Main.GetNurseHealCost() then Main.NPCChatText_DoNurseHeal(cost) (NurseHeal.Interact) for the local player.
static partial class Probe
{
    const bool NeedsWorldInit = true;
    static bool ready;
    static Type main, npcT, wg, tileT, rt, playerT, itemT;

    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }

    public static List<int> nurseService = new List<int>();
    public static void OnNurseService(int coins) { nurseService.Add(coins); }
    public static List<int> healEffects = new List<int>();
    public static List<string> combatTexts = new List<string>();
    public static void OnHealEffect(object player, int amount, bool broadcast) { healEffects.Add(amount); }
    public static int OnCombatText(Rectangle r, Color c, string text, bool dramatic, bool dot) { combatTexts.Add(text); return 100; }

    static void Ready()
    {
        if (ready) return;
        ready = true;
        main = T("Terraria.Main"); npcT = T("Terraria.NPC"); wg = T("Terraria.WorldGen"); tileT = T("Terraria.Tile");
        rt = T("Terraria.Utilities.UnifiedRandom"); playerT = T("Terraria.Player"); itemT = T("Terraria.Item");
        main.GetMethod("Initialize_TileAndNPCData2", F).Invoke(null, null);
        try { T("Terraria.ID.ContentSamples").GetMethod("Initialize", F).Invoke(null, null); } catch (Exception) { }
        try { T("Terraria.Lang").GetMethod("InitializeLegacyLocalization", F).Invoke(null, null); } catch (Exception) { }
        Field(main, "dedServ").SetValue(null, true);       // FindFrame frame height 1 (no textures)
        Field(main, "myPlayer").SetValue(null, 0);
        Field(main, "sittingManager").SetValue(null, New(T("Terraria.DataStructures.AnchoredEntitiesCollection")));
        var pl = (Array)SF("Terraria.Main", "player"); for (int k = 0; k < pl.Length; k++) pl.SetValue(New(playerT), k);
        var pj = (Array)SF("Terraria.Main", "projectile"); for (int k = 0; k < pj.Length; k++) if (pj.GetValue(k) == null) pj.SetValue(New(T("Terraria.Projectile")), k);
        try { var cpm = SF("Terraria.GameContent.Creative.CreativePowerManager", "Instance"); cpm.GetType().GetMethod("Initialize", F).Invoke(cpm, null); } catch (Exception) { }
        try { T("Terraria.GameContent.NPCInteractions").GetMethod("Initialize", F).Invoke(null, null); } catch (Exception) { }
    }

    static long L0(object o) => Convert.ToInt64(o);
    static void ItemDefaults(object it, int type)
    {
        var m = itemT.GetMethods(F).First(x => x.Name == "SetDefaults" && x.GetParameters().Length >= 1 && x.GetParameters()[0].ParameterType == typeof(int)
            && x.GetParameters().Skip(1).All(q => q.IsOptional));
        m.Invoke(it, new object[] { type }.Concat(m.GetParameters().Skip(1).Select(q => q.DefaultValue)).ToArray());
    }
    static List<object> Lst(object o) => (List<object>)o;
    static object Get(Dictionary<string, object> d, string k, object def) => d.ContainsKey(k) ? d[k] : def;
    static int[] Trues(bool[] a) => Enumerable.Range(0, a.Length).Where(k => a[k]).ToArray();
    static int[] Ints(int[] a) => a.ToArray();
    static string RHash(object r)
    {
        ulong h = 14695981039346656037UL;
        Action<int> mix = v => { for (int k = 0; k < 4; k++) { h ^= (byte)(v >> (8 * k)); h *= 1099511628211UL; } };
        foreach (var v in (int[])G(r, "SeedArray")) mix(v);
        mix(Convert.ToInt32(G(r, "inext")));
        return h.ToString();
    }
    static object GenRand() => T("Terraria.WorldGen").GetProperty("genRand", F).GetValue(null);

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        Ready();
        switch ((string)c["kind"])
        {
            case "survey": return Survey();
            case "frames": return Frames(c);
            case "heal": return Heal(c);
        }
        throw new ArgumentException("kind");
    }

    // ---------------------------------------------------------------- survey
    static Dictionary<string, object> Survey()
    {
        var o = new Dictionary<string, object>();
        Func<string, string, object> sets = (cls, n) => T(cls).GetField(n, F).GetValue(null);
        string N = "Terraria.ID.NPCID+Sets", TS = "Terraria.ID.TileID+Sets", BS = "Terraria.ID.BuffID+Sets";
        o["attackType"] = Ints((int[])sets(N, "AttackType")); o["attackAverageChance"] = Ints((int[])sets(N, "AttackAverageChance"));
        o["attackTime"] = Ints((int[])sets(N, "AttackTime")); o["dangerDetectRange"] = Ints((int[])sets(N, "DangerDetectRange"));
        o["prettySafe"] = Ints((int[])sets(N, "PrettySafe")); o["attackFrameCount"] = Ints((int[])sets(N, "AttackFrameCount"));
        o["extraFramesCount"] = Ints((int[])sets(N, "ExtraFramesCount")); o["isTownPet"] = Trues((bool[])sets(N, "IsTownPet"));
        o["critterThatCanTurnOnPlayers"] = Trues((bool[])sets(N, "CritterThatCanTurnOnPlayers"));
        o["npcFrameCount"] = Ints((int[])SF("Terraria.Main", "npcFrameCount"));
        o["tileSolid"] = Trues((bool[])SF("Terraria.Main", "tileSolid")); o["tileSolidTop"] = Trues((bool[])SF("Terraria.Main", "tileSolidTop"));
        o["tileCut"] = Trues((bool[])SF("Terraria.Main", "tileCut")); o["tileDungeon"] = Trues((bool[])SF("Terraria.Main", "tileDungeon"));
        o["platforms"] = Trues((bool[])sets(TS, "Platforms")); o["avoidedByNPCs"] = Trues((bool[])sets(TS, "AvoidedByNPCs"));
        o["canBeSatOnForNPCs"] = Trues((bool[])sets(TS, "CanBeSatOnForNPCs")); o["interactableByNPCs"] = Trues((bool[])sets(TS, "InteractableByNPCs"));
        o["isADripTile"] = Trues((bool[])sets(TS, "IsADripTile")); o["ignoredByNpcStepUp"] = Trues((bool[])sets(TS, "IgnoredByNpcStepUp"));
        o["debuff"] = Trues((bool[])SF("Terraria.Main", "debuff")); o["nurseCannotRemoveDebuff"] = Trues((bool[])sets(BS, "NurseCannotRemoveDebuff"));
        o["buffCount"] = Convert.ToInt32(SF("Terraria.ID.BuffID", "Count")); o["maxBuffs"] = Convert.ToInt32(SF("Terraria.Player", "maxBuffs"));
        o["sWidth"] = (int)npcT.GetMethod("get_sWidth", F).Invoke(null, null); o["sHeight"] = (int)npcT.GetMethod("get_sHeight", F).Invoke(null, null);
        o["safeRangeX"] = (int)SF("Terraria.NPC", "safeRangeX"); o["safeRangeY"] = (int)SF("Terraria.NPC", "safeRangeY");
        var types = new List<object>();
        foreach (var t in new[] { 17, 18, 19, 20, 22, 38, 207, 208, 3, 1, 46 })
        {
            var n = New(npcT); npcT.GetMethod("SetDefaults", F, null, new[] { typeof(int), T("Terraria.NPCSpawnParams") }, null).Invoke(n, new object[] { t, Activator.CreateInstance(T("Terraria.NPCSpawnParams")) });
            types.Add(new Dictionary<string, object> { ["type"] = t, ["width"] = (int)G(n, "width"), ["height"] = (int)G(n, "height"), ["lifeMax"] = (int)G(n, "lifeMax"),
                ["defDefense"] = (int)G(n, "defDefense"), ["defense"] = (int)G(n, "defense"), ["damage"] = (int)G(n, "damage"), ["friendly"] = (bool)G(n, "friendly"),
                ["townNPC"] = (bool)G(n, "townNPC"), ["aiStyle"] = (int)G(n, "aiStyle"), ["breath"] = (int)G(n, "breath"), ["direction"] = (int)G(n, "direction"),
                ["spriteDirection"] = (int)G(n, "spriteDirection"), ["waterMovementSpeed"] = Bits((float)G(n, "waterMovementSpeed")), ["npcSlots"] = Bits((float)G(n, "npcSlots")) });
        }
        o["types"] = types;
        var shops = new List<object>();
        foreach (var a in (IEnumerable)SF("Terraria.GameContent.NPCInteractions", "All"))
            if (a.GetType().Name == "OpenShop") shops.Add(new object[] { (int)G(a, "_npcType"), (int)G(a, "_shopIndex") });
        o["shops"] = shops;
        return o;
    }

    // ---------------------------------------------------------------- world setup
    static void BuildWorld(Dictionary<string, object> c)
    {
        var w = (Dictionary<string, object>)c["world"];
        int W = (int)L0(w["W"]), H = (int)L0(w["H"]);
        Field(main, "maxTilesX").SetValue(null, W); Field(main, "maxTilesY").SetValue(null, H);
        Field(wg, "lastMaxTilesY").SetValue(null, H); Field(wg, "lastMaxTilesX").SetValue(null, W);
        Field(main, "worldSurface").SetValue(null, F64(w["worldSurface"])); Field(main, "rockLayer").SetValue(null, F64(w["worldSurface"]) + 100);
        Field(main, "bottomWorld").SetValue(null, (float)(H * 16)); Field(main, "rightWorld").SetValue(null, (float)(W * 16));
        foreach (var f in new[] { "dayTime", "raining", "eclipse", "slimeRain", "hardMode", "bloodMoon" })
            Field(main, f).SetValue(null, (bool)Get(w, f, f == "dayTime"));
        Field(main, "invasionType").SetValue(null, (int)L0(Get(w, "invasionType", 0L)));
        foreach (var f in new[] { "downedBoss1", "downedBoss2", "downedBoss3", "downedSlimeKing", "downedQueenBee", "combatBookWasUsed" })
            Field(npcT, f).SetValue(null, (bool)Get(w, f, false));
        Field(main, "time").SetValue(null, (double)L0(Get(w, "time", 27000L)));
        var tiles = Array.CreateInstance(tileT, W, H); Field(main, "tile").SetValue(null, tiles);
        var ground = Lst(c["ground"]);
        for (int x = 0; x < W; x++) for (int y = 0; y < H; y++)
        {
            var t = New(tileT); tiles.SetValue(t, x, y);
            int g = x < ground.Count ? (int)L0(ground[x]) : -1;
            if (g >= 0 && y >= g) { S(t, "type", (ushort)0); tileT.GetMethod("active", new[] { typeof(bool) }).Invoke(t, new object[] { true }); }
        }
        foreach (List<object> e in Lst(c["tiles"]).Cast<List<object>>())
        {   // [x, y, type (-1 none), frameX, frameY, wall]
            var t = tiles.GetValue((int)L0(e[0]), (int)L0(e[1])); int ty = (int)L0(e[2]);
            tileT.GetMethod("active", new[] { typeof(bool) }).Invoke(t, new object[] { ty >= 0 });
            S(t, "type", (ushort)Math.Max(0, ty)); S(t, "frameX", (short)L0(e[3])); S(t, "frameY", (short)L0(e[4])); S(t, "wall", (ushort)L0(e[5]));
            if (e.Count > 6)
            {   // optional shape: 1..4 slope id, 5 half brick
                int sh = (int)L0(e[6]);
                if (sh >= 1 && sh <= 4) tileT.GetMethod("slope", new[] { typeof(byte) }).Invoke(t, new object[] { (byte)sh });
                else if (sh == 5) tileT.GetMethod("halfBrick", new[] { typeof(bool) }).Invoke(t, new object[] { true });
            }
        }
    }

    static void BuildActors(Dictionary<string, object> c)
    {
        var npcs = (Array)SF("Terraria.Main", "npc");
        for (int k = 0; k < npcs.Length; k++) { var n = New(npcT); S(n, "whoAmI", k); npcs.SetValue(n, k); }
        var sp = (int[])SF("Terraria.NPC", "spawnSlotProtected"); Array.Clear(sp, 0, sp.Length);
        foreach (Dictionary<string, object> e in Lst(c["npcs"]).Cast<Dictionary<string, object>>())
        {
            int slot = (int)L0(e["slot"]);
            var n = New(npcT);
            npcT.GetMethod("SetDefaults", F, null, new[] { typeof(int), T("Terraria.NPCSpawnParams") }, null).Invoke(n, new object[] { (int)L0(e["type"]), Activator.CreateInstance(T("Terraria.NPCSpawnParams")) });
            S(n, "whoAmI", slot); S(n, "active", true);
            S(n, "position", new Vector2(F32(e["x"]), F32(e["y"])));
            if (e.ContainsKey("direction")) S(n, "direction", (int)L0(e["direction"]));
            if (e.ContainsKey("homeX")) { S(n, "homeTileX", (int)L0(e["homeX"])); S(n, "homeTileY", (int)L0(e["homeY"])); }
            if (e.ContainsKey("homeless")) S(n, "homeless", (bool)e["homeless"]);
            if (e.ContainsKey("life")) S(n, "life", (int)L0(e["life"]));
            if (e.ContainsKey("breath")) S(n, "breath", (int)L0(e["breath"]));
            var ai = (float[])G(n, "ai");
            if (e.ContainsKey("ai")) { var a = Lst(e["ai"]); for (int k = 0; k < 4; k++) ai[k] = F32(a[k]); }
            npcs.SetValue(n, slot);
        }
        var players = (Array)SF("Terraria.Main", "player");
        for (int k = 0; k < players.Length; k++) { var p = New(playerT); S(p, "active", false); S(p, "whoAmI", k); players.SetValue(p, k); }
        foreach (Dictionary<string, object> e in Lst(c["players"]).Cast<Dictionary<string, object>>())
        {
            var p = players.GetValue((int)L0(e["slot"]));
            S(p, "active", true); S(p, "position", new Vector2(F32(e["x"]), F32(e["y"])));
            if (e.ContainsKey("talkNPC")) playerT.GetProperty("talkNPC", F).SetValue(p, (int)L0(e["talkNPC"]));
        }
        Field(main, "rand").SetValue(null, New(rt, (int)L0(c["seed"])));
    }

    static object NpcState(object n)
    {
        var p = (Vector2)G(n, "position"); var v = (Vector2)G(n, "velocity"); var op = (Vector2)G(n, "oldPosition"); var ov = (Vector2)G(n, "oldVelocity");
        var ai = (float[])G(n, "ai"); var la = (float[])G(n, "localAI"); var frame = (Rectangle)G(n, "frame"); var imm = (int[])G(n, "immune");
        return new object[] {
            (int)G(n, "whoAmI"), (bool)G(n, "active"), Bits(p.X), Bits(p.Y), Bits(v.X), Bits(v.Y), Bits(op.X), Bits(op.Y), Bits(ov.X), Bits(ov.Y),
            (int)G(n, "direction"), (int)G(n, "directionY"), (int)G(n, "spriteDirection"), (int)G(n, "oldDirection"),
            Bits(ai[0]), Bits(ai[1]), Bits(ai[2]), Bits(ai[3]), Bits(la[0]), Bits(la[1]), Bits(la[2]), Bits(la[3]),
            frame.Y, Bits((double)G(n, "frameCounter")), (int)G(n, "homeTileX"), (int)G(n, "homeTileY"), (bool)G(n, "homeless"),
            (bool)G(n, "closeDoor"), (int)G(n, "doorX"), (int)G(n, "doorY"), (int)G(n, "defense"), (int)G(n, "life"), (int)G(n, "lifeMax"),
            Bits((float)G(n, "gfxOffY")), Bits((float)G(n, "stepSpeed")), (bool)G(n, "stairFall"), (bool)G(n, "collideX"), (bool)G(n, "collideY"),
            (int)G(n, "breath"), (int)G(n, "friendlyRegen"), imm[255], (bool)G(n, "netUpdate"), (bool)G(n, "wet"), (int)G(n, "lookForHomeTimeout"),
            (bool)G(n, "dontTakeDamage") };
    }

    static Dictionary<string, object> Frames(Dictionary<string, object> c)
    {
        BuildWorld(c); BuildActors(c);
        var npcs = (Array)SF("Terraria.Main", "npc");
        var slots = Lst(c["update"]).Select(x => (int)L0(x)).ToArray();
        var watch = Lst(c["watch"]).Cast<List<object>>().Select(e => new[] { (int)L0(e[0]), (int)L0(e[1]) }).ToArray();
        var tiles = (Array)SF("Terraria.Main", "tile");
        var upd = npcT.GetMethod("UpdateNPC", F);
        var frames = new List<object>();
        int count = (int)L0(c["frames"]);
        frames.Add(Snapshot(npcs, slots, watch, tiles, null));
        for (int k = 0; k < count; k++)
        {
            string fail = null;
            foreach (var s in slots)
            {
                try { upd.Invoke(npcs.GetValue(s), new object[] { s }); }
                catch (TargetInvocationException e) { fail = s + ": " + e.InnerException.GetType().Name + " " + e.InnerException.Message; break; }
            }
            frames.Add(Snapshot(npcs, slots, watch, tiles, fail));
            if (fail != null) break;
        }
        return new Dictionary<string, object> { ["frames"] = frames };
    }

    static object Snapshot(Array npcs, int[] slots, int[][] watch, Array tiles, string fail)
    {
        var t = new List<object>();
        foreach (var wpt in watch)
        {
            var tile = tiles.GetValue(wpt[0], wpt[1]);
            bool act = (bool)tileT.GetMethod("active", Type.EmptyTypes).Invoke(tile, null);
            t.Add(new object[] { act, act ? (int)(ushort)G(tile, "type") : -1, (int)(short)G(tile, "frameX"), (int)(short)G(tile, "frameY") });
        }
        return new Dictionary<string, object> {
            ["npcs"] = slots.Select(s => NpcState(npcs.GetValue(s))).ToArray(), ["tiles"] = t,
            ["rand"] = RHash(SF("Terraria.Main", "rand")), ["gravity"] = Bits((float)SF("Terraria.NPC", "gravity")),
            ["fail"] = fail };
    }

    // ---------------------------------------------------------------- nurse heal
    static Dictionary<string, object> Heal(Dictionary<string, object> c)
    {
        var w = (Dictionary<string, object>)c["world"];
        foreach (var f in new[] { "downedBoss1", "downedBoss2", "downedBoss3", "downedQueenBee", "downedMechBossAny", "downedPlantBoss", "downedGolemBoss" })
            Field(npcT, f).SetValue(null, (bool)Get(w, f, false));
        Field(main, "hardMode").SetValue(null, (bool)Get(w, "hardMode", false));
        var players = (Array)SF("Terraria.Main", "player");
        var p = New(playerT); S(p, "whoAmI", 0); S(p, "active", true); players.SetValue(p, 0);
        S(p, "statLifeMax", (int)L0(c["lifeMax"])); S(p, "statLifeMax2", (int)L0(c["lifeMax"])); S(p, "statLife", (int)L0(c["life"]));
        var bt = (int[])G(p, "buffType"); var bm = (int[])G(p, "buffTime");
        var b = Lst(c["buffs"]); for (int k = 0; k < b.Count; k++) { var e = Lst(b[k]); bt[k] = (int)L0(e[0]); bm[k] = (int)L0(e[1]); }
        var inv = (Array)G(p, "inventory");
        foreach (List<object> e in Lst(c["inv"]).Cast<List<object>>()) { var it = inv.GetValue((int)L0(e[0])); ItemDefaults(it, (int)L0(e[1])); S(it, "stack", (int)L0(e[2])); }
        var bank = (Array)G(G(p, "bank"), "item");
        foreach (List<object> e in Lst(c["bank"]).Cast<List<object>>()) { var it = bank.GetValue((int)L0(e[0])); ItemDefaults(it, (int)L0(e[1])); S(it, "stack", (int)L0(e[2])); }
        if ((bool)Get(c, "discount", false)) S(p, "discountAvailable", true);
        Func<Array, List<object>> dump = a => { var l = new List<object>(); for (int k = 0; k < a.Length; k++) { var it = a.GetValue(k); l.Add(new[] { (int)G(it, "type"), (int)G(it, "stack"), (int)G(it, "maxStack"), (int)G(it, "value") }); } return l; };
        var banks = new[] { "bank", "bank2", "bank3", "bank4" }.Select(b => dump((Array)G(G(p, b), "item"))).ToArray();
        var walletBefore = new Dictionary<string, object> { ["inventory"] = dump(inv), ["banks"] = banks };
        Field(main, "rand").SetValue(null, New(rt, (int)L0(c["seed"])));
        nurseService.Clear(); healEffects.Clear(); combatTexts.Clear();
        int cost = (int)main.GetMethod("GetNurseHealCost", F).Invoke(null, null);
        string err = null;
        try { main.GetMethod("NPCChatText_DoNurseHeal", F).Invoke(null, new object[] { cost }); }
        catch (TargetInvocationException e) { err = e.InnerException.GetType().Name + ": " + e.InnerException.Message + " @ " + e.InnerException.StackTrace.Split('\n')[0]; }
        string text = (string)SF("Terraria.Main", "npcChatText"); int dialog = -1;
        foreach (var k in new[] { 52, 53, 54, 55, 56, 57, 227, 228, 229, 230 })
            if ((string)T("Terraria.Lang").GetMethod("dialog", F).Invoke(null, new object[] { k, false }) == text) dialog = k;
        var invOut = new List<object>();
        // the declared wallet as SetDefaults left it (maxStack, value), for the replay's BuyItem
         for (int k = 0; k < inv.Length; k++) { var it = inv.GetValue(k); invOut.Add(new[] { (int)G(it, "type"), (int)G(it, "stack") }); }
        var bankOut = new List<object>(); for (int k = 0; k < bank.Length; k++) { var it = bank.GetValue(k); bankOut.Add(new[] { (int)G(it, "type"), (int)G(it, "stack") }); }
        return new Dictionary<string, object> { ["cost"] = cost, ["error"] = err, ["life"] = (int)G(p, "statLife"), ["dialog"] = dialog,
            ["buffs"] = Enumerable.Range(0, bt.Length).Select(k => new[] { bt[k], bm[k] }).ToArray(), ["inv"] = invOut, ["bank"] = bankOut,
            ["rand"] = RHash(SF("Terraria.Main", "rand")), ["nurseService"] = nurseService.ToArray(), ["healEffect"] = healEffects.ToArray(), ["combatText"] = combatTexts.ToArray(), ["walletBefore"] = walletBefore,
            ["banksAfter"] = new[] { "bank", "bank2", "bank3", "bank4" }.Select(b => dump((Array)G(G(p, b), "item"))).ToArray(), ["invAfter"] = dump(inv) };
    }
}
