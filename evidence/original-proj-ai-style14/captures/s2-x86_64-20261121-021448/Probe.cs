using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;

// Probe for Projectile.AI() with aiStyle 14 (Glowstick, type 50). Two case kinds, both recorded by Cecil hooks (Patch.cs):
//   "traj"   : Projectile.NewProjectile(type) on a fixture scene, then the real Projectile.Update(slot) every frame (original
//              gravity/collision/wet code around AI); scripted velocity kicks and teleports between frames. Every AI() call
//              inside the loop is one recorded frame (state before/after, raw RNG counter).
//   "refuse" : no original call; the entity state of a type/aiStyle outside the leaf's claim, for the replay's refusal check
//   "single" : one direct AI() call on an entity whose fields were set from the case (branch coverage).
// A record is {"in": case, "out": {"frames": [...], "tilesChecksum", "slot", "ticks", "fields"}}; floats only as IEEE bits.
static partial class Probe
{
    const bool NeedsWorldInit = true;
    // modeled fields (the Glowstick path of the aiStyle-14 branch reads/writes exactly these; order = array order in frames)
    static readonly string[] STATE = { "type", "aiStyle", "velocity.X", "velocity.Y", "ai[0]", "rotation", "netUpdate" };
    // fields the path must NOT touch: read before and after, the probe reports names that changed
    static readonly string[] PASS = { "position.X", "position.Y", "ai[1]", "ai[2]", "localAI[0]", "localAI[1]", "localAI[2]", "timeLeft", "direction",
        "spriteDirection", "alpha", "frame", "frameCounter", "penetrate", "owner", "tileCollide", "active", "friendly", "hostile", "damage",
        "width", "height", "wet", "lavaWet", "honeyWet", "scale", "extraUpdates", "light", "knockBack", "minion", "npcProj", "ignoreWater" };
    static readonly Dictionary<string, string> Checksums = new Dictionary<string, string>();
    static string lastKey = null, lastKind = null;

    // ---------------- hooks (public static; called from the patched Terraria.exe) ----------------
    static bool inAi; static object rawTarget; static long rawCount;
    static Dictionary<string, object> cur; static List<object> frames; static object[] pass0;
    public static void OnRaw(object r) { if (ReferenceEquals(r, rawTarget)) rawCount++; }
    static object[] Row(object p) => STATE.Select(s => Enc(GetPath(p, s))).ToArray();
    public static void OnAiEnter(object p)
    {
        inAi = true;
        cur = new Dictionary<string, object> { ["pre"] = Row(p), ["rawBefore"] = rawCount };
        pass0 = PASS.Select(s => Enc(GetPath(p, s))).ToArray();
    }
    public static void OnAiExit(object p)
    {
        cur["post"] = Row(p); cur["rawAfter"] = rawCount; cur["peek"] = Peek();
        var touched = new List<object>(); var p1 = PASS.Select(s => Enc(GetPath(p, s))).ToArray();
        for (int i = 0; i < PASS.Length; i++) if (!Equals(pass0[i], p1[i])) touched.Add(PASS[i]);
        cur["touched"] = touched;
        frames.Add(cur); inAi = false;
    }

    public static void OnAddLight(int i, int j, float r, float g, float b) { }   // Patch.cs: lighting engine is absent headless

    // ---------------- helpers ----------------
    static long Peek()
    {
        var r = SF("Terraria.Main", "rand"); var t = r.GetType(); var c = FormatterServices.GetUninitializedObject(t);
        foreach (var f in t.GetFields(F)) { if (f.IsStatic) continue; var v = f.GetValue(r); if (v is int[] a) v = a.Clone(); f.SetValue(c, v); }
        return Convert.ToInt64(t.GetMethod("Next", new[] { typeof(int) }).Invoke(c, new object[] { 1 << 30 }));
    }
    static string Chain(Exception ex, string pre)
    {
        var e = ex.InnerException ?? ex; var chain = pre;
        while (e != null) { chain += e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault() + " || "; e = e.InnerException; }
        return chain;
    }
    static void EnsureDust()
    {
        var arr = (Array)SF("Terraria.Main", "dust");
        var et = arr.GetType().GetElementType();
        for (int i = 0; i < arr.Length; i++) if (arr.GetValue(i) == null) arr.SetValue(New(et), i);
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        var fx = (Dictionary<string, object>)c["fixture"];
        var key = string.Join(",", fx.OrderBy(kv => kv.Key).Select(kv => kv.Key + "=" + kv.Value));
        string kind0 = (string)c["kind"];
        // Rebuilding the 200x150 scene dominates the run time. A direct AI() call (and a refusal record) never writes a tile, so
        // consecutive "single"/"refuse" cases on the same fixture reuse the world; after a trajectory (Update loop) it is rebuilt.
        bool reuse = key == lastKey && kind0 != "traj" && lastKind != "traj" && Checksums.ContainsKey(key);
        if (!reuse) { BuildScene(fx); lastKey = key; }
        lastKind = kind0;
        if (!Checksums.TryGetValue(key, out var tc)) Checksums[key] = tc = TilesChecksum().ToString();
        EnsureDust();
        // the fixture's solid tile types (the headless host does not run the tile-property initialiser): dirt, stone, grass, wood
        var solid = (bool[])SF("Terraria.Main", "tileSolid"); foreach (var tt in new[] { 0, 1, 2, 30 }) solid[tt] = true;
        var std = StandardPlayer();
        var rnd = New(T("Terraria.Utilities.UnifiedRandom"), I(c["seed"]));
        SF("Terraria.Main", "rand", rnd); rawTarget = rnd; rawCount = 0; frames = new List<object>();
        string kind = (string)c["kind"]; int slot = 0; int ticks = 0; object proj;
        if (kind == "refuse")
        {
            // no original call: records the state of a projectile this leaf does not claim (other type / other aiStyle) as set up by
            // SetDefaults + the case, so the replay can require `step` to answer `none` for it
            proj = NewEntity("Projectile", I(c["type"]), 0);
            ApplyState(proj, (Dictionary<string, object>)c["state"]);
            frames.Add(new Dictionary<string, object> { ["pre"] = Row(proj), ["post"] = Row(proj), ["touched"] = new List<object>(),
                ["rawBefore"] = 0L, ["rawAfter"] = 0L, ["peek"] = Peek() });
        }
        else if (kind == "single")
        {
            proj = NewEntity("Projectile", I(c["type"]), 0);
            ApplyState(proj, (Dictionary<string, object>)c["state"]);
            proj.GetType().GetMethod("AI", Type.EmptyTypes).Invoke(proj, null); ticks = 1;
        }
        else
        {
            var sp = (List<object>)c["spawn"]; var v = (List<object>)c["vel"];
            float px = F32(std["x"]) + (float)L(sp[0]), py = F32(std["y"]) + (float)L(sp[1]);
            var np = T("Terraria.Projectile").GetMethods(F).Single(m => m.Name == "NewProjectile" && m.GetParameters().Length == 13);
            var ps = np.GetParameters(); var args = new object[ps.Length];
            for (int i = 0; i < ps.Length; i++) args[i] = ps[i].ParameterType.IsValueType ? Activator.CreateInstance(ps[i].ParameterType) : null;
            args[1] = px; args[2] = py; args[3] = F32(v[0]); args[4] = F32(v[1]); args[5] = I(c["type"]); args[6] = 0; args[7] = 0f; args[8] = I(std["slot"]);
            try { slot = I(np.Invoke(null, args)); } catch (TargetInvocationException ex) { throw new Exception(Chain(ex, "NewProjectile: ")); }
            proj = ((Array)SF("Terraria.Main", "projectile")).GetValue(slot);
            var script = ((List<object>)c["script"]).Cast<Dictionary<string, object>>().ToList();
            int n = I(c["frames"]);
            var upd = proj.GetType().GetMethod("Update", F, null, new[] { typeof(int) }, null);
            for (int f = 0; f < n; f++)
            {
                foreach (var ev in script.Where(s => I(s["f"]) == f))
                {
                    var op = (string)ev["op"];
                    if (op == "vel") { SetPath(proj, "velocity.X", L(ev["vx"])); SetPath(proj, "velocity.Y", L(ev["vy"])); }
                    else if (op == "pos") { SetPath(proj, "position.X", L(ev["x"])); SetPath(proj, "position.Y", L(ev["y"])); }
                    else if (op == "ai0") SetPath(proj, "ai[0]", L(ev["v"]));
                    else throw new Exception("script op " + op);
                }
                if (!B(G(proj, "active"))) break;
                try { upd.Invoke(proj, new object[] { slot }); } catch (TargetInvocationException ex) { throw new Exception(Chain(ex, "frame " + f + ": ")); }
                ticks++;
            }
        }
        return new Dictionary<string, object> { ["frames"] = frames, ["tilesChecksum"] = tc, ["slot"] = (long)slot, ["ticks"] = (long)ticks,
            ["fields"] = STATE, ["activeAtEnd"] = B(G(proj, "active")) };
    }
    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }
}
