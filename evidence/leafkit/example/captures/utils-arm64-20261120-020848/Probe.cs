using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;

// Example leaf probe: one real call of Terraria.Utils.Clamp<int>, Clamp<float> or GetLerpValue(float...) per case.
static partial class Probe
{
    const bool NeedsWorldInit = false;   // pure static helpers: no Main instance / language needed

    static MethodInfo clampInt, clampSingle, lerp;

    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }   // cases come from cases.ndjson

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        var utils = T("Terraria.Utils");
        if (clampInt == null)
        {
            var g = utils.GetMethods(F).Single(m => m.Name == "Clamp" && m.IsGenericMethodDefinition);
            clampInt = g.MakeGenericMethod(typeof(int));
            clampSingle = g.MakeGenericMethod(typeof(float));
            lerp = utils.GetMethod("GetLerpValue", F, null, new[] { typeof(float), typeof(float), typeof(float), typeof(bool) }, null);
        }
        switch ((string)c["m"])
        {
            case "clampInt":
                return new Dictionary<string, object> { ["r"] = (int)clampInt.Invoke(null, new object[] { I(c["v"]), I(c["lo"]), I(c["hi"]) }) };
            case "clampSingle":
                return new Dictionary<string, object> { ["r"] = Bits((float)clampSingle.Invoke(null, new object[] { F32(c["v"]), F32(c["lo"]), F32(c["hi"]) })) };
            case "lerp":
                return new Dictionary<string, object> { ["r"] = Bits((float)lerp.Invoke(null, new object[] { F32(c["from"]), F32(c["to"]), F32(c["t"]), B(c["c"]) })) };
        }
        throw new ArgumentException("unknown method " + c["m"]);
    }
}
