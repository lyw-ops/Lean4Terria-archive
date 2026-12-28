// Leaf part for worldgen-pass "Dunes" (pass 001, WorldGen/<>c.<AddPasses>b__285_1) and "Ocean Sand" (pass 002, b__285_2).
// Probe.cs = ../leafkit/templates/WorldGenPass.cs + this file (make_probe.py). One case = one native world:
//   Terrain (real pass 000) -> snapshot w0 -> Dunes (real) -> snapshot w1 -> Ocean Sand (real) -> snapshot w2.
// in : seed, w, h, flags, w0, env (everything pass 001 reads), config, clouds, setupTicks
// out: w1, after1 (state after Dunes = input of Ocean Sand), w2, after2
static partial class Probe
{
    const bool NeedsWorldInit = true;
    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }   // cases come from gen_cases.py

    static object RandRect(object r) { return r; }

    static List<object> Pyr(string f)
    {
        var a = (int[])SF("Terraria.WorldBuilding.GenVars", f);
        var l = new List<object>(); if (a != null) foreach (var v in a) l.Add(v); return l;
    }

    static Dictionary<string, object> Env(int seed)
    {
        Func<string, object> gv = n => SF("Terraria.WorldBuilding.GenVars", n);
        Func<string, bool> secret = n => (bool)M("Terraria.WorldGen+SecretSeed", "get_Enabled").Invoke(SF("Terraria.WorldGen+SecretSeed", n), null);
        double nanSrc = -(double)Terraria.Main.maxTilesX;   // runtime NaN -> int: CPU dependent (arm64 0, x86_64 int.MinValue)
        var e = new Dictionary<string, object>
        {
            ["maxTilesX"] = Terraria.Main.maxTilesX, ["maxTilesY"] = Terraria.Main.maxTilesY,
            ["worldSurface"] = Bits(Terraria.Main.worldSurface), ["rockLayer"] = Bits(Terraria.Main.rockLayer),
            ["jungleOriginX"] = gv("jungleOriginX"), ["snowOriginLeft"] = gv("snowOriginLeft"), ["snowOriginRight"] = gv("snowOriginRight"),
            ["leftBeachEnd"] = gv("leftBeachEnd"), ["rightBeachStart"] = gv("rightBeachStart"),
            ["numPyr"] = gv("numPyr"), ["pyrX"] = Pyr("PyrX"), ["pyrY"] = Pyr("PyrY"),
            ["denyAll"] = (bool)M("Terraria.WorldGen+Skyblock", "get_denyAllGeneration").Invoke(null, null),
            ["noSurface"] = secret("noSurface"), ["dualDungeons"] = secret("dualDungeons"), ["surfaceIsDesert"] = secret("surfaceIsDesert"),
            ["drunk"] = (bool)SF("Terraria.WorldGen", "drunkWorldGen"),
            ["nanToInt"] = (int)Math.Sqrt(nanSrc)
        };
        return e;
    }

    static object Range(object r) => new Dictionary<string, object> { ["min"] = I(G(r, "Minimum")), ["max"] = I(G(r, "Maximum")), ["scaleWith"] = I(G(r, "ScaleWith")) };

    static Dictionary<string, object> Config()
    {
        var pc = WgConfig("Dunes"); var conf = WgConfObject();
        var rangeT = T("Terraria.WorldBuilding.WorldGenRange");
        var count = WgGetT(pc, rangeT, "Count");
        var biome = WgCreateBiome(T("Terraria.GameContent.Biomes.DunesBiome"));
        return new Dictionary<string, object>
        {
            ["count"] = Range(count), ["chanceOfPyramid"] = Bits(WgGet<double>(pc, "ChanceOfPyramid")),
            ["singleDunesWidth"] = Range(G(biome, "_singleDunesWidth")), ["heightScale"] = Bits((double)G(biome, "_heightScale"))
        };
    }

    // DungeonCrawler.SetupDungeonGenVarVariables only draws from genRand (no tile effect): measure how many Next() calls it makes
    static List<object> SetupTicks(int seed, bool dual)
    {
        var setup = M("Terraria.GameContent.Generation.Dungeon.DungeonCrawler", "SetupDungeonGenVarVariables");
        var cur = M("Terraria.WorldBuilding.GenVars", "get_CurrentDungeonGenVars"); var setCur = M("Terraria.WorldBuilding.GenVars", "set_CurrentDungeon");
        var r = WgRand(seed); var res = new List<object>();
        SF("Terraria.Main", "rand", r);   // the method also draws from WorldGen.genRand (= Main.rand), so measure on that generator
        setup.Invoke(null, new object[] { cur.Invoke(null, null), r }); int t1 = WgRandTicks(seed, r, 64); res.Add(t1);
        if (dual)
        {
            setCur.Invoke(null, new object[] { 1 });
            setup.Invoke(null, new object[] { cur.Invoke(null, null), r }); res.Add(WgRandTicks(seed, r, 128) - t1);
            setCur.Invoke(null, new object[] { 0 });
        }
        return res;
    }

    // ReLogic.Utilities.Vector2D.Lerp(a, b, t): [ax, bx, t, resultX] as bits (the formal module's lerpD must reproduce them)
    static List<object> LerpSamples()
    {
        var vt = T("Terraria.Utils").GetMethods(F).First(m => m.Name == "ToVector2D").ReturnType;
        var lerp = vt.GetMethod("Lerp", F, null, new[] { vt, vt, typeof(double) }, null);
        var rnd = new Random(20261120); var res = new List<object>();
        for (int k = 0; k < 400; k++)
        {
            double ax = (rnd.NextDouble() - 0.5) * 10000, bx = (rnd.NextDouble() - 0.5) * 10000, t = k % 5 == 0 ? rnd.Next(0, 3) / 2.0 : rnd.NextDouble();
            var r = lerp.Invoke(null, new object[] { New(vt, ax, 1.5), New(vt, bx, 2.5), t });
            res.Add(new List<object> { Bits(ax), Bits(bx), Bits(t), Bits((double)G(r, "X")) });
        }
        return res;
    }

    static Dictionary<string, object> After()
    {
        var st = SF("Terraria.WorldBuilding.GenVars", "structures"); var rects = new List<object>();
        foreach (var r in (IEnumerable)G(st, "_structures")) rects.Add(I(G(r, "X")) + "," + I(G(r, "Y")) + "," + I(G(r, "Width")) + "," + I(G(r, "Height")));
        var e = Env(0);
        return new Dictionary<string, object> { ["numPyr"] = e["numPyr"], ["pyrX"] = e["pyrX"], ["pyrY"] = e["pyrY"], ["structures"] = rects,
                                                ["rand1"] = RandAfter(), ["rand2"] = RandAfter() };
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        WgInit();
        int seed = I(c["seed"]), mx = I(c["w"]), my = I(c["h"]);
        var fl = (Dictionary<string, object>)c["flags"];
        SF("Terraria.Main", "rand", WgRand(seed));
        WgNewWorld(mx, my); WgFlags(fl); WgReset(); WgFlags(fl);
        WgRunPass("Terrain", seed);                                   // real pass 000 -> input snapshot of pass 001
        c["w0"] = WgWorld();
        c["env"] = Env(seed);
        c["config"] = Config();
        c["clouds"] = WgBoolTable(SF("Terraria.ID.TileID+Sets", "Clouds"));
        c["setupTicks"] = SetupTicks(seed, (bool)((Dictionary<string, object>)c["env"])["dualDungeons"]);
        var o = new Dictionary<string, object>();
        WgRunPass("Dunes", seed);
        o["w1"] = WgWorld(); o["after1"] = After();
        WgRunPass("Ocean Sand", seed);
        o["w2"] = WgWorld(); o["after2"] = After();
        o["lerp"] = LerpSamples();
        return o;
    }
}
