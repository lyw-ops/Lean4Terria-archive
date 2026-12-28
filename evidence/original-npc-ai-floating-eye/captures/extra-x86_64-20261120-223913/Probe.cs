using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using Microsoft.Xna.Framework;

// Probe for NPC.AI_002_FloatingEye (Demon Eye family). Two case kinds, both recorded by Cecil hooks (Patch.cs):
//   "traj"   : NPC.NewNPC(netID) on a fixture scene, then the real NPC.UpdateNPC(slot) every frame (original physics,
//              collisions, TargetClosest, despawn); scripted player teleports, day/night flips and StrikeNPC hits between
//              frames. Every AI_002 call inside the loop is one recorded frame (state before/after, callee returns, RNG).
//   "single" : one direct AI_002_FloatingEye call on an entity whose fields were set from the case (branch coverage).
// A record is {"in": case, "out": {"frames": [...], "tilesChecksum", "slot", "ticks"}}; floats only as IEEE bits.
static partial class Probe
{
    const bool NeedsWorldInit = true;
    // modeled fields: position/velocity... everything AI_002's Demon Eye path reads or writes (order = array order in frames)
    static readonly string[] STATE = { "type", "position.X", "position.Y", "velocity.X", "velocity.Y", "oldVelocity.X", "oldVelocity.Y",
        "netOffset.X", "netOffset.Y", "direction", "directionY", "target", "timeLeft", "noGravity", "noTileCollide", "collideX", "collideY",
        "wet", "netUpdate", "despawnEncouraged", "scale", "width", "height" };
    // fields the Demon Eye path must NOT touch: read before and after, the probe reports names that changed
    static readonly string[] PASS = { "ai[0]", "ai[1]", "ai[2]", "ai[3]", "localAI[0]", "localAI[1]", "localAI[2]", "localAI[3]", "life", "lifeMax",
        "alpha", "rotation", "spriteDirection", "frameCounter", "justHit", "lavaWet", "honeyWet", "oldDirection", "oldDirectionY", "oldTarget",
        "confused", "boss", "aiStyle", "active", "friendly", "dontTakeDamage" };
    static readonly Dictionary<string, string> Checksums = new Dictionary<string, string>();

    // ---------------- hooks (public static; called from the patched Terraria.exe) ----------------
    static bool inAi; static object rawTarget; static long rawCount;
    static Dictionary<string, object> cur; static List<object> frames, tcs, dusts; static object[] pass0;
    public static void OnRaw(object r) { if (ReferenceEquals(r, rawTarget)) rawCount++; }
    static object[] Row(object npc) => STATE.Select(p => Enc(GetPath(npc, p))).ToArray();
    public static void OnAiEnter(object npc)
    {
        inAi = true; tcs = new List<object>(); dusts = new List<object>();
        cur = new Dictionary<string, object> { ["pre"] = Row(npc), ["rawBefore"] = rawCount, ["ctx"] = Ctx(npc) };
        pass0 = PASS.Select(p => Enc(GetPath(npc, p))).ToArray();
    }
    public static void OnAiExit(object npc)
    {
        cur["post"] = Row(npc); cur["rawAfter"] = rawCount; cur["peek"] = Peek();
        var touched = new List<object>(); var p1 = PASS.Select(p => Enc(GetPath(npc, p))).ToArray();
        for (int i = 0; i < PASS.Length; i++) if (!Equals(pass0[i], p1[i])) touched.Add(PASS[i]);
        cur["touched"] = touched; cur["tc"] = tcs; cur["dust"] = dusts;
        frames.Add(cur); inAi = false;
    }
    public static void OnTcEnter(object npc, bool face)
    {
        if (!inAi) return;
        tcs.Add(new Dictionary<string, object> { ["face"] = face, ["pre"] = new object[] { Enc(G(npc, "target")), Enc(G(npc, "direction")), Enc(G(npc, "directionY")),
            Enc(G(npc, "netUpdate")), Enc(GetPath(npc, "position.X")), Enc(GetPath(npc, "position.Y")), Enc(G(npc, "width")), Enc(G(npc, "height")) } });
    }
    public static void OnTcExit(object npc)
    {
        if (!inAi) return;
        ((Dictionary<string, object>)tcs[tcs.Count - 1])["post"] = new object[] { Enc(G(npc, "target")), Enc(G(npc, "direction")), Enc(G(npc, "directionY")), Enc(G(npc, "netUpdate")) };
    }
    public static int OnCombatText(Rectangle r, Color c, string text, bool dramatic, bool dot) { return 100; }
    public static void OnFindFrame(object npc) { }
    public static void OnTownData(int type, int slot) { }
    public static int OnNewDust(Vector2 p, int w, int h, int type, float sx, float sy, int alpha, Color c, float scale)
    {
        if (inAi) dusts.Add(new object[] { (long)Bits(p.X), (long)Bits(p.Y), (long)w, (long)h, (long)type, (long)Bits(sx), (long)Bits(sy), (long)alpha, (long)c.PackedValue, (long)Bits(scale) });
        return 6000;
    }

    // ---------------- helpers ----------------
    static Dictionary<string, object> Ctx(object npc)
    {
        int t = I(G(npc, "target"));
        var pl = (Array)SF("Terraria.Main", "player");
        bool grave = false;
        if (t >= 0 && t < pl.Length) grave = (bool)T("Terraria.Player").GetProperty("ZoneGraveyard", F).GetValue(pl.GetValue(t));
        return new Dictionary<string, object> { ["day"] = (bool)M("Terraria.Main", "IsItDay").Invoke(null, null),
            ["ws"] = (long)Bits((double)SF("Terraria.Main", "worldSurface")), ["grave"] = grave };
    }
    static long Peek()
    {
        var r = SF("Terraria.Main", "rand"); var t = r.GetType(); var c = FormatterServices.GetUninitializedObject(t);
        foreach (var f in t.GetFields(F)) { if (f.IsStatic) continue; var v = f.GetValue(r); if (v is int[] a) v = a.Clone(); f.SetValue(c, v); }
        return Convert.ToInt64(t.GetMethod("Next", new[] { typeof(int) }).Invoke(c, new object[] { 1 << 30 }));
    }
    static void EnsureDust()
    {
        var arr = (Array)SF("Terraria.Main", "dust");
        var et = arr.GetType().GetElementType();
        for (int i = 0; i < arr.Length; i++) if (arr.GetValue(i) == null) arr.SetValue(New(et), i);
    }
    static void Player(Dictionary<string, object> std, long dx, long dy)
    {
        var p = ((Array)SF("Terraria.Main", "player")).GetValue(I(std["slot"]));
        SetPath(p, "position.X", (long)Bits(F32(std["x"]) + dx)); SetPath(p, "position.Y", (long)Bits(F32(std["y"]) + dy));
    }
    static MethodInfo Strike() => T("Terraria.NPC").GetMethods(F).Where(m => m.Name == "StrikeNPCNoInteraction").OrderBy(m => m.GetParameters().Length).First();
    static void Hit(object npc, Dictionary<string, object> ev)
    {
        var m = Strike(); var ps = m.GetParameters();
        var args = new object[ps.Length];
        for (int i = 0; i < ps.Length; i++) args[i] = ps[i].ParameterType == typeof(int) ? (object)0 : ps[i].ParameterType == typeof(float) ? 0f : ps[i].ParameterType == typeof(bool) ? (object)false : null;
        args[0] = I(ev["dmg"]); args[1] = F32(ev["kb"]); args[2] = I(ev["dir"]);
        for (int i = 3; i < ps.Length; i++) if (ps[i].Name == "noEffect") args[i] = true;
        m.Invoke(npc, args);
    }
    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        var fx = (Dictionary<string, object>)c["fixture"];
        BuildScene(fx);
        var key = string.Join(",", fx.OrderBy(kv => kv.Key).Select(kv => kv.Key + "=" + kv.Value));
        if (!Checksums.TryGetValue(key, out var tc)) Checksums[key] = tc = TilesChecksum().ToString();
        EnsureDust();
        // the fixture's solid tile types (the headless host does not run the tile-property initialiser): dirt, stone, grass, wood
        var solid = (bool[])SF("Terraria.Main", "tileSolid"); foreach (var tt in new[] { 0, 1, 2, 30 }) solid[tt] = true;
        var std = StandardPlayer();
        SF("Terraria.Main", "dayTime", c.ContainsKey("day") && B(c["day"])); SF("Terraria.Main", "time", 0.0);
        var pl = ((Array)SF("Terraria.Main", "player")).GetValue(I(std["slot"]));
        if (c.ContainsKey("grave")) T("Terraria.Player").GetProperty("ZoneGraveyard", F).SetValue(pl, B(c["grave"]));
        var rnd = New(T("Terraria.Utilities.UnifiedRandom"), I(c["seed"]));
        SF("Terraria.Main", "rand", rnd); rawTarget = rnd; rawCount = 0; frames = new List<object>();
        string kind = (string)c["kind"]; int slot = 0; int ticks = 0;
        if (kind == "single")
        {
            var e = NewEntity("NPC", I(c["type"]), 0);
            ApplyState(e, (Dictionary<string, object>)c["state"]);
            if (c.ContainsKey("player")) Player(std, L(((List<object>)c["player"])[0]), L(((List<object>)c["player"])[1]));
            e.GetType().GetMethod("AI_002_FloatingEye", F).Invoke(e, null); ticks = 1;
        }
        else
        {
            long px = (long)Math.Round(F32(std["x"])), py = (long)Math.Round(F32(std["y"]));
            var sp = (List<object>)c["spawn"];
            var nn = T("Terraria.NPC").GetMethods(F).Single(m => m.Name == "NewNPC" && m.GetParameters().Length == 10);
            try { slot = I(nn.Invoke(null, new object[] { null, (int)(px + L(sp[0])), (int)(py + L(sp[1])), I(c["type"]), 0, 0f, 0f, 0f, 0f, 255 })); }
            catch (TargetInvocationException ex) { var e = ex.InnerException; var chain = ""; while (e != null) { chain += e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault() + " || "; e = e.InnerException; } throw new Exception(chain); }
            var npc = ((Array)SF("Terraria.Main", "npc")).GetValue(slot);
            var script = ((List<object>)c["script"]).Cast<Dictionary<string, object>>().ToList();
            int n = I(c["frames"]);
            for (int f = 0; f < n; f++)
            {
                foreach (var ev in script.Where(s => I(s["f"]) == f))
                {
                    var op = (string)ev["op"];
                    if (op == "player") Player(std, L(ev["dx"]), L(ev["dy"]));
                    else if (op == "day") { SF("Terraria.Main", "dayTime", B(ev["v"])); }
                    else if (op == "grave") T("Terraria.Player").GetProperty("ZoneGraveyard", F).SetValue(pl, B(ev["v"]));
                    else if (op == "hit") Hit(npc, ev);
                    else throw new Exception("script op " + op);
                }
                if (!B(G(npc, "active"))) break;
                try { npc.GetType().GetMethod("UpdateNPC", F, null, new[] { typeof(int) }, null).Invoke(npc, new object[] { slot }); }
                catch (TargetInvocationException ex) { var e = ex.InnerException; var chain = "frame " + f + ": "; while (e != null) { chain += e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault() + " || "; e = e.InnerException; } throw new Exception(chain); }
                ticks++;
            }
        }
        return new Dictionary<string, object> { ["frames"] = frames, ["tilesChecksum"] = tc, ["slot"] = (long)slot, ["ticks"] = (long)ticks,
            ["fields"] = STATE, ["activeAtEnd"] = B(G(((Array)SF("Terraria.Main", "npc")).GetValue(slot), "active")) };
    }
    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }
}
