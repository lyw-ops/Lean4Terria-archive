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

// Rain NPCs (223 Rain Zombie and its -54/-55 variants, 224 Flying Fish, 225 Umbrella Slime) probe for Terraria desktop
// 1.4.5.8. Shipped macOS Mono, UNMODIFIED Terraria.exe clone, reflection only (helpers and initialisation shared with
// ../original-bow-use/BowProbe.cs). Births via the real NPC.NewNPC; per-frame AI via the real NPC.UpdateNPC(i) under
// SwapRandom("UpdateNPCs"); hits via the real NPC.StrikeNPC; natural births via the real NPC.SpawnNPC under
// SwapRandom("SpawnNPCs").

// leafkit port of the shipped-Mono RainProbe (same code, wrapped in Probe.Legacy). The legacy probe builds one document
// {runtime, terraria, npcFields, runs[], extras{rules,kills,contact,natural}}; here every run / extras entry is its own
// record: in = {"sec": section, "n": index}, out = the document piece (Replay.lean reassembles the document).
static partial class Probe
{
    const bool NeedsWorldInit = false;   // the legacy session does its own Main/NPC/Lang/Bestiary initialisation
    static List<Dictionary<string, object>> pieces;
    static IEnumerable<Dictionary<string, object>> Generate()
    {
        var doc = Legacy.Build("");
        pieces = new List<Dictionary<string, object>>();
        var heads = new Dictionary<string, object> { ["runtime"] = doc["runtime"], ["terraria"] = doc["terraria"], ["npcFields"] = doc["npcFields"] };
        pieces.Add(heads);
        var keys = new List<string> { "head" }; var idx = new List<int> { 0 };
        int n = 0;
        foreach (var r in (IEnumerable)doc["runs"]) { pieces.Add((Dictionary<string, object>)r); keys.Add("runs"); idx.Add(n++); }
        foreach (var kv in (Legacy.O)doc["extras"])
        {
            n = 0;
            foreach (var e in (IEnumerable)kv.Value) { pieces.Add((Dictionary<string, object>)e); keys.Add("extras." + kv.Key); idx.Add(n++); }
        }
        for (int i = 0; i < pieces.Count; i++)
            yield return new Dictionary<string, object> { ["p"] = (long)i, ["sec"] = keys[i], ["n"] = (long)idx[i] };
    }
    static Dictionary<string, object> Case(Dictionary<string, object> c) => pieces[(int)(long)c["p"]];
    static class Legacy {

    const BindingFlags F = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    static Assembly game, relogic;
    static Type main, npcT, projT, rngT, dustT, textT, itemT, playerT, tileT, keyT;
    static object mainInstance;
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
    public class O : Dictionary<string, object> { }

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
        public double surface = -1, rock = -1;
        public bool grass = false;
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
        MF("worldSurface", w.surface >= 0 ? w.surface : (double)w.floor);
        MF("rockLayer", w.rock >= 0 ? w.rock : (double)(w.floor + 85));
        var tiles = Array.CreateInstance(tileT, w.width, w.height);
        for (int x = 0; x < w.width; ++x)
            for (int y = 0; y < w.height; ++y)
            {
                var tile = New(tileT);
                bool solid = y >= w.floor || w.walls.Any(c => c[0] == x && y >= c[1] && y < c[2]);
                if (solid) tileActive.Invoke(tile, new object[] { true });
                if (solid && w.grass && y == w.floor) S(tile, "type", (ushort)2);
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



    static object Val(object v)
    {
        switch (v)
        {
            case null: return null;
            case bool b: return b;
            case int i: return i;
            case short s: return (int)s;
            case byte by: return (int)by;
            case ushort us: return (int)us;
            case float f: return U(f);
            case double d: return UD(d);
            case Vector2 vec: return V(vec);
            case Rectangle r: return new[] { r.X, r.Y, r.Width, r.Height };
            case Color c: return new[] { (int)c.R, c.G, c.B, c.A };
            case float[] fa: return fa.Select(U).ToArray();
            default: return v.ToString();
        }
    }
    static readonly string[] NpcFields = { "whoAmI", "type", "netID", "aiStyle", "active", "position", "velocity", "oldPosition",
        "oldVelocity", "width", "height", "direction", "directionY", "oldDirection", "oldDirectionY", "spriteDirection", "target",
        "oldTarget", "life", "lifeMax", "damage", "defDamage", "defense", "defDefense", "value", "scale", "npcSlots",
        "knockBackResist", "timeLeft", "ai", "localAI", "noGravity", "noTileCollide", "collideX", "collideY", "wet", "honeyWet",
        "lavaWet", "shimmerWet", "justHit", "netUpdate", "rotation", "frame", "frameCounter", "alpha", "color", "stepSpeed",
        "gfxOffY", "despawnEncouraged", "stairFall", "soundDelay", "friendly", "dontTakeDamage", "boss", "wetCount",
        "takenDamageMultiplier", "SpawnedFromStatue", "aiAction" };
    static string[] npcFieldsPresent;
    static object NpcFull(object n)
    {
        var o = new O();
        foreach (var name in npcFieldsPresent) o[name] = Val(G(n, name));
        o["immune0"] = ((int[])G(n, "immune"))[0];
        o["playerInteraction0"] = ((bool[])G(n, "playerInteraction"))[0];
        return o;
    }
    static object GoreSnap(object g, int slot)
    {
        return new O { ["slot"] = slot, ["type"] = (int)G(g, "type"), ["position"] = V((Vector2)G(g, "position")),
            ["velocity"] = V((Vector2)G(g, "velocity")), ["rotation"] = U((float)G(g, "rotation")), ["scale"] = U((float)G(g, "scale")),
            ["timeLeft"] = (int)G(g, "timeLeft") };
    }
    static object PlayerSnap(object p) => new O {
        ["position"] = V((Vector2)G(p, "position")), ["velocity"] = V((Vector2)G(p, "velocity")), ["statLife"] = (int)G(p, "statLife"),
        ["immune"] = (bool)G(p, "immune"), ["immuneTime"] = (int)G(p, "immuneTime"), ["direction"] = (int)G(p, "direction"),
        ["dead"] = (bool)G(p, "dead") };

    static MethodInfo newNpc, updateNpc, strikeNpc, spawnNpc, npcCollision, canHit;
    static object rngUpdateNpcs, rngSpawn, rngPlayers, rngProjectiles;
    static void Streams(int seed)
    {
        var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        rngUpdateNpcs = New(rngT, seed); rngSpawn = New(rngT, seed + 1000); rngPlayers = New(rngT, seed + 2000);
        rngProjectiles = New(rngT, seed + 3000);
        streams.Add("UpdateNPCs", rngUpdateNpcs); streams.Add("SpawnNPCs", rngSpawn); streams.Add("UpdatePlayers", rngPlayers);
        streams.Add("UpdateProjectiles", rngProjectiles);
        MF("_rngs", streams);
        MF("rand", New(rngT, 1212));
    }
    static void Reset(World w, bool day, bool rain, double time)
    {
        FillArray("projectile", projT); FillArray("dust", dustT); FillArray("combatText", textT); FillArray("item", itemT);
        FillArray("npc", npcT); FillArray("gore", T("Terraria.Gore"));
        // NewNPC sets NPC.spawnSlotProtected[slot] = 2 (cleared by the game loop, which this probe does not run);
        // BannerSystem.killCount drives the banner (50th kill) announcement: start every scenario from zero.
        Array.Clear((Array)Field(npcT, "spawnSlotProtected").GetValue(null), 0, ((Array)Field(npcT, "spawnSlotProtected").GetValue(null)).Length);
        { var kc = (Array)Field(T("Terraria.GameContent.BannerSystem"), "killCount").GetValue(null); Array.Clear(kc, 0, kc.Length); }
        // NPC.noSpawnCycle is set by a despawn/death in an earlier scenario (NPC.CheckActive / checkDead).
        Field(npcT, "noSpawnCycle").SetValue(null, false);
        Build(w);
        MF("dayTime", day); MF("time", time); MF("raining", rain);
        foreach (var (n, v) in new (string, double)[] { ("maxRaining", rain ? 0.5 : 0), ("rainTime", rain ? 3600 : 0) })
        { var fi = Field(main, n); fi.SetValue(null, Convert.ChangeType(v, fi.FieldType)); }
        var player = New(playerT);
        ((Array)MF("player")).SetValue(player, 0);
        S(player, "active", true); S(player, "whoAmI", 0); S(player, "position", new Vector2(2192, 2358));
        S(player, "statLife", 100); S(player, "statLifeMax", 100); S(player, "statLifeMax2", 100);
    }
    static int Birth(int x, int y, int netId)
    {
        var src = T("Terraria.DataStructures.EntitySource_SpawnNPC");
        return (int)newNpc.Invoke(null, new object[] { Activator.CreateInstance(src), x, y, netId, 0, 0f, 0f, 0f, 0f, 255 });
    }
    static object Phase(string stream, object rng, Action act, Func<object> extra = null)
    {
        var before = CloneRng(rng);
        var dustBefore = ActiveSlots("dust", Active);
        var goreBefore = ActiveSlots("gore", Active);
        var itemBefore = ActiveSlots("item", ItemActive);
        var textBefore = ActiveSlots("combatText", Active);
        string error = null;
        using ((IDisposable)swapRandom.Invoke(null, new object[] { stream }))
        {
            try { act(); }
            catch (TargetInvocationException e) { error = e.InnerException.ToString(); }
        }
        var o = new O { ["rngBefore"] = RngState(before), ["rngAfter"] = RngState(rng), ["samples"] = Consumed(before, rng),
            ["dust"] = Fresh("dust", dustBefore, Active, Particle), ["gore"] = Fresh("gore", goreBefore, Active, GoreSnap),
            ["items"] = Fresh("item", itemBefore, ItemActive, WorldItem), ["texts"] = Fresh("combatText", textBefore, Active, Text),
            ["error"] = error };
        if (extra != null) o["extra"] = extra();
        return o;
    }


    // ---- drop rules: reflection dump of Main.ItemDropsDB.GetRulesForNPCID(netId, true) ----
    static object DumpRule(object rule, int depth)
    {
        if (rule == null) return null;
        var o = new O { ["type"] = rule.GetType().FullName };
        for (var t = rule.GetType(); t != null && t != typeof(object); t = t.BaseType)
            foreach (var fi in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
            {
                var v = fi.GetValue(rule);
                if (v is int || v is bool || v is float || v is double || v is short) o[fi.Name] = Val(v);
                else if (v is int[] ia) o[fi.Name] = ia;
                else if (v is string str) o[fi.Name] = str;
                else if (fi.Name == "ChainedRules" && v is IEnumerable chains && depth < 6)
                    o[fi.Name] = chains.Cast<object>().Select(ch => new O { ["chain"] = ch.GetType().FullName,
                        ["fields"] = DumpPlain(ch), ["rule"] = DumpRule(G(ch, "RuleToChain"), depth + 1) }).ToList();
                else if (v is Array arr && depth < 6) o[fi.Name] = arr.Cast<object>().Select(x => DumpRule(x, depth + 1)).ToList();
                else if (v != null && depth < 6 && v.GetType().Namespace != null && v.GetType().Namespace.StartsWith("Terraria"))
                    o[fi.Name] = DumpRule(v, depth + 1);
            }
        return o;
    }
    static object DumpPlain(object x)
    {
        var o = new O();
        for (var t = x.GetType(); t != null && t != typeof(object); t = t.BaseType)
            foreach (var fi in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
            { var v = fi.GetValue(x); if (v is int || v is bool || v is float) o[fi.Name] = Val(v); }
        return o;
    }
    static object Rules(int netId)
    {
        var db = MF("ItemDropsDB");
        var rules = (IEnumerable)db.GetType().GetMethod("GetRulesForNPCID", F).Invoke(db, new object[] { netId, true });
        return rules.Cast<object>().Select(r => DumpRule(r, 0)).ToList();
    }

    // ---- kills over many seeds (loot stream), contact, natural spawning ----
    static object Kills(int netId, int count, int dayFlag)
    {
        var rows = new List<object>();
        for (int k = 0; k < count; k++)
        {
            Reset(new World(), dayFlag == 1, true, dayFlag == 1 ? 20000 : 16000);
            Streams(500 + k);
            int slot = -1;
            Phase("SpawnNPCs", rngSpawn, () => slot = Birth(2400, 2400, netId));
            var n = ((Array)MF("npc")).GetValue(slot);
            var before = NpcFull(n);
            var kill = Phase("UpdatePlayers", rngPlayers, () => strikeNpc.Invoke(n, new object[] { 500, 4f, -1, false, false, 0 }));
            rows.Add(new O { ["seed"] = 500 + k, ["slot"] = slot, ["before"] = before, ["kill"] = kill, ["after"] = NpcFull(n) });
        }
        return new O { ["netId"] = netId, ["kills"] = rows };
    }
    static object Contact(int netId, int dx, int seed)
    {
        Reset(new World(), false, true, 16000);
        Streams(seed);
        var player = ((Array)MF("player")).GetValue(0);
        int slot = -1;
        var birth = Phase("SpawnNPCs", rngSpawn, () => slot = Birth(2202 + dx, 2400, netId));
        var n = ((Array)MF("npc")).GetValue(slot);
        var born = NpcFull(n);
        var pb = PlayerSnap(player);
        var phase = Phase("UpdatePlayers", rngPlayers, () => npcCollision.Invoke(player, null));
        return new O { ["netId"] = netId, ["dx"] = dx, ["seed"] = seed, ["slot"] = slot, ["birthPhase"] = birth, ["born"] = born,
            ["npc"] = NpcFull(n), ["playerBefore"] = pb,
            ["phase"] = phase, ["playerAfter"] = PlayerSnap(player),
            ["playerFields"] = new O { ["statDefense"] = Convert.ToInt32(G(player, "statDefense")), ["width"] = (int)G(player, "width"), ["height"] = (int)G(player, "height") } };
    }
    // Natural births: Main.UpdateWorld_SpawnNPCs under SwapRandom("SpawnNPCs") (NPC.SpawnNPC swaps in its own "SpawnNPC"
    // stream). A 1400x600 flat grass world (worldSurface 200), the one player in the middle, far from both oceans.
    // Every frame records the raw samples of both streams. A birth of a target net ID is followed for `follow` frames of
    // the real NPC.UpdateNPC (spawning paused), then removed; every other birth is removed at once, so each spawn frame
    // sees an empty NPC array.
    static object Natural(bool day, int seed, int[] targets, int want, int maxFrames, int follow)
    {
        var w = new World { width = 1400, height = 600, floor = 150, surface = 200, rock = 300, grass = true };
        Reset(w, day, true, day ? 20000 : 16000);
        MF("spawnTileX", 700); MF("spawnTileY", 149);
        var player = ((Array)MF("player")).GetValue(0);
        S(player, "position", new Vector2(700 * 16, 150 * 16 - 42));
        Streams(seed);
        var streams = (IDictionary)MF("_rngs");
        var inner = New(rngT, seed + 4000);
        streams.Add("SpawnNPC", inner);
        var npcs = (Array)MF("npc");
        var frames = new List<object>();
        int found = 0;
        string err = null;
        var statics = new O();
        foreach (var (owner, name) in new[] { ("Terraria.Main", "moonPhase"), ("Terraria.Main", "halloween"), ("Terraria.Main", "xMas"),
            ("Terraria.Main", "windSpeedTarget"), ("Terraria.Main", "expertMode"), ("Terraria.Main", "numClouds"), ("Terraria.Main", "cloudBGActive"),
            ("Terraria.NPC", "fireFlyChance"), ("Terraria.NPC", "fireFlyFriendly"), ("Terraria.NPC", "fireFlyMultiple"), ("Terraria.NPC", "butterflyChance"),
            ("Terraria.NPC", "goldCritterChance"), ("Terraria.NPC", "stinkBugChance"), ("Terraria.NPC", "savedAngler"), ("Terraria.NPC", "spawnRate"),
            ("Terraria.NPC", "maxSpawns"), ("Terraria.NPC", "defaultSpawnRate"), ("Terraria.NPC", "defaultMaxSpawns"), ("Terraria.Main", "worldID"),
            ("Terraria.Main", "time"), ("Terraria.Main", "dayTime"), ("Terraria.Main", "raining"), ("Terraria.Main", "spawnTileX") })
        {
            try { statics[owner + "." + name] = Val(Field(T(owner), name).GetValue(null)); }
            catch (Exception e) { statics[owner + "." + name] = "missing: " + e.GetType().Name; }
        }
        statics["tileSolid"] = Enumerable.Range(0, ((bool[])MF("tileSolid")).Length).Where(i => ((bool[])MF("tileSolid"))[i]).ToArray();
        statics["tileSolidTop"] = Enumerable.Range(0, ((bool[])MF("tileSolidTop")).Length).Where(i => ((bool[])MF("tileSolidTop"))[i]).ToArray();
        statics["wallHouse"] = Enumerable.Range(0, ((bool[])MF("wallHouse")).Length).Where(i => ((bool[])MF("wallHouse"))[i]).ToArray();
        for (int f = 1; f <= maxFrames && found < want && err == null; f++)
        {
            S(player, "nearbyActiveNPCs", 0f);
            var before = ActiveSlots("npc", Active);
            var innerBefore = CloneRng(inner);
            var outerBefore = CloneRng(rngSpawn);
            using ((IDisposable)swapRandom.Invoke(null, new object[] { "SpawnNPCs" }))
            {
                try { spawnWorld.Invoke(spawnWorld.IsStatic ? null : mainInstance, null); }
                catch (TargetInvocationException e) { err = e.InnerException.ToString(); }
            }
            var row = new O { ["frame"] = f, ["samples"] = Consumed(innerBefore, inner), ["outerSamples"] = Consumed(outerBefore, rngSpawn) };
            var fresh = ActiveSlots("npc", Active).Where(i => !before.Contains(i)).OrderBy(i => i).ToList();
            if (fresh.Count > 0 || err != null)
            {
                row["rngBefore"] = RngState(innerBefore);
                row["births"] = fresh.Select(i => NpcFull(npcs.GetValue(i))).ToList();
                row["error"] = err;
            }
            var target = fresh.Where(i => targets.Contains((int)G(npcs.GetValue(i), "netID"))).DefaultIfEmpty(-1).First();
            if (target >= 0)
            {
                found++;
                foreach (var i in fresh) if (i != target) S(npcs.GetValue(i), "active", false);
                var follows = new List<object>();
                for (int k = 1; k <= follow; k++)
                {
                    var n = npcs.GetValue(target);
                    var fr = new O { ["before"] = NpcFull(n) };
                    fr["update"] = Phase("UpdateNPCs", rngUpdateNpcs, () => updateNpc.Invoke(n, new object[] { target }));
                    fr["after"] = NpcFull(n);
                    follows.Add(fr);
                    if (!(bool)G(n, "active")) break;
                }
                row["follow"] = follows;
                row["nearbyAfterFollow"] = Val(G(player, "nearbyActiveNPCs"));
                // a despawn or death during the follow would set NPC.noSpawnCycle; the follow is the probe's own pause
                row["noSpawnCycleAfterFollow"] = (bool)Field(npcT, "noSpawnCycle").GetValue(null);
                Field(npcT, "noSpawnCycle").SetValue(null, false);
                // Player.Update clears nearbyActiveNPCs every frame; this probe does not run it.
                S(player, "nearbyActiveNPCs", 0f);
                row["followPlayer"] = PlayerSnap(player);
            }
            frames.Add(row);
            foreach (var i in ActiveSlots("npc", Active)) S(npcs.GetValue(i), "active", false);
        }
        return new O { ["day"] = day, ["seed"] = seed, ["player"] = PlayerSnap(player), ["statics"] = statics, ["found"] = found,
            ["error"] = err, ["frames"] = frames };
    }
    static MethodInfo spawnWorld;
    class Run1 { public string label; public int netId; public int x = 2400, y = 2400; public bool day; public bool rain = true; public double time = 16000;
        public int frames = 300; public int seed = 42; public float px = 2192, py = 2358; public List<int[]> walls = new List<int[]>();
        public int second = 0; public int[] strikes = new int[0]; public int floor = 150; public bool air = false; public bool grass = false; }

    static object RunNpc(Run1 r)
    {
        var w = new World { floor = r.floor, grass = r.grass };
        foreach (var c in r.walls) w.walls.Add(c);
        Reset(w, r.day, r.rain, r.time);
        Streams(r.seed);
        var player = ((Array)MF("player")).GetValue(0);
        S(player, "position", new Vector2(r.px, r.py));
        var birthRng = CloneRng(rngSpawn);
        int slot = -1, slot2 = -1;
        var birth = Phase("SpawnNPCs", rngSpawn, () => { slot = Birth(r.x, r.y, r.netId); if (r.second != 0) slot2 = Birth(r.x + 20, r.y - 6, r.second); });
        var npcs = (Array)MF("npc");
        var res = new O { ["label"] = r.label, ["netId"] = r.netId, ["anchor"] = new[] { r.x, r.y }, ["day"] = r.day, ["rain"] = r.rain,
            ["time"] = UD(r.time), ["seed"] = r.seed, ["player"] = PlayerSnap(player), ["floor"] = r.floor, ["walls"] = r.walls,
            ["slot"] = slot, ["slot2"] = slot2, ["birthPhase"] = birth,
            ["born"] = slot >= 0 ? NpcFull(npcs.GetValue(slot)) : null, ["born2"] = slot2 >= 0 ? NpcFull(npcs.GetValue(slot2)) : null };
        var frames = new List<object>();
        for (int f = 1; f <= r.frames; f++)
        {
            var row = new O { ["frame"] = f };
            var slots = new[] { slot, slot2 }.Where(s => s >= 0).ToArray();
            row["before"] = slots.Select(s => NpcFull(npcs.GetValue(s))).ToList();
            row["diag"] = new O { ["canHit"] = (bool)canHit.Invoke(null, new object[] { T("Terraria.Entity").GetProperty("Center", F).GetValue(npcs.GetValue(slot)), 1, 1,
                    T("Terraria.Entity").GetProperty("Center", F).GetValue(player), 1, 1 }),
                ["playerWet"] = (bool)G(player, "wet"), ["playerDead"] = (bool)G(player, "dead") };
            if (r.air) S(player, "velocity", Vector2.Zero);
            row["update"] = Phase("UpdateNPCs", rngUpdateNpcs, () => { foreach (var s in slots) if ((bool)G(npcs.GetValue(s), "active")) updateNpc.Invoke(npcs.GetValue(s), new object[] { s }); });
            row["after"] = slots.Select(s => NpcFull(npcs.GetValue(s))).ToList();
            if (r.strikes.Contains(f))
            {
                var n = npcs.GetValue(slot);
                row["strikeBefore"] = NpcFull(n);
                row["strike"] = Phase("UpdatePlayers", rngPlayers, () => strikeNpc.Invoke(n, new object[] { 12, 4f, -1, false, false, 0 }));
                row["strikeAfter"] = NpcFull(n);
            }
            frames.Add(row);
            if (slot >= 0 && !(bool)G(npcs.GetValue(slot), "active")) break;
        }
        res["frames"] = frames;
        return res;
    }

    static IEnumerable<Run1> Runs()
    {
        yield return new Run1 { label = "zombie-night-walk", netId = 223, frames = 300, walls = { new[] { 158, 147, 150 } } };
        yield return new Run1 { label = "zombie-small-night", netId = -54, frames = 200 };
        yield return new Run1 { label = "zombie-big-night", netId = -55, frames = 200 };
        yield return new Run1 { label = "zombie-day", netId = 223, day = true, time = 20000, frames = 200 };
        // natural births stand one tile into the ground (Spawner anchor (x*16+8, (y+1)*16)): the same in the arena
        yield return new Run1 { label = "zombie-embedded-dirt", netId = -55, y = 2416, frames = 120 };
        yield return new Run1 { label = "zombie-embedded-grass", netId = -55, y = 2416, frames = 120, grass = true };
        yield return new Run1 { label = "zombie-embedded-223", netId = 223, y = 2416, frames = 120, grass = true };
        yield return new Run1 { label = "zombie-hit-kill", netId = 223, frames = 120, strikes = new[] { 30, 31, 60, 61, 62, 63, 64 } };
        yield return new Run1 { label = "fish-chase", netId = 224, day = true, x = 2600, y = 2200, frames = 400 };
        yield return new Run1 { label = "fish-pair", netId = 224, second = 224, day = true, x = 2600, y = 2200, frames = 300 };
        yield return new Run1 { label = "fish-hit-kill", netId = 224, day = true, x = 2400, y = 2300, frames = 120, strikes = new[] { 20, 40 } };
        yield return new Run1 { label = "umbrella-hop", netId = 225, day = true, frames = 400 };
        yield return new Run1 { label = "umbrella-air-fall", netId = 225, day = true, y = 2000, frames = 200 };
        yield return new Run1 { label = "umbrella-hit-kill", netId = 225, day = true, frames = 120, strikes = new[] { 20, 21, 40, 41 } };
    }
    public static O Build(string only)
    {
        game = Probe.Game; var args = new string[] { Environment.GetCommandLineArgs()[1] };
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
        // Data2 fills the rest of Main.tileSolid (grass 2 among them), as in Main.Initialize and the other released probes.
        main.GetMethod("Initialize_TileAndNPCData2", F).Invoke(null, null);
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


        var itemT0 = T("Terraria.Item");
        // Main.Camera reads GameViewMatrix (as in the Guide-arrow probe): a SpriteViewMatrix over a 1120x704 viewport.
        {
            var viewType = T("Terraria.Graphics.SpriteViewMatrix");
            var view = New(viewType, new object[] { null });
            viewType.GetMethod("SetViewportOverride", F).Invoke(view,
                new object[] { new Microsoft.Xna.Framework.Graphics.Viewport(0, 0, 1120, 704) });
            MF("GameViewMatrix", view);
        }
        // Item.GetDrawHitbox reads TextureAssets.Item[39]: a loaded asset carrying only the real size of
        // Content/Images/Item_39.xnb (16x32, read by xnb_size.py into xnb.txt), as the Guide-arrow probe does.
        {
            var texT = typeof(Microsoft.Xna.Framework.Graphics.Texture2D);
            var tex = FormatterServices.GetUninitializedObject(texT);
            GC.SuppressFinalize(tex);
            Field(texT, "<Width>k__BackingField").SetValue(tex, 16);
            Field(texT, "<Height>k__BackingField").SetValue(tex, 32);
            var texAssetType = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(texT);
            var texAsset = New(texAssetType, "Images/Item_39");
            texAssetType.GetProperty("Value", F).SetValue(texAsset, tex);
            var texState = texAssetType.GetProperty("State", F);
            texState.SetValue(texAsset, Enum.Parse(texState.PropertyType, "Loaded"));
            ((Array)Field(T("Terraria.GameContent.TextureAssets"), "Item").GetValue(null)).SetValue(texAsset, 39);
        }
        bool Has(string n) { try { Field(projT, n); return true; } catch (MissingFieldException) { return false; } }
        ArrowInts = ArrowInts.Where(Has).ToArray();
        ArrowBools = ArrowBools.Where(Has).ToArray();
        ArrowFloats = ArrowFloats.Where(Has).ToArray();

        // NPC.FindFrame reads TextureAssets.Npc[type].Height: loaded assets carrying only the real sizes of
        // Content/Images/NPC_223/224/225.xnb (read by xnb_size.py into xnb.txt), as the Guide-arrow probe does for NPC_22.
        foreach (var (id, wd, ht) in new[] { (223, 34, 144), (224, 40, 128), (225, 48, 120) })
        {
            var texT = typeof(Microsoft.Xna.Framework.Graphics.Texture2D);
            var tex = FormatterServices.GetUninitializedObject(texT);
            GC.SuppressFinalize(tex);
            Field(texT, "<Width>k__BackingField").SetValue(tex, wd);
            Field(texT, "<Height>k__BackingField").SetValue(tex, ht);
            var at = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(texT);
            var npcAsset = New(at, "Images/NPC_" + id);
            at.GetProperty("Value", F).SetValue(npcAsset, tex);
            var st = at.GetProperty("State", F);
            st.SetValue(npcAsset, Enum.Parse(st.PropertyType, "Loaded"));
            ((Array)Field(T("Terraria.GameContent.TextureAssets"), "Npc").GetValue(null)).SetValue(npcAsset, id);
        }
        // Mono runs TownNPCProfiles' type initializer when it JITs NPC.GiveTownUniqueDataToNPCsThatNeedIt (inside NewNPC), even
        // for non-town NPCs. LegacyNPCProfile..ctor returns before touching Main.Assets when Main.dedServ: run that initializer
        // once under dedServ = true, then restore false. Town profiles never apply to the NPCs probed here.
        MF("dedServ", true);
        System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle);
        MF("dedServ", false);
        newNpc = npcT.GetMethods(F).Single(m => m.Name == "NewNPC" && m.GetParameters().Length == 10);
        updateNpc = npcT.GetMethod("UpdateNPC", F, null, new[] { typeof(int) }, null);
        strikeNpc = npcT.GetMethods(F).Single(m => m.Name == "StrikeNPC" && m.GetParameters().Length == 6);
        npcCollision = playerT.GetMethod("Update_NPCCollision", F);
        spawnWorld = main.GetMethod("UpdateWorld_SpawnNPCs", F);
        canHit = T("Terraria.Collision").GetMethod("CanHit", F, null, new[] { typeof(Vector2), typeof(int), typeof(int), typeof(Vector2), typeof(int), typeof(int) }, null);
        npcFieldsPresent = NpcFields.Where(n => { try { Field(npcT, n); return true; } catch (MissingFieldException) { return false; } }).ToArray();
        var runs = new List<object>();
        foreach (var r in Runs())
        {
            if (only != "" && !r.label.StartsWith(only)) continue;
            Console.WriteLine("run " + r.label);
            runs.Add(RunNpc(r));
        }
        var extras = new O();
        if (only == "" || only.StartsWith("rules")) extras["rules"] = new[] { 223, -54, -55, 224, 225 }.Select(id => new O { ["netId"] = id, ["rules"] = Rules(id) }).ToList();
        if (only == "" || only.StartsWith("kills")) extras["kills"] = new[] { (223, 0), (-54, 0), (-55, 0), (224, 1), (225, 1) }.Select(t => Kills(t.Item1, 40, t.Item2)).ToList();
        if (only == "" || only.StartsWith("contact")) extras["contact"] = new[] { 223, 224, 225 }.SelectMany(id => new[] { Contact(id, 0, 61), Contact(id, 6, 62) }).ToList();
        if (only == "" || only.StartsWith("natural")) extras["natural"] = new[] {
            Natural(false, 72, new[] { 223, -54, -55 }, 6, 40000, 240), Natural(true, 71, new[] { 224, 225 }, 6, 40000, 240) }.ToList();
        var rt = Type.GetType("Mono.Runtime");
        var dn = rt?.GetMethod("GetDisplayName", BindingFlags.NonPublic | BindingFlags.Static)?.Invoke(null, null);
        var doc = new O { ["runtime"] = (string)dn ?? "not-mono", ["terraria"] = game.FullName, ["npcFields"] = npcFieldsPresent, ["runs"] = runs, ["extras"] = extras };
        Console.WriteLine("captured " + runs.Count + " runs runtime=" + (dn ?? "not-mono"));
        return doc;
    }

    }
}
