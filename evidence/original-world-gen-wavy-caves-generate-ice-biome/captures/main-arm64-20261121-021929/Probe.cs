using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Serialization;
using System.Text;

// leafkit worldgen-pass host (generic part). A worldgen leaf's Probe.cs is  WorldGenPass.cs  +  the leaf part
// (`cat templates/WorldGenPass.cs ProbeLeaf.cs > Probe.cs`; usings only at the top). Everything here runs INSIDE the shipped
// Mono against the unmodified Terraria.exe (typed access to Terraria.Tile / Main.tile, reflection for the rest).
//
// What it gives a pass leaf:
//   WgInit()                            once: Initialize_TileAndNPCData2, Sets.PostSetupContent, Lang.gen filled, World file data
//   WgNewWorld(mx, my)                  Main.tile = new Tile[mx,my] of default tiles, Main.maxTilesX/Y
//   WgFlags(dict)                       drunk remix getGood notTheBees dontStarve tenth noSurface surfaceIsInSpace dualDungeons
//                                       surfaceIsDesert skyblock  (Reset clears them, so call again after WgReset)
//   WgReset()                           real WorldGen.Reset (+ GenVars.configuration = the embedded WorldGen JSON, a fresh StructureMap if null)
//   WgRunPass(name, seed)               the REAL registered pass `name` (AddPasses order, e.g. "Terrain", "Dunes", "Ocean Sand"),
//                                       exactly as WorldGenerator.RunPass does: Main.rand = new UnifiedRandom(seed); progress.Start(weight);
//                                       pass.Apply(progress, config.GetPassConfiguration(name)). Run the earlier passes the same
//                                       way to get the previous pass's world snapshot: native world = input of the next pass.
//   WgWorld()                           whole-map snapshot, one string per column: "n,type,wall,liquid,sTH,bTH,bTH2,bTH3,fx,fy;..." (RLE over y)
//   WgConfig(name) / WgGet<T>(pc, key)  pass configuration object and typed Get
//   WgStatic(type, field) / WgSetStatic read/write helpers; WgRand(seed); WgRandTicks(a, b)  (how many Next() calls turn a into b)
static partial class Probe
{
    static bool wgInited;
    static Type WgMain, WgWorldGen, WgGenVars, WgSecret, WgUR;
    static object wgConf;
    static List<object> wgPasses;

    static object WgStatic(string type, string n) { return SF(type, n); }
    static void WgSetStatic(string type, string n, object v) { SF(type, n, v); }
    static object WgRand(int seed) { return New(WgUR, seed); }

    static void WgInit()
    {
        if (wgInited) return;
        wgInited = true;
        WgMain = T("Terraria.Main"); WgWorldGen = T("Terraria.WorldGen"); WgGenVars = T("Terraria.WorldBuilding.GenVars");
        WgSecret = T("Terraria.WorldGen+SecretSeed"); WgUR = T("Terraria.Utilities.UnifiedRandom");
        SF("Terraria.Main", "gameMenu", true); SF("Terraria.Main", "dedServ", true);
        SF("Terraria.Main", "rand", WgRand(42));
        try { WgMain.GetMethod("Initialize_TileAndNPCData2", F).Invoke(null, null); } catch (TargetInvocationException e) { Console.Error.WriteLine("Data2: " + e.InnerException.Message); }
        try { T("Terraria.ID.TileID+Sets").GetMethod("PostSetupContent", F).Invoke(null, null); } catch (TargetInvocationException e) { Console.Error.WriteLine("Sets.PostSetupContent: " + e.InnerException.Message); }
        var lt = T("Terraria.Localization.LocalizedText"); var gen = (Array)SF("Terraria.Lang", "gen");   // localization text only feeds progress.Message
        for (int k = 0; k < gen.Length; k++) if (gen.GetValue(k) == null) gen.SetValue(New(lt, "WorldGeneration.gen" + k, ""), k);
        SF("Terraria.Main", "ActiveWorldFileData", FormatterServices.GetUninitializedObject(T("Terraria.IO.WorldFileData")));
    }

    static void WgNewWorld(int mx, int my)
    {
        var tiles = new Terraria.Tile[mx, my];
        for (int x = 0; x < mx; x++) for (int y = 0; y < my; y++) tiles[x, y] = new Terraria.Tile();
        Terraria.Main.tile = tiles; Terraria.Main.maxTilesX = mx; Terraria.Main.maxTilesY = my;
    }

    static void WgFlags(Dictionary<string, object> f)
    {
        Func<string, bool> on = k => f != null && f.ContainsKey(k) && Convert.ToBoolean(f[k]);
        SF("Terraria.WorldGen", "drunkWorldGen", on("drunk")); SF("Terraria.WorldGen", "remixWorldGen", on("remix"));
        SF("Terraria.WorldGen", "getGoodWorldGen", on("getGood")); SF("Terraria.WorldGen", "notTheBees", on("notTheBees"));
        SF("Terraria.WorldGen", "dontStarveWorldGen", on("dontStarve")); SF("Terraria.WorldGen", "tenthAnniversaryWorldGen", on("tenth"));
        SF("Terraria.WorldGen", "skyblockWorldGen", on("skyblock"));
        foreach (var kv in new[] { Tuple.Create("noSurface", "noSurface"), Tuple.Create("surfaceIsInSpace", "surfaceIsInSpace"),
                                   Tuple.Create("dualDungeons", "dualDungeons"), Tuple.Create("surfaceIsDesert", "surfaceIsDesert") })
            S(SF("Terraria.WorldGen+SecretSeed", kv.Item2), "_enabled", on(kv.Item1));
    }

    static object WgConfObject()
    {
        if (wgConf == null)
            wgConf = M("Terraria.WorldBuilding.WorldGenConfiguration", "FromEmbeddedPath", typeof(string)).Invoke(null, new object[] { "Terraria.GameContent.WorldBuilding.Configuration.json" });
        return wgConf;
    }

    static void WgReset()
    {
        var man = FormatterServices.GetUninitializedObject(T("Terraria.WorldBuilding.WorldManifest"));
        S(man, "GenPassResults", Activator.CreateInstance(typeof(List<>).MakeGenericType(T("Terraria.WorldBuilding.GenPassResult"))));
        SF("Terraria.WorldGen", "Manifest", man);
        try { WgWorldGen.GetMethod("Reset", F, null, Type.EmptyTypes, null).Invoke(null, null); }
        catch (TargetInvocationException e) { throw new Exception("WorldGen.Reset: " + e.InnerException); }
        SF("Terraria.WorldBuilding.GenVars", "configuration", WgConfObject());
        if (SF("Terraria.WorldBuilding.GenVars", "structures") == null) SF("Terraria.WorldBuilding.GenVars", "structures", New(T("Terraria.WorldBuilding.StructureMap")));
    }

    // the registered passes in AddPasses order (ordinary Classic world; pass lambdas do not depend on how they were registered)
    static List<object> WgRegisteredPasses()
    {
        if (wgPasses != null) return wgPasses;
        var gen = New(T("Terraria.WorldBuilding.WorldGenerator"), 1, null, null, null);
        var saveGen = SF("Terraria.WorldGen", "_generator"); SF("Terraria.WorldGen", "_generator", gen);
        M("Terraria.WorldGen", "AddPasses").Invoke(null, null);
        SF("Terraria.WorldGen", "_generator", saveGen);
        wgPasses = ((IList)G(gen, "_passes")).Cast<object>().ToList();
        return wgPasses;
    }

    public static object WgConfig(string passName)
    {
        var conf = WgConfObject();
        return conf.GetType().GetMethod("GetPassConfiguration", F, null, new[] { typeof(string) }, null).Invoke(conf, new object[] { passName });
    }
    public static T WgGet<T>(object passConfig, string key)
    {
        return (T)WgGetT(passConfig, typeof(T), key);
    }
    public static object WgGetT(object passConfig, Type t, string key)
    {
        var m = passConfig.GetType().GetMethods(F).First(x => x.Name == "Get" && x.IsGenericMethodDefinition && x.GetParameters().Length == 1);
        return m.MakeGenericMethod(t).Invoke(passConfig, new object[] { key });
    }
    // WorldGenConfiguration.CreateBiome<T>() (a fresh, configured micro biome)
    public static object WgCreateBiome(Type t)
    {
        var conf = WgConfObject();
        var m = conf.GetType().GetMethods(F).First(x => x.Name == "CreateBiome" && x.IsGenericMethodDefinition && x.GetParameters().Length == 0);
        return m.MakeGenericMethod(t).Invoke(conf, null);
    }

    // WorldGenerator.RunPass minus the manifest bookkeeping: Main.rand = new UnifiedRandom(seed); progress.Start(weight); Apply.
    static void WgRunPass(string name, int seed)
    {
        var pass = WgRegisteredPasses().First(p => (string)G(p, "Name") == name);
        var prog = New(T("Terraria.WorldBuilding.GenerationProgress"));
        SF("Terraria.Main", "rand", WgRand(seed));
        T("Terraria.WorldBuilding.GenerationProgress").GetMethod("Start", F).Invoke(prog, new object[] { (double)G(pass, "Weight") });
        var apply = pass.GetType().GetMethod("Apply", F) ?? pass.GetType().GetMethod("ApplyPass", F);
        try { apply.Invoke(pass, new object[] { prog, WgConfig(name) }); }
        catch (TargetInvocationException e) { throw new Exception("pass " + name + ": " + e.InnerException); }
    }

    static List<object> WgWorld()
    {
        var t = Terraria.Main.tile; int mx = Terraria.Main.maxTilesX, my = Terraria.Main.maxTilesY;
        var cols = new List<object>(mx); var sb = new StringBuilder();
        for (int x = 0; x < mx; x++)
        {
            sb.Clear(); int n = 0; Terraria.Tile p = null;
            for (int y = 0; y < my; y++)
            {
                var c = t[x, y];
                if (p != null && !(c.type == p.type && c.wall == p.wall && c.liquid == p.liquid && c.sTileHeader == p.sTileHeader && c.bTileHeader == p.bTileHeader &&
                                   c.bTileHeader2 == p.bTileHeader2 && c.bTileHeader3 == p.bTileHeader3 && c.frameX == p.frameX && c.frameY == p.frameY))
                { WgRun(sb, n, p); n = 0; }
                p = c; n++;
            }
            WgRun(sb, n, p);
            cols.Add(sb.ToString());
        }
        return cols;
    }
    static void WgRun(StringBuilder sb, int n, Terraria.Tile c)
    {
        sb.Append(n).Append(',').Append(c.type).Append(',').Append(c.wall).Append(',').Append(c.liquid).Append(',').Append(c.sTileHeader).Append(',')
          .Append(c.bTileHeader).Append(',').Append(c.bTileHeader2).Append(',').Append(c.bTileHeader3).Append(',').Append(c.frameX).Append(',').Append(c.frameY).Append(';');
    }

    static string WgBoolTable(object table) { return new string(((bool[])table).Select(b => b ? '1' : '0').ToArray()); }

    // number of Next() calls that turn generator a's state into b's state (-1 if not within `max`); both are consumed/compared only
    static string WgRandState(object r)
    {
        var a = (int[])G(r, "SeedArray"); ulong h = 14695981039346656037UL;
        unchecked { foreach (var v in a) h = (h ^ (ulong)(uint)v) * 1099511628211UL; }
        return G(r, "inext") + ":" + h;   // UnifiedRandom keeps a single index (inext)
    }
    static int WgRandTicks(int seed, object after, int max)
    {
        var r = WgRand(seed); var want = WgRandState(after); var next = WgUR.GetMethod("Next", F, null, Type.EmptyTypes, null);
        for (int k = 0; k <= max; k++) { if (WgRandState(r) == want) return k; next.Invoke(r, null); }
        return -1;
    }
}

// Leaf part for worldgen passes "Wavy Caves" (pass 014, WorldGen/<>c.<AddPasses>b__285_14 + WorldGen.WavyCaverer) and
// "Generate Ice Biome" (pass 015, b__285_15). Probe.cs = ../leafkit/templates/WorldGenPass.cs + this file (make_probe.py).
// One case = one native world: real passes 000..013 -> snapshot w0 -> Wavy Caves (real) -> snapshot w1 -> Generate Ice Biome (real) -> snapshot w2.
// Patch.cs (Cecil) retargets the WorldGen.KillTile call inside WavyCaverer to Probe.OnKill, which records the call sequence and the
// genRand samples each call consumed, then calls the real KillTile; UnifiedRandom.InternalSample counts raw samples (Probe.OnRaw).
// in : seed, w, h, flags, w0, env14, env15, gv15
// out: w1, kills (flat x,y0,len triples of consecutive-y calls), killDraws (flat callIndex,samples for calls that drew), killCount,
//      rand14 (two draws after pass 014), w2, after15 (snowTop, snowBottom, snowMinX, snowMaxX), rand15
static partial class Probe
{
    const bool NeedsWorldInit = true;
    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }   // cases come from gen_cases.py

    // ---- Cecil hooks (called from the patched Terraria.exe) ----
    static long rawCount;
    static bool recording;
    static List<object> killTriples = new List<object>();
    static List<object> killDraws = new List<object>();
    static int killIndex;
    static int tripX = int.MinValue, tripY0, tripLen;

    public static void OnRaw(object r) { rawCount++; }

    static void FlushTriple()
    {
        if (tripLen > 0) { killTriples.Add(tripX); killTriples.Add(tripY0); killTriples.Add(tripLen); }
        tripLen = 0; tripX = int.MinValue;
    }

    public static void OnKill(int x, int y, bool fail, bool effectOnly, bool noItem)
    {
        long before = rawCount;
        Terraria.WorldGen.KillTile(x, y, fail, effectOnly, noItem);
        if (!recording) return;
        long d = rawCount - before;
        if (tripLen > 0 && tripX == x && tripY0 + tripLen == y) tripLen++;
        else { FlushTriple(); tripX = x; tripY0 = y; tripLen = 1; }
        if (d > 0) { killDraws.Add(killIndex); killDraws.Add((int)d); }
        killIndex++;
    }

    static List<object> IntArr(string f)
    {
        var a = (int[])SF("Terraria.WorldBuilding.GenVars", f);
        var l = new List<object>(); if (a != null) foreach (var v in a) l.Add(v); return l;
    }

    static Dictionary<string, object> Env(int seed)
    {
        double nanSrc = -(double)Terraria.Main.maxTilesX;   // runtime NaN -> int: CPU dependent (arm64 0, x86_64 int.MinValue)
        var cur = M("Terraria.WorldBuilding.GenVars", "get_CurrentDungeonGenVars").Invoke(null, null);
        return new Dictionary<string, object>
        {
            ["maxTilesX"] = Terraria.Main.maxTilesX, ["maxTilesY"] = Terraria.Main.maxTilesY,
            ["worldSurface"] = Bits(Terraria.Main.worldSurface),
            ["denyAll"] = (bool)M("Terraria.WorldGen+Skyblock", "get_denyAllGeneration").Invoke(null, null),
            ["dontStarve"] = (bool)SF("Terraria.WorldGen", "dontStarveWorldGen"),
            ["remixWorld"] = (bool)SF("Terraria.Main", "remixWorld"),
            ["remixWorldGen"] = (bool)SF("Terraria.WorldGen", "remixWorldGen"),
            ["lavaLine"] = SF("Terraria.WorldBuilding.GenVars", "lavaLine"),
            ["snowOriginLeft"] = SF("Terraria.WorldBuilding.GenVars", "snowOriginLeft"),
            ["snowOriginRight"] = SF("Terraria.WorldBuilding.GenVars", "snowOriginRight"),
            ["dungeonSide"] = I(G(cur, "dungeonSide")),
            ["dungeonSideRight"] = I(SF("Terraria.WorldBuilding.DungeonSide", "Right")),
            ["snowBottom"] = SF("Terraria.WorldBuilding.GenVars", "snowBottom"),
            ["snowMinX"] = IntArr("snowMinX"), ["snowMaxX"] = IntArr("snowMaxX"),
            ["nanToInt"] = (int)Math.Sqrt(nanSrc)
        };
    }

    static Dictionary<string, object> After15()
    {
        return new Dictionary<string, object>
        {
            ["snowTop"] = SF("Terraria.WorldBuilding.GenVars", "snowTop"), ["snowBottom"] = SF("Terraria.WorldBuilding.GenVars", "snowBottom"),
            ["snowMinX"] = IntArr("snowMinX"), ["snowMaxX"] = IntArr("snowMaxX")
        };
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        WgInit();
        int seed = I(c["seed"]), mx = I(c["w"]), my = I(c["h"]);
        var fl = c.ContainsKey("flags") ? (Dictionary<string, object>)c["flags"] : null;
        SF("Terraria.Main", "rand", WgRand(seed));
        WgNewWorld(mx, my); WgFlags(fl); WgReset(); WgFlags(fl);
        bool remix = fl != null && fl.ContainsKey("remix") && Convert.ToBoolean(fl["remix"]);
        SF("Terraria.Main", "remixWorld", remix);          // Main.remixWorld (read by pass 014) follows the WorldGen flag
        // as WorldGen.GenerateWorld: isGeneratingOrLoadingWorld = true (KillTile then never plays sounds or drops items)
        SF("Terraria.WorldGen", "isGeneratingOrLoadingWorld", true);
        foreach (var p in WgPreviousOf("Wavy Caves")) WgRunPass(p, seed);   // real passes 000..013
        c["w0"] = WgWorld();
        c["env"] = Env(seed);
        var o = new Dictionary<string, object>();
        killTriples.Clear(); killDraws.Clear(); killIndex = 0; tripX = int.MinValue; tripLen = 0; recording = true;
        WgRunPass("Wavy Caves", seed);
        recording = false; FlushTriple();
        var w1 = WgWorld();
        bool same = w1.Count == ((List<object>)c["w0"]).Count;
        for (int k = 0; same && k < w1.Count; k++) same = (string)w1[k] == (string)((List<object>)c["w0"])[k];
        o["w1Same"] = same; if (!same) o["w1"] = w1;       // pass 014 is a no-op outside the dontStarve seed: do not store the world twice
        o["kills"] = new List<object>(killTriples); o["killDraws"] = new List<object>(killDraws); o["killCount"] = killIndex;
        o["rand14"] = new List<object> { RandAfter(), RandAfter() };
        WgRunPass("Generate Ice Biome", seed);
        o["w2"] = WgWorld(); o["after15"] = After15();
        o["rand15"] = new List<object> { RandAfter(), RandAfter() };
        return o;
    }

    static List<string> WgPreviousOf(string passName)
    {
        var names = WgRegisteredPasses().Select(p => (string)G(p, "Name")).ToList();
        int k = names.IndexOf(passName);
        if (k < 0) throw new Exception("no worldgen pass named '" + passName + "'; registered: " + string.Join(", ", names));
        return names.Take(k).ToList();
    }
}
