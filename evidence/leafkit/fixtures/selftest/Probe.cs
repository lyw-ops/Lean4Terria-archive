using System; using System.Collections.Generic;
// fixtures self-test: every scene (default size and a small one) + the standard player.
static partial class Probe {
  const bool NeedsWorldInit = true;
  static IEnumerable<Dictionary<string, object>> Generate() {
    foreach (var s in new[] { "flat", "pool", "house", "cave" }) {
      yield return new Dictionary<string, object> { ["scene"] = s };
      yield return new Dictionary<string, object> { ["scene"] = s, ["w"] = 80L, ["h"] = 60L, ["surface"] = 20L, ["rock"] = 35L, ["seed"] = 7L };
    }
  }
  static Dictionary<string, object> Case(Dictionary<string, object> c) {
    var d = Scene((string)c["scene"], c.ContainsKey("w") ? I(c["w"]) : 200, c.ContainsKey("h") ? I(c["h"]) : 150,
                  c.ContainsKey("surface") ? I(c["surface"]) : 60, c.ContainsKey("rock") ? I(c["rock"]) : 90, c.ContainsKey("seed") ? I(c["seed"]) : 42);
    return new Dictionary<string, object> { ["fixture"] = d, ["player"] = StandardPlayer() };
  }
}
