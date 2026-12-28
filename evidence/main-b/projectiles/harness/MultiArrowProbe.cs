using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using Microsoft.Xna.Framework;

// Local-player Wooden Arrow (projectile type 1) probe for Terraria desktop 1.4.5.8.
// Runs INSIDE the shipped macOS Mono (a physical copy of Terraria.bin.osx launching this assembly) and drives an
// UNMODIFIED physical copy of Terraria.exe purely through reflection. No IL is patched: the random stream is observed
// by cloning UnifiedRandom before each phase and stepping the clone (InternalSample) until it reaches the real state,
// which yields the exact raw samples the phase consumed.
//
// Launch fixture: the real Projectile.NewProjectile(EntitySource_ItemUse_WithAmmo(player, Wooden Bow, 40), ...)
// called under SwapRandom("UpdatePlayers") (the stream BowUse would run on), then the same frame's projectile phase:
// SwapRandom("UpdateProjectiles") + the real Main.UpdateWorld_Projectiles, repeated each tick until the arrow is gone.
// NPCs are not updated (static targets), as in the released Guide-arrow probe.
// main-B multi-arrow variant (RunMulti/MultiCases added; everything else is the released leaf probe)
static class ArrowProbe
{
    const BindingFlags F = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    static Assembly game, relogic;
    static Type main, npcT, projT, rngT, dustT, textT, itemT, playerT, tileT, keyT;
    static object mainInstance; static int stage;
    static MethodInfo updateProjectiles, swapRandom, newProjectile, internalSample, tileActive;

    static Type T(string n) => game.GetType(n, true);
    static FieldInfo Field(Type t, string n)
    {
        for (var c = t; c != null; c = c.BaseType)
        {
            var f = c.GetField(n, F | BindingFlags.DeclaredOnly);
            if (f != null) return f;
        }
        throw new MissingFieldException(t.FullName, n);
    }
    static object G(object o, string n) => Field(o.GetType(), n).GetValue(o);
    static void S(object o, string n, object v) => Field(o.GetType(), n).SetValue(o, v);
    static object MF(string n) => Field(main, n).GetValue(null);
    static void MF(string n, object v) => Field(main, n).SetValue(null, v);
    static object New(Type t, params object[] a) => Activator.CreateInstance(t, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance, null, a, null);
    static uint U(float v) => BitConverter.ToUInt32(BitConverter.GetBytes(v), 0);
    static ulong UD(double v) => (ulong)BitConverter.DoubleToInt64Bits(v);
    static uint[] V(Vector2 v) => new[] { U(v.X), U(v.Y) };

    // ---------------- tiny JSON writer ----------------
    static void Json(StringBuilder sb, object v)
    {
        switch (v)
        {
            case null: sb.Append("null"); break;
            case bool b: sb.Append(b ? "true" : "false"); break;
            case string s:
                sb.Append('"');
                foreach (var ch in s)
                {
                    if (ch == '"' || ch == '\\') sb.Append('\\').Append(ch);
                    else if (ch < 0x20) sb.Append("\\u").Append(((int)ch).ToString("x4"));
                    else sb.Append(ch);
                }
                sb.Append('"');
                break;
            case int i: sb.Append(i.ToString(CultureInfo.InvariantCulture)); break;
            case uint u: sb.Append(u.ToString(CultureInfo.InvariantCulture)); break;
            case long l: sb.Append(l.ToString(CultureInfo.InvariantCulture)); break;
            case ulong ul: sb.Append(ul.ToString(CultureInfo.InvariantCulture)); break;
            case byte by: sb.Append(by.ToString(CultureInfo.InvariantCulture)); break;
            case short sh: sb.Append(sh.ToString(CultureInfo.InvariantCulture)); break;
            case ushort us: sb.Append(us.ToString(CultureInfo.InvariantCulture)); break;
            case float f: throw new InvalidDataException("raw float in JSON; use bits");
            case double d: throw new InvalidDataException("raw double in JSON; use bits");
            case IDictionary<string, object> m:
                sb.Append('{');
                bool first = true;
                foreach (var kv in m)
                {
                    if (!first) sb.Append(',');
                    first = false;
                    Json(sb, kv.Key);
                    sb.Append(':');
                    Json(sb, kv.Value);
                }
                sb.Append('}');
                break;
            case IEnumerable e:
                sb.Append('[');
                bool f1 = true;
                foreach (var x in e)
                {
                    if (!f1) sb.Append(',');
                    f1 = false;
                    Json(sb, x);
                }
                sb.Append(']');
                break;
            default: throw new InvalidDataException("unsupported JSON value " + v.GetType());
        }
    }
    class O : Dictionary<string, object> { }

    // ---------------- random stream ----------------
    static object RngState(object r) => new O {
        ["index"] = Convert.ToInt32(G(r, "inext")),
        ["table"] = ((int[])G(r, "SeedArray")).ToArray() };
    static object CloneRng(object r)
    {
        var c = FormatterServices.GetUninitializedObject(rngT);
        foreach (var f in rngT.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
        {
            var v = f.GetValue(r);
            f.SetValue(c, v is int[] a ? a.Clone() : v);
        }
        return c;
    }
    static bool SameRng(object a, object b) =>
        Convert.ToInt32(G(a, "inext")) == Convert.ToInt32(G(b, "inext")) &&
        ((int[])G(a, "SeedArray")).SequenceEqual((int[])G(b, "SeedArray"));
    // Raw InternalSample values consumed between the clone and the live stream.
    static List<int> Consumed(object before, object after)
    {
        var walk = CloneRng(before);
        var raw = new List<int>();
        while (!SameRng(walk, after))
        {
            if (raw.Count > 200000) throw new InvalidDataException("random stream not reachable by stepping");
            raw.Add((int)internalSample.Invoke(walk, null));
        }
        return raw;
    }

    // ---------------- snapshots ----------------
    static object Key(object p)
    {
        var key = G(p, "key");
        return new O {
            ["spawner"] = (int)keyT.GetProperty("Spawner", F).GetValue(key),
            ["index"] = (int)keyT.GetProperty("Index", F).GetValue(key),
            ["generation"] = (int)keyT.GetProperty("Generation", F).GetValue(key) };
    }
    static string[] ArrowInts = { "whoAmI", "type", "aiStyle", "owner", "damage", "originalDamage", "timeLeft",
        "penetrate", "maxPenetrate", "width", "height", "direction", "oldDirection", "spriteDirection", "frame", "frameCounter",
        "alpha", "extraUpdates", "numUpdates", "armorPenetration", "CritChance", "bonusCritChance", "bonusTagDamage",
        "localNPCHitCooldown", "idStaticNPCHitCooldown", "tagEffectType", "bannerIdToRespondTo", "netSpam", "glowMask" };
    static string[] ArrowBools = { "active", "friendly", "hostile", "npcProj", "noDropItem", "tileCollide",
        "ranged", "melee", "magic", "arrow", "minion", "sentry", "trap", "netImportant", "netUpdate", "ownerHitCheck",
        "usesLocalNPCImmunity", "usesIDStaticNPCImmunity", "usesOwnerMeleeHitCD", "ignoreWater", "wet", "honeyWet",
        "shimmerWet", "lavaWet", "correctSlopeCollision", "hide", "coldDamage", "noEnchantments", "counterweight" };
    static string[] ArrowFloats = { "rotation", "knockBack", "scale", "light", "stepSpeed", "gfxOffY" };
    static object Arrow(object p)
    {
        var o = new O();
        foreach (var n in ArrowInts) o[n] = Convert.ToInt32(G(p, n));
        foreach (var n in ArrowBools) o[n] = (bool)G(p, n);
        foreach (var n in ArrowFloats) o[n] = U((float)G(p, n));
        o["position"] = V((Vector2)G(p, "position"));
        o["velocity"] = V((Vector2)G(p, "velocity"));
        o["oldPosition"] = V((Vector2)G(p, "oldPosition"));
        o["oldVelocity"] = V((Vector2)G(p, "oldVelocity"));
        o["ai"] = ((float[])G(p, "ai")).Select(U).ToArray();
        o["localAI"] = ((float[])G(p, "localAI")).Select(U).ToArray();
        o["key"] = Key(p);
        o["localNPCImmunity"] = ((int[])G(p, "localNPCImmunity")).Count(x => x != 0);
        return o;
    }
    static object Npc(object n)
    {
        var color = (Color)G(n, "color");
        return new O {
            ["whoAmI"] = (int)G(n, "whoAmI"), ["type"] = (int)G(n, "type"), ["netID"] = (int)G(n, "netID"),
            ["active"] = (bool)G(n, "active"), ["position"] = V((Vector2)G(n, "position")),
            ["velocity"] = V((Vector2)G(n, "velocity")), ["width"] = (int)G(n, "width"), ["height"] = (int)G(n, "height"),
            ["life"] = (int)G(n, "life"), ["lifeMax"] = (int)G(n, "lifeMax"), ["defense"] = (int)G(n, "defense"),
            ["damage"] = (int)G(n, "damage"), ["value"] = U((float)G(n, "value")),
            ["knockBackResist"] = U((float)G(n, "knockBackResist")), ["immune"] = ((int[])G(n, "immune"))[0],
            ["immune255"] = ((int[])G(n, "immune"))[255],
            ["justHit"] = (bool)G(n, "justHit"), ["friendly"] = (bool)G(n, "friendly"),
            ["dontTakeDamage"] = (bool)G(n, "dontTakeDamage"), ["immortal"] = (bool)G(n, "immortal"),
            ["alpha"] = (int)G(n, "alpha"), ["color"] = new[] { (int)color.R, color.G, color.B, color.A },
            ["playerInteraction"] = ((bool[])G(n, "playerInteraction"))[0],
            ["ai"] = ((float[])G(n, "ai")).Select(U).ToArray(), ["scale"] = U((float)G(n, "scale")),
            ["takenDamageMultiplier"] = U((float)G(n, "takenDamageMultiplier")),
            ["noGravity"] = (bool)G(n, "noGravity"), ["noTileCollide"] = (bool)G(n, "noTileCollide") };
    }
    static object Particle(object d, int slot)
    {
        var frame = (Rectangle)G(d, "frame");
        var color = (Color)G(d, "color");
        return new O {
            ["slot"] = slot, ["type"] = (int)G(d, "type"), ["position"] = V((Vector2)G(d, "position")),
            ["velocity"] = V((Vector2)G(d, "velocity")), ["frame"] = new[] { frame.X, frame.Y, frame.Width, frame.Height },
            ["scale"] = U((float)G(d, "scale")), ["alpha"] = (int)G(d, "alpha"), ["rotation"] = U((float)G(d, "rotation")),
            ["noGravity"] = (bool)G(d, "noGravity"), ["fadeIn"] = U((float)G(d, "fadeIn")),
            ["color"] = new[] { (int)color.R, color.G, color.B, color.A } };
    }
    static object Text(object t, int slot)
    {
        var color = (Color)G(t, "color");
        return new O {
            ["slot"] = slot, ["text"] = (string)G(t, "text"), ["position"] = V((Vector2)G(t, "position")),
            ["velocity"] = V((Vector2)G(t, "velocity")), ["lifeTime"] = (int)G(t, "lifeTime"),
            ["crit"] = (bool)G(t, "crit"), ["dot"] = (bool)G(t, "dot"),
            ["color"] = new[] { (int)color.R, color.G, color.B, color.A } };
    }
    static object WorldItem(object it, int slot)
    {
        object P(string n) => itemT.GetProperty(n, F).GetValue(it);
        return new O {
            ["slot"] = slot, ["type"] = (int)P("type"), ["stack"] = (int)P("stack"),
            ["prefix"] = Convert.ToInt32(P("prefix")),
            ["position"] = V((Vector2)G(it, "position")), ["velocity"] = V((Vector2)G(it, "velocity")),
            ["width"] = (int)G(it, "width"), ["height"] = (int)G(it, "height") };
    }
    static bool Active(object o) => o != null && (bool)(Field(o.GetType(), "active").GetValue(o));
    static bool ItemActive(object it) => it != null && (bool)itemT.GetProperty("active", F).GetValue(it);
    static HashSet<int> ActiveSlots(string arrayName, Func<object, bool> active)
    {
        var a = (Array)MF(arrayName);
        var s = new HashSet<int>();
        for (int i = 0; i < a.Length; i++) if (active(a.GetValue(i))) s.Add(i);
        return s;
    }
    static List<object> Fresh(string arrayName, HashSet<int> before, Func<object, bool> active, Func<object, int, object> snap)
    {
        var a = (Array)MF(arrayName);
        var r = new List<object>();
        for (int i = 0; i < a.Length; i++)
        {
            var x = a.GetValue(i);
            if (active(x) && !before.Contains(i)) r.Add(snap(x, i));
            if (!active(x) && before.Contains(i)) throw new InvalidDataException(arrayName + " slot " + i + " was released");
        }
        return r;
    }

    // ---------------- world and actors ----------------
    static void FillArray(string name, Type kind)
    {
        var array = (Array)MF(name);
        for (int i = 0; i < array.Length; ++i) array.SetValue(New(kind), i);
    }
    class World
    {
        public int width = 360, height = 290, floor = 150;
        public List<int[]> walls = new List<int[]>(); // {x, top, bottom}
        public int[] screen = { 1750, 1820, 1120, 704 };
    }
    static void Build(World w)
    {
        MF("maxTilesX", w.width);
        MF("maxTilesY", w.height);
        MF("leftWorld", 0f);
        MF("topWorld", 0f);
        MF("rightWorld", (float)(w.width * 16));
        MF("bottomWorld", (float)(w.height * 16));
        MF("worldSurface", (double)w.floor);
        MF("rockLayer", (double)(w.floor + 85));
        var tiles = Array.CreateInstance(tileT, w.width, w.height);
        for (int x = 0; x < w.width; ++x)
            for (int y = 0; y < w.height; ++y)
            {
                var tile = New(tileT);
                bool solid = y >= w.floor || w.walls.Any(c => c[0] == x && y >= c[1] && y < c[2]);
                if (solid) tileActive.Invoke(tile, new object[] { true });
                tiles.SetValue(tile, x, y);
            }
        MF("tile", tiles);
        MF("screenPosition", new Vector2(w.screen[0], w.screen[1]));
        MF("screenWidth", w.screen[2]);
        MF("screenHeight", w.screen[3]);
    }
    static object SpawnNpc(int netId, int slot)
    {
        var npc = New(npcT);
        var spawnParams = T("Terraria.NPCSpawnParams");
        npcT.GetMethod("SetDefaults", F, null, new[] { typeof(int), spawnParams }, null)
            .Invoke(npc, new[] { (object)netId, Activator.CreateInstance(spawnParams) });
        ((Array)MF("npc")).SetValue(npc, slot);
        S(npc, "whoAmI", slot);
        return npc;
    }

    class Target { public int slot = 2, netId = -3; public float dx = 64, dy = 12; public int life = 0, immune = 0; }
    class Case
    {
        public string label;
        public World world = new World();
        public int mainSeed = 42, projSeed = 42;
        public float x = 2202, y = 2379, vx = 9.1f, vy = 0;
        public int damage = 11; public float kb = 0f;
        public int rangedCrit = 4; public float luck = 0;
        public List<Target> targets = new List<Target>();
        public int timeLeftOverride = 0;
        public int maxTicks = 1300;
        public bool launchOnly = false;
        // pre-filled projectile slots: {slot, timeLeft, netImportant(0/1)}; fullPool fills all 1000 from a rule
        public List<int[]> prefill = new List<int[]>();
        public Func<int, int[]> fullPool = null;
        public List<float[]> extra = new List<float[]>(); // further launches {x, y, vx, vy, damage, kb} in the same player phase
    }

    static object Run(Case c)
    {
        FillArray("projectile", projT);
        FillArray("dust", dustT);
        FillArray("combatText", textT);
        FillArray("item", itemT);
        FillArray("npc", npcT);
        stage = 0; Build(c.world);
        ((Array)MF("player")).SetValue(New(playerT), 0);
        stage = 1; var player = ((Array)MF("player")).GetValue(0);
        S(player, "active", true);
        S(player, "whoAmI", 0);
        S(player, "position", new Vector2(2192, 2358));
        S(player, "rangedCrit", c.rangedCrit);
        S(player, "luck", c.luck);
        stage = 2; var targets = new List<object>();
        foreach (var t in c.targets)
        {
            var npc = SpawnNpc(t.netId, t.slot);
            var size = new Vector2((int)G(npc, "width"), (int)G(npc, "height"));
            S(npc, "position", new Vector2(c.x + t.dx, c.y + t.dy) - new Vector2((int)size.X / 2, (int)size.Y / 2));
            if (t.life > 0) S(npc, "life", t.life);
            ((int[])G(npc, "immune"))[0] = t.immune;
            targets.Add(npc);
        }
        stage = 3; var projectiles = (Array)MF("projectile");
        var setDefaults = projT.GetMethod("SetDefaults", F, null, new[] { typeof(int) }, null);
        var prefill = new List<object>();
        IEnumerable<int[]> fills = c.fullPool != null ? Enumerable.Range(0, 1000).Select(c.fullPool) : c.prefill;
        foreach (var f in fills)
        {
            var p = projectiles.GetValue(f[0]);
            setDefaults.Invoke(p, new object[] { 1 });
            S(p, "active", true);
            S(p, "owner", 0);
            S(p, "timeLeft", f[1]);
            S(p, "netImportant", f[2] != 0);
            prefill.Add(new O { ["slot"] = f[0], ["timeLeft"] = f[1], ["netImportant"] = f[2] != 0 });
        }
        stage = 4; var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        var playerRng = New(rngT, c.mainSeed);
        var projRng = New(rngT, c.projSeed);
        streams.Add("UpdatePlayers", playerRng);
        streams.Add("UpdateProjectiles", projRng);
        MF("_rngs", streams);
        MF("rand", New(rngT, 1212));
        stage = 5; var generations = (int[])Field(projT, "slotGenerations").GetValue(null);
        var gensBefore = generations.ToArray();

        // ---- launch (player phase stream) ----
        stage = 6; var bow = New(T("Terraria.Item"));
        var itemSetDefaults = T("Terraria.Item").GetMethods(F).Single(m => m.Name == "SetDefaults" && m.GetParameters().Length == 2 &&
            m.GetParameters()[0].ParameterType == typeof(int));
        itemSetDefaults.Invoke(bow, new object[] { 39, null });
        stage = 7; var source = New(T("Terraria.DataStructures.EntitySource_ItemUse_WithAmmo"), player, bow, 40);
        var launchBefore = CloneRng(playerRng);
        int slot;
        string launchError = null;
        object arrow = null;
        using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdatePlayers" }))
        {
            try
            {
                slot = (int)newProjectile.Invoke(null, new object[] { source, c.x, c.y, c.vx, c.vy, 1, c.damage, c.kb, 0,
                    0f, 0f, 0f, null });
            }
            catch (TargetInvocationException e) { launchError = e.InnerException.GetType().FullName + ": " + e.InnerException.Message; slot = -1; }
        }
        stage = 8; var launchRaw = Consumed(launchBefore, playerRng);
        var launch = new O {
            ["source"] = source.GetType().Name, ["bowType"] = 39, ["ammo"] = 40,
            ["center"] = V(new Vector2(c.x, c.y)), ["velocity"] = V(new Vector2(c.vx, c.vy)),
            ["damage"] = c.damage, ["knockback"] = U(c.kb), ["owner"] = 0, ["slot"] = slot, ["error"] = launchError,
            ["rngBefore"] = RngState(launchBefore), ["rngAfter"] = RngState(playerRng), ["samples"] = launchRaw,
            ["generationBefore"] = slot >= 0 && slot < gensBefore.Length ? gensBefore[slot] : -1,
            ["generationAfter"] = slot >= 0 && slot < generations.Length ? generations[slot] : -1,
            ["generationsChanged"] = Enumerable.Range(0, generations.Length).Where(i => generations[i] != gensBefore[i]).ToArray() };
        if (slot >= 0)
        {
            arrow = projectiles.GetValue(slot);
            launch["arrow"] = Arrow(arrow);
            if (c.timeLeftOverride > 0) S(arrow, "timeLeft", c.timeLeftOverride);
        }
        var result = new O {
            ["label"] = c.label, ["mainSeed"] = c.mainSeed, ["projSeed"] = c.projSeed,
            ["world"] = new O { ["width"] = c.world.width, ["height"] = c.world.height, ["floor"] = c.world.floor,
                ["walls"] = c.world.walls, ["screen"] = c.world.screen },
            ["player"] = new O { ["rangedCrit"] = c.rangedCrit, ["luck"] = U(c.luck) },
            ["timeLeftOverride"] = c.timeLeftOverride, ["prefill"] = prefill.Count > 64 ? (object)prefill.Count : prefill,
            ["prefillRule"] = c.fullPool != null ? "full" : "list",
            ["targets"] = targets.Select(Npc).ToList(), ["launch"] = launch };
        if (c.fullPool != null) result["prefillAll"] = Enumerable.Range(0, 1000).Select(c.fullPool).ToList();
        if (c.launchOnly || arrow == null) return result;

        // ---- projectile phases ----
        var ticks = new List<object>();
        for (int tick = 1; tick <= c.maxTicks && (bool)G(arrow, "active"); tick++)
        {
            var before = Arrow(arrow);
            var npcsBefore = targets.Select(Npc).ToList();
            var rngBefore = CloneRng(projRng);
            var dustBefore = ActiveSlots("dust", Active);
            var textBefore = ActiveSlots("combatText", Active);
            var itemBefore = ActiveSlots("item", ItemActive);
            using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdateProjectiles" }))
                updateProjectiles.Invoke(mainInstance, null);
            var raw = Consumed(rngBefore, projRng);
            ticks.Add(new O {
                ["tick"] = tick, ["before"] = before, ["after"] = Arrow(arrow),
                ["npcsBefore"] = npcsBefore, ["npcsAfter"] = targets.Select(Npc).ToList(),
                ["rngBefore"] = RngState(rngBefore), ["rngAfter"] = RngState(projRng), ["samples"] = raw,
                ["dust"] = Fresh("dust", dustBefore, Active, Particle),
                ["texts"] = Fresh("combatText", textBefore, Active, Text),
                ["items"] = Fresh("item", itemBefore, ItemActive, WorldItem),
                ["otherProjectiles"] = ActiveSlots("projectile", Active).Where(i => i != slot).ToArray() });
            if (!ReferenceEquals(MF("rand"), ((IDictionary)MF("_rngs"))["UpdatePlayers"]) &&
                ReferenceEquals(MF("rand"), projRng)) throw new Exception("projectile stream was not restored");
        }
        result["ticks"] = ticks;
        result["endedActive"] = (bool)G(arrow, "active");
        return result;
    }

    static Case Hit(string label, int netId, Action<Case> tweak = null)
    {
        var c = new Case { label = label };
        c.targets.Add(new Target { netId = netId });
        tweak?.Invoke(c);
        return c;
    }
    static Case Wall(string label, int projSeed)
    {
        var c = new Case { label = label, projSeed = projSeed };
        c.world.walls.Add(new[] { 141, 140, 150 });
        return c;
    }

    static IEnumerable<Case> Cases()
    {
        // allocation
        yield return new Case { label = "slot-empty-pool", launchOnly = true };
        yield return new Case { label = "slot-empty-pool-again", launchOnly = true };
        yield return new Case { label = "slot-first-gap", launchOnly = true,
            prefill = { new[] { 0, 1200, 0 }, new[] { 1, 900, 0 }, new[] { 3, 5, 0 }, new[] { 4, 7, 1 } } };
        yield return new Case { label = "slot-full-oldest", launchOnly = true,
            fullPool = i => new[] { i, 1200 - (i * 37) % 997, (i % 11 == 3) ? 1 : 0 } };
        yield return new Case { label = "slot-full-tie", launchOnly = true,
            fullPool = i => new[] { i, (i == 412 || i == 640 || i == 871) ? 2 : 600 + i % 50, i == 101 ? 1 : 0 } };
        yield return new Case { label = "slot-full-netimportant-oldest-skipped", launchOnly = true,
            fullPool = i => new[] { i, i == 5 ? 1 : 300 + (i * 13) % 400, i == 5 ? 1 : 0 } };
        yield return new Case { label = "slot-full-all-netimportant", launchOnly = true,
            fullPool = i => new[] { i, 100 + i, 1 } };
        // velocity clamp at spawn (aiStyle 1: while |vx| >= 16 or vy >= 16 or vy < -16, scale by 0.97)
        yield return new Case { label = "clamp-vx-minus16", launchOnly = true, vx = -16, vy = 0 };
        yield return new Case { label = "clamp-vy-minus16", launchOnly = true, vx = 1, vy = -16 };
        yield return new Case { label = "clamp-vy-plus16", launchOnly = true, vx = 1, vy = 16 };
        yield return new Case { label = "clamp-fast-diagonal", launchOnly = true, vx = 23.5f, vy = -17.25f };
        // lifecycle: NPC hits
        yield return Hit("hit-green-right", -3);
        yield return Hit("hit-blue-crit", 1, c => { c.rangedCrit = 100; c.projSeed = 7; });
        yield return Hit("hit-green-nocrit0", -3, c => { c.rangedCrit = 0; c.projSeed = 8; });
        yield return Hit("hit-blue-luck-positive", 1, c => { c.luck = 0.5f; c.projSeed = 11; c.vy = 0.1f; });
        yield return Hit("hit-green-luck-negative", -3, c => { c.luck = -0.6f; c.projSeed = 12; });
        yield return Hit("hit-green-luck-full", -3, c => { c.luck = 1f; c.projSeed = 13; });
        yield return Hit("hit-lethal-green", -3, c => { c.targets[0].life = 1; c.projSeed = 21; });
        yield return Hit("hit-lethal-blue-crit", 1, c => { c.targets[0].life = 3; c.rangedCrit = 100; c.projSeed = 22; c.mainSeed = 5; });
        // projSeed 32 makes the hit-tick crit roll 45 (see hit-left-knockback): rangedCrit 45 crits only under "<=".
        yield return Hit("crit-boundary-equal", 1, c => { c.rangedCrit = 45; c.projSeed = 32; });
        // timeLeft reaches 0 on the hit tick (tick 6): the hit must be applied before the expiry Kill.
        yield return Hit("expiry-on-hit-tick", -3, c => { c.timeLeftOverride = 6; c.projSeed = 35; });
        yield return Hit("immune-ignored-single-penetrate", -3, c => { c.targets[0].immune = 7; c.projSeed = 31; });
        yield return Hit("hit-left-knockback", -3, c => { c.vx = -9.1f; c.targets[0].dx = -64; c.kb = 2.5f; c.projSeed = 32; });
        {
            var c = Hit("two-targets-lower-slot-first", -3, x => { x.projSeed = 33; x.kb = 1f; });
            c.targets.Add(new Target { slot = 1, netId = 1, dx = 64, dy = 12 });
            yield return c;
        }
        yield return Hit("hit-arc-gravity", -3, c => { c.vx = 6.43f; c.vy = -6.43f; c.targets[0].dx = 990; c.projSeed = 34; });
        // lifecycle: tiles
        for (int s = 1; s <= 6; s++) yield return Wall("wall-seed-" + s, s);
        yield return new Case { label = "floor-arc", vx = 6.43f, vy = -6.43f, projSeed = 40 };
        yield return new Case { label = "floor-steep", vx = 1.5f, vy = 9f, projSeed = 41 };
        yield return new Case { label = "fast-clamped-into-floor", vx = 20f, vy = 12f, projSeed = 42 };
        {
            var c = Wall("wall-offscreen-dust", 3);
            c.world.screen = new[] { 100, 100, 640, 360 };
            yield return c;
        }
        // lifecycle: expiry / leaving the world
        yield return new Case { label = "expiry-forced", timeLeftOverride = 3, vx = 3, vy = -6, projSeed = 50 };
        {
            var c = new Case { label = "expiry-natural", x = 1600, y = 1000, vx = 0.05f, vy = -0.5f, projSeed = 51 };
            c.world = new World { width = 200, height = 1400, floor = 1390, screen = new[] { 1200, 18000, 1120, 704 } };
            yield return c;
        }
        yield return new Case { label = "outside-left", x = 40, y = 2300, vx = -9.1f, vy = -1, projSeed = 52 };
        yield return new Case { label = "outside-top", x = 2202, y = 30, vx = 0.5f, vy = -9.1f, projSeed = 53 };
    }

    // ---------------- main B: several arrows in one pool ----------------
    static object RunMulti(Case c)
    {
        FillArray("projectile", projT); FillArray("dust", dustT); FillArray("combatText", textT); FillArray("item", itemT); FillArray("npc", npcT);
        Build(c.world);
        ((Array)MF("player")).SetValue(New(playerT), 0);
        var player = ((Array)MF("player")).GetValue(0);
        S(player, "active", true); S(player, "whoAmI", 0); S(player, "position", new Vector2(2192, 2358));
        S(player, "rangedCrit", c.rangedCrit); S(player, "luck", c.luck);
        var targets = new List<object>();
        foreach (var t in c.targets)
        {
            var npc = SpawnNpc(t.netId, t.slot);
            var size = new Vector2((int)G(npc, "width"), (int)G(npc, "height"));
            S(npc, "position", new Vector2(c.x + t.dx, c.y + t.dy) - new Vector2((int)size.X / 2, (int)size.Y / 2));
            if (t.life > 0) S(npc, "life", t.life);
            ((int[])G(npc, "immune"))[0] = t.immune;
            targets.Add(npc);
        }
        var projectiles = (Array)MF("projectile");
        var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        var playerRng = New(rngT, c.mainSeed); var projRng = New(rngT, c.projSeed);
        streams.Add("UpdatePlayers", playerRng); streams.Add("UpdateProjectiles", projRng);
        MF("_rngs", streams); MF("rand", New(rngT, 1212));
        var generations = (int[])Field(projT, "slotGenerations").GetValue(null);
        var bow = New(T("Terraria.Item"));
        T("Terraria.Item").GetMethods(F).Single(m => m.Name == "SetDefaults" && m.GetParameters().Length == 2 &&
            m.GetParameters()[0].ParameterType == typeof(int)).Invoke(bow, new object[] { 39, null });
        var source = New(T("Terraria.DataStructures.EntitySource_ItemUse_WithAmmo"), player, bow, 40);
        var all = new List<float[]> { new[] { c.x, c.y, c.vx, c.vy, c.damage, c.kb } };
        all.AddRange(c.extra);
        var launches = new List<object>(); var slots = new List<int>();
        using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdatePlayers" }))
            foreach (var l in all)
            {
                var gens = generations.ToArray();
                int slot = (int)newProjectile.Invoke(null, new object[] { source, l[0], l[1], l[2], l[3], 1, (int)l[4], l[5], 0, 0f, 0f, 0f, null });
                slots.Add(slot);
                launches.Add(new O { ["center"] = V(new Vector2(l[0], l[1])), ["velocity"] = V(new Vector2(l[2], l[3])),
                    ["damage"] = (int)l[4], ["knockback"] = U(l[5]), ["owner"] = 0, ["slot"] = slot,
                    ["generationBefore"] = gens[slot], ["generationAfter"] = generations[slot],
                    ["arrow"] = Arrow(projectiles.GetValue(slot)) });
            }
        var result = new O {
            ["label"] = c.label, ["multi"] = true, ["mainSeed"] = c.mainSeed, ["projSeed"] = c.projSeed,
            ["world"] = new O { ["width"] = c.world.width, ["height"] = c.world.height, ["floor"] = c.world.floor,
                ["walls"] = c.world.walls, ["screen"] = c.world.screen },
            ["player"] = new O { ["rangedCrit"] = c.rangedCrit, ["luck"] = U(c.luck) },
            ["targets"] = targets.Select(Npc).ToList(), ["launches"] = launches };
        var ticks = new List<object>();
        for (int tick = 1; tick <= c.maxTicks && slots.Any(s => (bool)G(projectiles.GetValue(s), "active")); tick++)
        {
            var rngBefore = CloneRng(projRng);
            var dustBefore = ActiveSlots("dust", Active); var textBefore = ActiveSlots("combatText", Active); var itemBefore = ActiveSlots("item", ItemActive);
            var before = slots.Select(s => Arrow(projectiles.GetValue(s))).ToList();
            using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdateProjectiles" }))
                updateProjectiles.Invoke(mainInstance, null);
            ticks.Add(new O {
                ["tick"] = tick, ["before"] = before, ["after"] = slots.Select(s => Arrow(projectiles.GetValue(s))).ToList(),
                ["npcsAfter"] = targets.Select(Npc).ToList(),
                ["rngBefore"] = RngState(rngBefore), ["rngAfter"] = RngState(projRng), ["samples"] = Consumed(rngBefore, projRng),
                ["dust"] = Fresh("dust", dustBefore, Active, Particle), ["texts"] = Fresh("combatText", textBefore, Active, Text),
                ["items"] = Fresh("item", itemBefore, ItemActive, WorldItem),
                ["otherProjectiles"] = ActiveSlots("projectile", Active).Where(i => !slots.Contains(i)).ToArray() });
        }
        result["ticks"] = ticks;
        return result;
    }

    static IEnumerable<Case> MultiCases()
    {
        // three arrows launched in one frame; two reach the same slime in the same tick (slot order decides who hits
        // the fresh NPC and whose CombatText comes first), the third goes for a second slime in a higher NPC slot.
        {
            var c = Hit("multi-two-on-one-plus-one", -3, x => { x.projSeed = 61; x.kb = 1f; });
            c.targets.Add(new Target { slot = 5, netId = 1, dx = 64, dy = -40 });
            c.extra.Add(new[] { 2202f, 2379f, 9.1f, 0.05f, 11f, 1f });
            c.extra.Add(new[] { 2202f, 2379f, 9.1f, -4.3f, 11f, 0.5f });
            yield return c;
        }
        // a lethal pair: the first arrow wounds, the second kills and drops loot; a third arrow flies on into a wall
        {
            var c = Hit("multi-lethal-pair", -3, x => { x.projSeed = 62; x.targets[0].life = 15; x.rangedCrit = 0; });
            c.extra.Add(new[] { 2203f, 2379f, 9.1f, 0f, 11f, 0f });
            c.extra.Add(new[] { 2202f, 2300f, 9.1f, 0f, 11f, 0f });
            c.world.walls.Add(new[] { 141, 120, 150 });
            yield return c;
        }
        // crits and luck across four arrows (the shared UpdateProjectiles stream threads through every slot)
        {
            var c = Hit("multi-four-crit-stream", 1, x => { x.projSeed = 63; x.rangedCrit = 50; x.luck = 0.3f; });
            c.targets.Add(new Target { slot = 3, netId = -3, dx = 64, dy = -30 });
            for (int k = 0; k < 3; k++) c.extra.Add(new[] { 2202f - 8 * k, 2379f - 10 * k, 9.1f, -0.6f * k, 11f + k, 0.25f * k });
            yield return c;
        }
    }

    static void Main(string[] args)
    {
        var root = AppDomain.CurrentDomain.BaseDirectory;
        AppDomain.CurrentDomain.AssemblyResolve += (o, e) =>
        {
            var n = new AssemblyName(e.Name).Name;
            var p = Path.Combine(root, n + ".dll");
            if (File.Exists(p)) return Assembly.LoadFrom(p);
            if (game != null)
            {
                var res = game.GetManifestResourceNames().FirstOrDefault(r => r.EndsWith("." + n + ".dll"));
                if (res != null)
                    using (var s = game.GetManifestResourceStream(res))
                    {
                        var b = new byte[s.Length];
                        s.Read(b, 0, b.Length);
                        return Assembly.Load(b);
                    }
            }
            return null;
        };
        game = Assembly.LoadFrom(Path.Combine(root, "Terraria.exe"));
        Run(args);
    }

    static void Run(string[] args)
    {
        main = T("Terraria.Main");
        npcT = T("Terraria.NPC"); projT = T("Terraria.Projectile"); rngT = T("Terraria.Utilities.UnifiedRandom");
        dustT = T("Terraria.Dust"); textT = T("Terraria.CombatText"); itemT = T("Terraria.WorldItem");
        playerT = T("Terraria.Player"); tileT = T("Terraria.Tile"); keyT = T("Terraria.DataStructures.ProjectileKey");
        internalSample = rngT.GetMethod("InternalSample", F);
        tileActive = tileT.GetMethod("active", F, null, new[] { typeof(bool) }, null);
        relogic = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "ReLogic")
                  ?? Assembly.Load("ReLogic");
        Field(T("Terraria.Program"), "SavePath").SetValue(null, Path.Combine(Path.GetDirectoryName(args[0]), "save"));
        mainInstance = FormatterServices.GetUninitializedObject(main);
        GC.SuppressFinalize(mainInstance);
        MF("instance", mainInstance);
        foreach (var helper in new[] { "SpelunkerProjectileHelper", "ChumBucketProjectileHelper" })
        {
            var field = Field(main, helper);
            field.SetValue(mainInstance, New(field.FieldType));
        }
        updateProjectiles = main.GetMethod("UpdateWorld_Projectiles", F);
        swapRandom = main.GetMethod("SwapRandom", F);
        newProjectile = projT.GetMethods(F).Single(m => m.Name == "NewProjectile" && m.GetParameters().Length == 13 &&
            m.GetParameters()[1].ParameterType == typeof(float));
        MF("rand", New(rngT, 1212));
        main.GetMethod("Initialize_TileAndNPCData1", F).Invoke(null, null);
        MF("dayTime", true);
        MF("time", 13500d);
        MF("netMode", 0);
        MF("dedServ", false);
        MF("gameMenu", false);
        MF("ignoreErrors", false);
        MF("myPlayer", 0);
        ((bool[])MF("tileSolid"))[0] = true;
        FillArray("player", playerT);
        // NPC.StrikeNPC measures its CombatText with FontAssets.CombatText; supply an empty-glyph font (as the
        // released Guide-arrow probe does) so the real CombatText.NewText runs.
        var fontType = relogic.GetType("ReLogic.Graphics.DynamicSpriteFont", true);
        var font = New(fontType, 0f, 14, '0');
        var glyphType = Field(fontType, "_defaultCharacterData").FieldType;
        S(font, "_defaultCharacterData", FormatterServices.GetUninitializedObject(glyphType));
        S(font, "_spriteCharacters", Array.CreateInstance(glyphType, 0));
        var entries = (Array)Field(T("Terraria.GameContent.FontAssets"), "CombatText").GetValue(null);
        var assetType = entries.GetType().GetElementType();
        var asset = New(assetType, "FixtureCombatText");
        assetType.GetProperty("Value", F).SetValue(asset, font);
        for (int i = 0; i < entries.Length; ++i) entries.SetValue(asset, i);
        var lighting = T("Terraria.Lighting");
        var engine = Field(lighting, "NewEngine").GetValue(null);
        engine.GetType().GetMethod("Rebuild", F).Invoke(engine, null);
        Field(lighting, "_activeEngine").SetValue(null, engine);
        var language = T("Terraria.Localization.LanguageManager");
        var languageInstance = Field(language, "Instance").GetValue(null);
        language.GetMethods(F).Single(m => m.Name == "SetLanguage" && m.GetParameters().Length == 1 &&
            m.GetParameters()[0].ParameterType == typeof(int)).Invoke(languageInstance, new object[] { 1 });
        T("Terraria.Lang").GetMethod("InitializeLegacyLocalization", F).Invoke(null, null);
        T("Terraria.ID.ContentSamples").GetMethod("Initialize", F).Invoke(null, null);
        // Main.Initialize_AlmostEverything IL_0092..IL_0102 (bestiary + drop databases), in the original order.
        var bestiary = New(T("Terraria.GameContent.Bestiary.BestiaryDatabase"));
        var populator = New(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator"));
        populator.GetType().GetMethod("Populate", F).Invoke(populator, new[] { bestiary });
        MF("BestiaryDB", bestiary);
        T("Terraria.ID.ContentSamples").GetMethod("RebuildBestiarySortingIDsByBestiaryDatabaseContents", F).Invoke(null, new[] { bestiary });
        MF("BestiaryTracker", New(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
        var dropDatabase = New(T("Terraria.GameContent.ItemDropRules.ItemDropDatabase"));
        dropDatabase.GetType().GetMethod("Populate", F).Invoke(dropDatabase, null);
        MF("ItemDropsDB", dropDatabase);
        bestiary.GetType().GetMethod("Merge", F).Invoke(bestiary, new[] { dropDatabase });
        populator.GetType().GetMethod("AddDropOverrides", F).Invoke(populator, new[] { bestiary });
        MF("ItemDropSolver", New(T("Terraria.GameContent.ItemDropRules.ItemDropResolver"), dropDatabase));

        var missing = new List<string>();
        bool Has(string n) { try { Field(projT, n); return true; } catch (MissingFieldException) { missing.Add(n); return false; } }
        ArrowInts = ArrowInts.Where(Has).ToArray();
        ArrowBools = ArrowBools.Where(Has).ToArray();
        ArrowFloats = ArrowFloats.Where(Has).ToArray();
        var only = args.Length > 1 ? args[1] : "";
        var cases = new List<object>();
        foreach (var c in MultiCases())
        {
            if (only != "" && !c.label.StartsWith(only)) continue;
            Console.WriteLine("case " + c.label);
            try { cases.Add(RunMulti(c)); }
            catch (Exception e) { Console.WriteLine("stage " + stage + ": " + e); throw; }
        }
        var rt = Type.GetType("Mono.Runtime");
        var dn = rt?.GetMethod("GetDisplayName", BindingFlags.NonPublic | BindingFlags.Static)?.Invoke(null, null);
        var doc = new O {
            ["runtime"] = (string)dn ?? "not-mono", ["clr"] = Environment.Version.ToString(),
            ["is64"] = Environment.Is64BitProcess, ["terraria"] = game.FullName, ["missingProjectileFields"] = missing,
            ["cases"] = cases };
        var sb = new StringBuilder();
        Json(sb, doc);
        File.WriteAllText(args[0], sb.ToString());
        Console.WriteLine("captured " + cases.Count + " cases runtime=" + (dn ?? "not-mono"));
    }
}
