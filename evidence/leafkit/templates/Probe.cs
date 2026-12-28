using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;

// Leaf part of the probe (copy to <leaf>/Probe.cs). Compiled together with leafkit/templates/ProbeHost.cs, which
// provides Main, assembly resolution, en-US culture/language, ndjson I/O and helpers: T(), Field(), SF(), G(), S(), M(),
// New(), Bits(float|double), F32(bits), F64(bits), I(), L(), B(). Never put raw floats in the output; use Bits().
static partial class Probe
{
    // ---------------- leaf code: edit below ----------------
    const bool NeedsWorldInit = false;   // Main instance + Initialize_TileAndNPCData1 + en-US language

    static IEnumerable<Dictionary<string, object>> Generate()   // used when no cases file is given
    {
        yield break;
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        throw new NotImplementedException("fill in: call the original method once, return observed fields");
    }
    // ---------------- leaf code: edit above ----------------
}
