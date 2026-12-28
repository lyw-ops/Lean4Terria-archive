// Leaf skeleton for a worldgen-pass leaf. `leafkit new <leaf> --family worldgen-pass:<pass name>` copies this to <leaf>/ProbeLeaf.cs with
// PassUnderTest filled in and writes Probe.cs = WorldGenPass.cs + ProbeLeaf.cs (rerun make_probe.py after every edit; capture compiles Probe.cs only).
// RunOriginal() is complete: run the REAL previous passes, snapshot, run the REAL pass under test, snapshot.
// Case in : {"seed", "w", "h", "flags": {drunk, remix, getGood, notTheBees, dontStarve, tenth, noSurface, surfaceIsInSpace, dualDungeons, surfaceIsDesert, skyblock}}
// Case out: whatever the pass writes (world snapshot + GenVars/Main values it changes) -- add the inputs it reads to `c` (they land in "in").
// Reference leaf: .lake/original-world-gen-dunes-ocean-sand (ProbeLeaf.cs). Pass names are the AddPasses names ("Terrain", "Dunes", "Ocean Sand", ...).
static partial class Probe
{
    const bool NeedsWorldInit = true;
    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }   // cases come from gen_cases.py

    const string PassUnderTest = "TODO pass name";                                // an AddPasses name, e.g. "Sand Patches" (`leafkit new` fills it in)

    // every pass registered before PassUnderTest, in AddPasses order (taken from the real registered list; no hand-kept array)
    static List<string> PreviousPasses()
    {
        var names = WgRegisteredPasses().Select(p => (string)G(p, "Name")).ToList();
        int k = names.IndexOf(PassUnderTest);
        if (k < 0) throw new Exception("no worldgen pass named '" + PassUnderTest + "'; registered: " + string.Join(", ", names));
        return names.Take(k).ToList();
    }

    static void RunOriginal(Dictionary<string, object> c)
    {
        int seed = I(c["seed"]), mx = I(c["w"]), my = I(c["h"]);
        var fl = c.ContainsKey("flags") ? (Dictionary<string, object>)c["flags"] : null;
        WgInit();
        SF("Terraria.Main", "rand", WgRand(seed));
        WgNewWorld(mx, my); WgFlags(fl); WgReset(); WgFlags(fl);                    // Reset clears the world-seed flags: apply again
        foreach (var p in PreviousPasses()) WgRunPass(p, seed);                        // native world up to the previous pass
        c["w0"] = WgWorld();                                                         // input snapshot (+ record every static the pass reads here)
        WgRunPass(PassUnderTest, seed);                                              // the REAL pass: Main.rand = new UnifiedRandom(seed), Start(weight), Apply
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        RunOriginal(c);
        return new Dictionary<string, object> { ["w1"] = WgWorld(), ["randAfter"] = RandAfter() };
    }
}
