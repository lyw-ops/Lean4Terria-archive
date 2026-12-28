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
