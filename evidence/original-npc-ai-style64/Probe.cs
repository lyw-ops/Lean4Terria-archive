using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using Microsoft.Xna.Framework;

// Probe for the aiStyle 64 branch of NPC.AI() (Firefly 355, Lightning Bug 358, Lavafly 654, Faeling 677). Two case kinds, both
// recorded by Cecil hooks (Patch.cs):
//   "traj"   : NPC.NewNPC(type) on a fixture scene, then the real NPC.UpdateNPC(slot) every frame (original physics, collisions,
//              TargetClosest, despawn); scripted player teleports, extra players, hostile NPCs, day/night flips and real hits
//              between frames. Every aiStyle-64 NPC.AI() call inside the loop is one recorded frame.
//   "single" : one direct NPC.AI() call on an entity whose fields were set from the case (branch coverage).
// A record is {"in": case, "out": {"frames": [...], "tilesChecksum", "solid", ...}}; floats only as IEEE bits.
static partial class Probe
{
    const bool NeedsWorldInit = true;
    // modeled fields (order = array order in frames)
    static readonly string[] STATE = { "type", "position.X", "position.Y", "velocity.X", "velocity.Y", "ai[0]", "ai[1]", "ai[3]",
        "localAI[0]", "localAI[1]", "localAI[2]", "localAI[3]", "direction", "directionY", "target", "netUpdate", "scale", "rotation",
        "collideX", "width", "height" };
    // fields the aiStyle-64 branch must NOT touch: read before and after, the probe reports names that changed
    static readonly string[] PASS = { "ai[2]", "oldVelocity.X", "oldVelocity.Y", "netOffset.X", "netOffset.Y", "timeLeft", "noGravity",
        "noTileCollide", "collideY", "wet", "despawnEncouraged", "life", "lifeMax", "alpha", "spriteDirection", "frameCounter", "justHit",
        "lavaWet", "honeyWet", "oldDirection", "oldDirectionY", "oldTarget", "confused", "boss", "aiStyle", "active", "friendly",
        "dontTakeDamage", "damage" };
    static readonly Dictionary<string, string> Checksums = new Dictionary<string, string>();

    // ---------------- hooks (public static; called from the patched Terraria.exe) ----------------
    static bool inAi; static object rawTarget; static long rawCount;
    static Dictionary<string, object> cur; static List<object> frames, tcs, lights; static object[] pass0;
    public static void OnRaw(object r) { if (ReferenceEquals(r, rawTarget)) rawCount++; }
    static object[] Row(object npc) => STATE.Select(p => Enc(GetPath(npc, p))).ToArray();
    public static void OnAiEnter(object npc)
    {
        if (I(G(npc, "aiStyle")) != 64) return;
        inAi = true; tcs = new List<object>(); lights = new List<object>();
        cur = new Dictionary<string, object> { ["pre"] = Row(npc), ["rawBefore"] = rawCount, ["ctx"] = Ctx(npc) };
        pass0 = PASS.Select(p => Enc(GetPath(npc, p))).ToArray();
    }
    public static void OnAiExit(object npc)
    {
        if (!inAi) return;
        cur["post"] = Row(npc); cur["rawAfter"] = rawCount; cur["peek"] = Peek();
        var touched = new List<object>(); var p1 = PASS.Select(p => Enc(GetPath(npc, p))).ToArray();
        for (int i = 0; i < PASS.Length; i++) if (!Equals(pass0[i], p1[i])) touched.Add(PASS[i]);
        cur["touched"] = touched; cur["tc"] = tcs; cur["light"] = lights;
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
    public static void OnAddLight(int i, int j, float r, float g, float b)
    {
        if (inAi) lights.Add(new object[] { (long)i, (long)j, (long)Bits(r), (long)Bits(g), (long)Bits(b) });
    }
    public static int OnCombatText(Rectangle r, Color c, string text, bool dramatic, bool dot) { return 100; }
    public static void OnFindFrame(object npc) { }
    public static void OnTownData(int type, int slot) { }
    public static int OnNewDust(Vector2 p, int w, int h, int type, float sx, float sy, int alpha, Color c, float scale) { return 6000; }

    // ---------------- helpers ----------------
    static object Body(object e) => new object[] { Enc(GetPath(e, "position.X")), Enc(GetPath(e, "position.Y")), Enc(G(e, "width")), Enc(G(e, "height")) };
    /// everything the branch reads through statics and other entities, as the call saw it
    static Dictionary<string, object> Ctx(object npc)
    {
        var pl = (Array)SF("Terraria.Main", "player"); var nn = (Array)SF("Terraria.Main", "npc");
        var players = new List<object>(); var npcs = new List<object>();
        for (int i = 0; i < pl.Length; i++)
        {
            var p = pl.GetValue(i); if (p == null) continue;
            bool act = B(G(p, "active")); float px = (float)GetPath(p, "position.X"), py = (float)GetPath(p, "position.Y");
            if (act || px != 0f || py != 0f) players.Add(new object[] { (long)i, act, (long)Bits(px), (long)Bits(py), Enc(G(p, "width")), Enc(G(p, "height")) });
        }
        for (int i = 0; i < nn.Length; i++)
        {
            var n = nn.GetValue(i); if (n == null) continue;
            bool act = B(G(n, "active"));
            // active slots, and dead slots that still look dangerous (damage > 0 at a real position): the branch must ignore them
            if (!act && !(I(G(n, "damage")) > 0 && ((float)GetPath(n, "position.X") != 0f || (float)GetPath(n, "position.Y") != 0f))) continue;
            npcs.Add(new object[] { (long)i, Enc(G(n, "damage")), B(G(n, "friendly")), (long)Bits((float)GetPath(n, "position.X")), (long)Bits((float)GetPath(n, "position.Y")),
                Enc(G(n, "width")), Enc(G(n, "height")), act });
        }
        return new Dictionary<string, object> { ["netMode"] = Enc(SF("Terraria.Main", "netMode")), ["day"] = B(SF("Terraria.Main", "dayTime")),
            ["ws"] = (long)Bits((double)SF("Terraria.Main", "worldSurface")), ["mtx"] = Enc(SF("Terraria.Main", "maxTilesX")), ["mty"] = Enc(SF("Terraria.Main", "maxTilesY")),
            ["maxNpcs"] = Enc(SF("Terraria.Main", "maxNPCs")), ["players"] = players, ["npcs"] = npcs };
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
    static void MovePlayer(Dictionary<string, object> std, int slot, long dx, long dy, bool activate)
    {
        var p = ((Array)SF("Terraria.Main", "player")).GetValue(slot);
        SetPath(p, "position.X", (long)Bits(F32(std["x"]) + dx)); SetPath(p, "position.Y", (long)Bits(F32(std["y"]) + dy));
        if (activate) { S(p, "active", true); S(p, "whoAmI", slot); }
    }
    static MethodInfo Strike() => T("Terraria.NPC").GetMethods(F).Where(m => m.Name == "StrikeNPCNoInteraction").OrderBy(m => m.GetParameters().Length).First();
    static void Hit(object npc, Dictionary<string, object> ev)
    {
        // a hit must not kill the critter (NPCLoot needs a client player): give it plenty of life first
        S(npc, "lifeMax", 1000); S(npc, "life", 1000);
        var m = Strike(); var ps = m.GetParameters();
        var args = new object[ps.Length];
        for (int i = 0; i < ps.Length; i++) args[i] = ps[i].ParameterType == typeof(int) ? (object)0 : ps[i].ParameterType == typeof(float) ? 0f : ps[i].ParameterType == typeof(bool) ? (object)false : null;
        args[0] = I(ev["dmg"]); args[1] = F32(ev["kb"]); args[2] = I(ev["dir"]);
        for (int i = 3; i < ps.Length; i++) if (ps[i].Name == "noEffect") args[i] = true;
        S(npc, "dontTakeDamage", false);
        try { m.Invoke(npc, args); } finally { S(npc, "dontTakeDamage", true); }
    }
    static MethodInfo NewNpcM() => T("Terraria.NPC").GetMethods(F).Single(m => m.Name == "NewNPC" && m.GetParameters().Length == 10);
    static int SpawnNpc(long x, long y, int type)
    {
        try { return I(NewNpcM().Invoke(null, new object[] { null, (int)x, (int)y, type, 0, 0f, 0f, 0f, 0f, 255 })); }
        catch (TargetInvocationException ex) { var e = ex.InnerException; var chain = ""; while (e != null) { chain += e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault() + " || "; e = e.InnerException; } throw new Exception(chain); }
    }
    /// moves the live NPC object in slot `from` to slot `to` (swapping with the inactive default object there)
    static void MoveNpcSlot(int from, int to)
    {
        if (from == to) return;
        var arr = (Array)SF("Terraria.Main", "npc"); var o = arr.GetValue(from); var other = arr.GetValue(to);
        arr.SetValue(o, to); arr.SetValue(other, from); S(o, "whoAmI", to); S(other, "whoAmI", from);
    }
    static string builtKey;
    static bool townReady;
    static void TownInit()
    {
        // Mono quirk: NewNPC -> GiveTownUniqueDataToNPCsThatNeedIt touches TownNPCProfiles, whose static constructor must run once with dedServ = true
        if (townReady) return; townReady = true;
        bool old = B(SF("Terraria.Main", "dedServ")); SF("Terraria.Main", "dedServ", true);
        try { System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle); }
        catch (Exception e) { Console.Error.WriteLine("TownNPCProfiles cctor: " + e); }
        SF("Terraria.Main", "dedServ", old);
    }
    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        var fx = (Dictionary<string, object>)c["fixture"];
        var key = string.Join(",", fx.OrderBy(kv => kv.Key).Select(kv => kv.Key + "=" + kv.Value));
        // the branch never writes a tile, so consecutive cases on the same fixture reuse the built world (a rebuild is ~1 s)
        if (key != builtKey) { BuildScene(fx); builtKey = key; }
        if (!Checksums.TryGetValue(key, out var tc)) Checksums[key] = tc = TilesChecksum().ToString();
        EnsureDust();
        // state left by the previous case in this process: no live NPCs, no extra players
        { var na = (Array)SF("Terraria.Main", "npc"); for (int i = 0; i < na.Length; i++) { var o = na.GetValue(i); if (o != null) S(o, "active", false); }
          var pa = (Array)SF("Terraria.Main", "player");
          for (int i = 0; i < pa.Length; i++) { var o = pa.GetValue(i); if (o == null) continue; S(o, "active", false); SetPath(o, "position.X", (long)0); SetPath(o, "position.Y", (long)0); } }
        // the fixture's solid tile types (the headless host does not run the tile-property initialiser): dirt, stone, grass, wood
        var solid = (bool[])SF("Terraria.Main", "tileSolid"); for (int i = 0; i < solid.Length; i++) solid[i] = false;
        var solidList = new List<object>();
        foreach (var tt in c.ContainsKey("solid") ? ((List<object>)c["solid"]).Select(v => I(v)).ToArray() : new[] { 0, 1, 2, 30 }) { solid[tt] = true; solidList.Add((long)tt); }
        var std = StandardPlayer();
        SF("Terraria.Main", "dayTime", c.ContainsKey("day") && B(c["day"])); SF("Terraria.Main", "time", 0.0);
        TownInit();
        SF("Terraria.Main", "netMode", c.ContainsKey("netMode") ? I(c["netMode"]) : 0);     // set every case: Main.netMode is process-wide state
        var rnd = New(T("Terraria.Utilities.UnifiedRandom"), I(c["seed"]));
        SF("Terraria.Main", "rand", rnd); rawTarget = rnd; rawCount = 0; frames = new List<object>();
        string kind = (string)c["kind"]; int slot = 0; int ticks = 0;
        if (kind == "single")
        {
            var e = NewEntity("NPC", I(c["type"]), 0);
            ApplyState(e, (Dictionary<string, object>)c["state"]);
            if (c.ContainsKey("player")) MovePlayer(std, I(std["slot"]), L(((List<object>)c["player"])[0]), L(((List<object>)c["player"])[1]), false);
            if (c.ContainsKey("player2")) MovePlayer(std, c.ContainsKey("player2slot") ? I(c["player2slot"]) : 1, L(((List<object>)c["player2"])[0]), L(((List<object>)c["player2"])[1]), !c.ContainsKey("player2inactive"));
            if (c.ContainsKey("hostile"))
            {
                var h = (List<object>)c["hostile"]; int hs = SpawnNpc(L(h[0]) + (long)Math.Round(F32(std["x"])), L(h[1]) + (long)Math.Round(F32(std["y"])), I(h[2]));
                if (c.ContainsKey("hostileslot")) { MoveNpcSlot(hs, I(c["hostileslot"])); hs = I(c["hostileslot"]); }
                if (c.ContainsKey("hostiledead")) S(((Array)SF("Terraria.Main", "npc")).GetValue(hs), "active", false);
            }
            e.GetType().GetMethod("AI", F, null, Type.EmptyTypes, null).Invoke(e, null); ticks = 1;
        }
        else
        {
            long px = (long)Math.Round(F32(std["x"])), py = (long)Math.Round(F32(std["y"]));
            var sp = (List<object>)c["spawn"];
            slot = SpawnNpc(px + L(sp[0]), py + L(sp[1]), I(c["type"]));
            var npc = ((Array)SF("Terraria.Main", "npc")).GetValue(slot);
            // hostile NPCs the script spawns would kill the critter on contact (NPCLoot needs a client player): scripted hits unprotect it briefly
            S(npc, "dontTakeDamage", true);
            var script = ((List<object>)c["script"]).Cast<Dictionary<string, object>>().ToList();
            int n = I(c["frames"]);
            for (int f = 0; f < n; f++)
            {
                foreach (var ev in script.Where(s => I(s["f"]) == f))
                {
                    var op = (string)ev["op"];
                    if (op == "player") MovePlayer(std, I(std["slot"]), L(ev["dx"]), L(ev["dy"]), false);
                    else if (op == "player2") MovePlayer(std, 1, L(ev["dx"]), L(ev["dy"]), true);
                    else if (op == "player2off") S(((Array)SF("Terraria.Main", "player")).GetValue(1), "active", false);
                    else if (op == "hostile") SpawnNpc(px + L(ev["dx"]), py + L(ev["dy"]), I(ev["type"]));
                    else if (op == "day") SF("Terraria.Main", "dayTime", B(ev["v"]));
                    else if (op == "hit") Hit(npc, ev);
                    else throw new Exception("script op " + op);
                }
                if (!B(G(npc, "active"))) break;
                try { npc.GetType().GetMethod("UpdateNPC", F, null, new[] { typeof(int) }, null).Invoke(npc, new object[] { slot }); }
                catch (TargetInvocationException ex) { var e = ex.InnerException; var chain = "frame " + f + ": "; while (e != null) { chain += e.GetType().Name + ": " + e.Message + " @ " + (e.StackTrace ?? "").Split('\n').FirstOrDefault() + " || "; e = e.InnerException; } throw new Exception(chain); }
                ticks++;
            }
        }
        var pl = (Array)SF("Terraria.Main", "player"); var dp = pl.GetValue(254);
        return new Dictionary<string, object> { ["frames"] = frames, ["tilesChecksum"] = tc, ["slot"] = (long)slot, ["ticks"] = (long)ticks,
            ["fields"] = STATE, ["solid"] = solidList, ["playerDefault"] = new object[] { Enc(G(dp, "width")), Enc(G(dp, "height")) },
            ["activeAtEnd"] = B(G(((Array)SF("Terraria.Main", "npc")).GetValue(slot), "active")) };
    }
    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }
}
