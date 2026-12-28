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
using Microsoft.Xna.Framework.Audio;
using System.Runtime.CompilerServices;

// Wooden Bow use (Player.ItemCheck -> ItemCheck_TryStartUse/StartActualUse -> ItemCheck_Shoot -> PickAmmo) probe for
// Terraria desktop 1.4.5.8. Runs inside the shipped macOS Mono on an UNMODIFIED physical copy of Terraria.exe, by
// reflection only (helpers shared with ../original-player-arrows/ArrowProbe.cs). Each frame: Player.ResetEffects, the
// scenario's flags, then the real Player.ItemCheck() under SwapRandom("UpdatePlayers"); for end-to-end frames the real
// Main.UpdateWorld_Projectiles under SwapRandom("UpdateProjectiles") follows in the same frame.
// Audible bow and arrow sounds (Item_5 use sound, NPCHit1 / NPCKilled1 of a struck slime, the arrow's Dig at Kill) in the
// shipped macOS Mono with an UNMODIFIED Terraria.exe clone. Copy of ../original-bow-use/BowProbe.cs with the recording
// sound device of ../original-night-enemies (AudioPatch.cs rewrites only the private FNA.dll clone: SoundEffect.CreateInstance
// and SoundEffectInstance Play/Stop/Pause/Resume/Dispose and Volume/Pan/Pitch accessors call the hooks below). Terraria's
// LegacySoundPlayer runs unchanged with loaded sound assets that carry no audio data.
static class AudioProbe
{
    static Dictionary<SoundEffect, string> audioAssets = new Dictionary<SoundEffect, string>();
    static Dictionary<int, string> voices = new Dictionary<int, string>();
    static List<object> voiceOps = new List<object>();
    static int serial;
    public static SoundEffectInstance AudioCreate(SoundEffect effect)
    {
        var voice = (SoundEffectInstance)FormatterServices.GetUninitializedObject(typeof(SoundEffectInstance));
        GC.SuppressFinalize(voice);
        int id = ++serial;
        S(voice, "probeID", id); S(voice, "probeVolume", 1f); S(voice, "probeState", 2);
        voices[id] = audioAssets[effect];
        VoiceOp("create", voice);
        return voice;
    }
    public static void VoiceOp(string kind, SoundEffectInstance voice)
    {
        int id = (int)G(voice, "probeID");
        if (kind == "play" || kind == "resume") S(voice, "probeState", 0);
        if (kind == "stop" || kind == "dispose") S(voice, "probeState", 2);
        if (kind == "pause") S(voice, "probeState", 1);
        voiceOps.Add(new O { ["kind"] = kind, ["id"] = id, ["asset"] = voices[id], ["volume"] = U((float)G(voice, "probeVolume")),
            ["pan"] = U((float)G(voice, "probePan")), ["pitch"] = U((float)G(voice, "probePitch")) });
    }
    static int Count(string name, int fallback)
    {
        try { return Convert.ToInt32(Field(T("Terraria.ID.SoundID"), name).GetValue(null)); } catch (Exception) { return fallback; }
    }
    // A LegacySoundPlayer whose Item_5, Dig_0..2, NPC_Hit_1 and NPC_Killed_1 assets are loaded (no audio data behind them).
    static void InitAudio(float volume)
    {
        serial = 0; voices.Clear(); voiceOps.Clear(); audioAssets.Clear();
        var legacy = FormatterServices.GetUninitializedObject(T("Terraria.Audio.LegacySoundPlayer"));
        foreach (var (field, size, loaded, prefix) in new[] {
            ("Item", Count("ItemSoundCount", 300), new[] { 5 }, "Item_"), ("Dig", 3, new[] { 0, 1, 2 }, "Dig_"),
            ("NpcHit", Count("NPCHitCount", 100), new[] { 1 }, "NPC_Hit_"), ("NpcKilled", Count("NPCDeathCount", 100), new[] { 1 }, "NPC_Killed_") })
        {
            var f = Field(legacy.GetType(), "Sound" + field);
            var assets = Array.CreateInstance(f.FieldType.GetElementType(), size);
            foreach (var i in loaded)
            {
                string label = "Sounds/" + prefix + i;
                var asset = New(assets.GetType().GetElementType(), label);
                var effect = (SoundEffect)FormatterServices.GetUninitializedObject(typeof(SoundEffect));
                GC.SuppressFinalize(effect);
                asset.GetType().GetProperty("Value", F).SetValue(asset, effect);
                var state = asset.GetType().GetProperty("State", F);
                state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
                assets.SetValue(asset, i);
                audioAssets[effect] = label;
            }
            f.SetValue(legacy, assets);
            S(legacy, "SoundInstance" + field, new SoundEffectInstance[size]);
        }
        Field(T("Terraria.Audio.SoundEngine"), "LegacySoundPlayer").SetValue(null, legacy);
        Field(T("Terraria.Audio.SoundEngine"), "<IsAudioSupported>k__BackingField").SetValue(null, true);
        ((IList)Field(T("Terraria.Audio.SoundInstanceGarbageCollector"), "_activeSounds").GetValue(null)).Clear();
        MF("soundVolume", volume);
    }
    static object AudioContext()
    {
        var camera = MF("Camera");
        var center = (Vector2)camera.GetType().GetProperty("Center", F).GetValue(camera);
        return new O { ["cameraCenter"] = V(center), ["maxWorldViewWidth"] = U((float)((Point)MF("MaxWorldViewSize")).X),
            ["attenuationDistance"] = U((float)Field(T("Terraria.Audio.LegacySoundPlayer"), "SoundAttenuationDistance").GetValue(null)),
            ["soundVolume"] = U((float)MF("soundVolume")) };
    }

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


    static Type itemT0;
    static object PlayerState(object p)
    {
        var inv = (Array)G(p, "inventory");
        var slots = new List<object>();
        for (int i = 0; i < inv.Length; i++)
        {
            var it = inv.GetValue(i);
            slots.Add(new[] { (int)G(it, "type"), (int)G(it, "stack") });
        }
        object I(string n) => Convert.ToInt32(G(p, n));
        return new O {
            ["itemAnimation"] = I("itemAnimation"), ["itemAnimationMax"] = I("itemAnimationMax"),
            ["itemTime"] = I("itemTime"), ["itemTimeMax"] = I("itemTimeMax"), ["reuseDelay"] = I("reuseDelay"),
            ["direction"] = I("direction"), ["itemRotation"] = U((float)G(p, "itemRotation")),
            ["releaseUseItem"] = (bool)G(p, "releaseUseItem"), ["controlUseItem"] = (bool)G(p, "controlUseItem"),
            ["channel"] = (bool)G(p, "channel"), ["pendingItemReuse"] = (bool)G(p, "pendingItemReuse"),
            ["lastItemUseAttemptSuccess"] = (bool)G(p, "lastItemUseAttemptSuccess"),
            ["toolTime"] = I("toolTime"), ["attackCD"] = I("attackCD"),
            ["position"] = V((Vector2)G(p, "position")), ["gfxOffY"] = U((float)G(p, "gfxOffY")),
            ["width"] = I("width"), ["height"] = I("height"), ["gravDir"] = U((float)G(p, "gravDir")),
            ["fullRotation"] = U((float)G(p, "fullRotation")),
            ["rangedDamage"] = U((float)G(p, "rangedDamage")), ["arrowDamage"] = U((float)G(p, "arrowDamage")),
            ["rangedCrit"] = I("rangedCrit"), ["revolverCritChanceBonus"] = I("revolverCritChanceBonus"),
            ["rangedMultDamage"] = U((float)G(p, "rangedMultDamage")), ["arrowDamageAdditiveStack"] = U((float)G(p, "arrowDamageAdditiveStack")),
            ["frozen"] = (bool)G(p, "frozen"), ["inventory"] = slots };
    }
    static object ItemFields(object it)
    {
        object I(string n) => Convert.ToInt32(G(it, n));
        return new O {
            ["type"] = I("type"), ["stack"] = I("stack"), ["damage"] = I("damage"), ["useAnimation"] = I("useAnimation"),
            ["useTime"] = I("useTime"), ["reuseDelay"] = I("reuseDelay"), ["useStyle"] = I("useStyle"),
            ["shoot"] = I("shoot"), ["useAmmo"] = I("useAmmo"), ["ammo"] = I("ammo"), ["autoReuse"] = (bool)G(it, "autoReuse"),
            ["consumable"] = (bool)G(it, "consumable"), ["shootSpeed"] = U((float)G(it, "shootSpeed")),
            ["knockBack"] = U((float)G(it, "knockBack")), ["prefix"] = I("prefix"), ["ranged"] = (bool)G(it, "ranged"),
            ["shootsEveryUse"] = (bool)G(it, "shootsEveryUse"), ["crit"] = I("crit") };
    }
    static object NewItem(int type, int stack, int prefix = 0)
    {
        var it = New(itemT0);
        itemT0.GetMethods(F).Single(m => m.Name == "SetDefaults" && m.GetParameters().Length == 2 &&
            m.GetParameters()[0].ParameterType == typeof(int)).Invoke(it, new object[] { type, null });
        if (type != 0) S(it, "stack", stack);
        if (prefix != 0) itemT0.GetMethods(F).Single(m => m.Name == "Prefix" && m.GetParameters().Length == 1).Invoke(it, new object[] { prefix });
        return it;
    }

    class Frame { public bool use; public int mouseX = 900, mouseY = 360; public bool projectiles; }
    class BowCase
    {
        public string label;
        public int seed = 42, projSeed = 42;
        public int bow = 39, bowPrefix = 0;
        public float soundVolume = 1f;
        public int targetLife = 0;
        public List<int[]> slots = new List<int[]>(); // {slot, type, stack}
        public string[] flags = new string[0];        // bool Player fields set after ResetEffects each frame
        public int direction = 1; public float gravDir = 1; public float gfxOffY = 0;
        public float px = 2192, py = 2358;
        public List<Frame> frames = new List<Frame>();
        public bool target = false;
        public int startItemAnimation = -1;
    }
    static List<Frame> Frames(int n, Func<int, Frame> f) => Enumerable.Range(0, n).Select(f).ToList();

    static bool diag;
    public static List<string> diagLog = new List<string>();
    public static void DiagSample(int v) { if (diag) DiagHit("sample " + v); }
    public static void DiagHit(string what) => diagLog.Add(what + " <- " + string.Join(" <- ",
        new System.Diagnostics.StackTrace().GetFrames().Skip(2).Take(9).Select(f => f.GetMethod().DeclaringType?.Name + "." + f.GetMethod().Name)));
    static object DiagRng(int seed)
    {
        Console.WriteLine("UnifiedRandom sealed=" + rngT.IsSealed + " " + string.Join(",", rngT.GetMethods(F).Where(m => m.Name.StartsWith("Next") || m.Name == "Sample")
            .Select(m => m.Name + "(" + m.GetParameters().Length + ")v=" + m.IsVirtual + "f=" + m.IsFinal)));
        var ab = AppDomain.CurrentDomain.DefineDynamicAssembly(new AssemblyName("DiagRng"), System.Reflection.Emit.AssemblyBuilderAccess.Run);
        var mb = ab.DefineDynamicModule("DiagRng");
        var tb = mb.DefineType("DiagRandom", TypeAttributes.Public, rngT);
        var ctor = tb.DefineConstructor(MethodAttributes.Public, CallingConventions.Standard, new[] { typeof(int) });
        var il = ctor.GetILGenerator();
        il.Emit(System.Reflection.Emit.OpCodes.Ldarg_0); il.Emit(System.Reflection.Emit.OpCodes.Ldarg_1);
        il.Emit(System.Reflection.Emit.OpCodes.Call, rngT.GetConstructor(F, null, new[] { typeof(int) }, null));
        il.Emit(System.Reflection.Emit.OpCodes.Ret);
        var hit = typeof(AudioProbe).GetMethod("DiagHit");
        foreach (var m in rngT.GetMethods(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).Where(m => m.IsVirtual && !m.IsFinal && m.DeclaringType == rngT))
        {
            var ps = m.GetParameters().Select(x => x.ParameterType).ToArray();
            var o = tb.DefineMethod(m.Name, (m.Attributes & ~MethodAttributes.NewSlot) | MethodAttributes.ReuseSlot, m.ReturnType, ps);
            var g = o.GetILGenerator();
            g.Emit(System.Reflection.Emit.OpCodes.Ldstr, m.Name + "(" + ps.Length + ")");
            g.Emit(System.Reflection.Emit.OpCodes.Call, hit);
            g.Emit(System.Reflection.Emit.OpCodes.Ldarg_0);
            for (short i = 1; i <= ps.Length; i++) g.Emit(System.Reflection.Emit.OpCodes.Ldarg, i);
            g.Emit(System.Reflection.Emit.OpCodes.Call, m);
            g.Emit(System.Reflection.Emit.OpCodes.Ret);
            tb.DefineMethodOverride(o, m);
        }
        return Activator.CreateInstance(tb.CreateType(), seed);
    }
    static object RunBow(BowCase c)
    {
        FillArray("projectile", projT);
        FillArray("dust", dustT);
        FillArray("combatText", textT);
        FillArray("item", itemT);
        FillArray("npc", npcT);
        Build(new World());
        var player = New(playerT);
        ((Array)MF("player")).SetValue(player, 0);
        S(player, "active", true);
        S(player, "whoAmI", 0);
        S(player, "position", new Vector2(c.px, c.py));
        S(player, "direction", c.direction);
        S(player, "gravDir", c.gravDir);
        S(player, "gfxOffY", c.gfxOffY);
        var inv = (Array)G(player, "inventory");
        for (int i = 0; i < inv.Length; i++) inv.SetValue(NewItem(0, 0), i);
        inv.SetValue(NewItem(c.bow, 1, c.bowPrefix), 0);
        foreach (var s in c.slots) inv.SetValue(NewItem(s[1], s[2]), s[0]);
        object npc = null;
        if (c.target)
        {
            npc = SpawnNpc(-3, 2);
            S(npc, "position", new Vector2(2420, 2383));
            if (c.targetLife > 0) { S(npc, "life", c.targetLife); S(npc, "lifeMax", c.targetLife); }
        }
        var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        var playerRng = New(rngT, c.seed);
        var projRng = New(rngT, c.projSeed);
        streams.Add("UpdatePlayers", playerRng);
        streams.Add("UpdateProjectiles", projRng);
        MF("_rngs", streams);
        MF("rand", New(rngT, 1212));
        InitAudio(c.soundVolume);
        var audioContext = AudioContext();
        var resetEffects = playerT.GetMethod("ResetEffects", F);
        var itemCheck = playerT.GetMethod("ItemCheck", F, null, Type.EmptyTypes, null);
        var setDefaults = new O { ["bow"] = ItemFields(inv.GetValue(0)) };
        var ammoOrder = ((int[])Field(playerT, "AmmoSlotOrder_Default").GetValue(null)).ToArray();
        var frames = new List<object>();
        int frameNo = 0;
        // every case starts with one idle frame, so releaseUseItem is the original's "button was up" state
        foreach (var f in new[] { Idle(c.frames.Count > 0 && c.frames[0].projectiles) }.Concat(c.frames))
        {
            frameNo++;
            resetEffects.Invoke(player, null);
            foreach (var flag in c.flags) S(player, flag, true);
            S(player, "controlUseItem", f.use);
            MF("mouseX", f.mouseX);
            MF("mouseY", f.mouseY);
            var before = PlayerState(player);
            var projBefore = ActiveSlots("projectile", Active);
            var rngBefore = CloneRng(playerRng);
            string error = null;
            voiceOps.Clear();
            using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdatePlayers" }))
            {
                try { itemCheck.Invoke(player, null); }
                catch (TargetInvocationException e) { error = e.InnerException.ToString(); }
            }
            var raw = Consumed(rngBefore, playerRng);
            var spawned = Fresh("projectile", projBefore, Active, (p, i) => Arrow(p));
            var row = new O {
                ["frame"] = frameNo, ["use"] = f.use, ["mouse"] = new[] { f.mouseX, f.mouseY }, ["error"] = error,
                ["before"] = before, ["after"] = PlayerState(player), ["rngBefore"] = RngState(rngBefore),
                ["rngAfter"] = RngState(playerRng), ["samples"] = raw, ["spawned"] = spawned, ["voiceOps"] = voiceOps.ToList() };
            if (f.projectiles)
            {
                var pBefore = CloneRng(projRng);
                var dustBefore = ActiveSlots("dust", Active);
                var arrows = ActiveSlots("projectile", Active).OrderBy(i => i).ToList();
                var arrowBefore = arrows.Select(i => Arrow(((Array)MF("projectile")).GetValue(i))).ToList();
                var npcBefore = npc == null ? null : Npc(npc);
                voiceOps.Clear();
                using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdateProjectiles" }))
                    updateProjectiles.Invoke(mainInstance, null);
                row["projectilePhase"] = new O {
                    ["rngBefore"] = RngState(pBefore), ["rngAfter"] = RngState(projRng), ["samples"] = Consumed(pBefore, projRng),
                    ["arrowsBefore"] = arrowBefore, ["arrowsAfter"] = arrows.Select(i => Arrow(((Array)MF("projectile")).GetValue(i))).ToList(),
                    ["npcBefore"] = npcBefore, ["npcAfter"] = npc == null ? null : Npc(npc),
                    ["dust"] = Fresh("dust", dustBefore, Active, Particle), ["voiceOps"] = voiceOps.ToList() };
            }
            frames.Add(row);
            if (error != null) break;
        }
        return new O {
            ["label"] = c.label, ["seed"] = c.seed, ["projSeed"] = c.projSeed, ["flags"] = c.flags,
            ["screen"] = new[] { 1750, 1820, 1120, 704 }, ["items"] = setDefaults, ["ammoOrder"] = ammoOrder,
            ["target"] = npc == null ? null : Npc(npc), ["audio"] = audioContext, ["frames"] = frames };
    }

    static Frame Use(int mx = 900, int my = 360, bool proj = false) => new Frame { use = true, mouseX = mx, mouseY = my, projectiles = proj };
    static Frame Idle(bool proj = false) => new Frame { use = false, projectiles = proj };
    static List<Frame> Click(int hold, int idle, int mx = 900, int my = 360) =>
        Enumerable.Range(0, hold).Select(_ => Use(mx, my)).Concat(Enumerable.Range(0, idle).Select(_ => Idle())).ToList();

    static IEnumerable<BowCase> Cases()
    {
        // the Item_5 pitch falls between the per-frame Next(3) and the conservation rolls of the same frame
        yield return new BowCase { label = "audio-click-ammo-potion", seed = 3, flags = new[] { "ammoPotion" }, slots = { new[] { 54, 40, 9 } }, frames = Click(1, 30) };
        yield return new BowCase { label = "audio-all-conservation", seed = 7,
            flags = new[] { "magicQuiver", "ammoBox", "ammoPotion", "huntressAmmoCost90", "chloroAmmoCost80", "ammoCost80", "ammoCost75" },
            slots = { new[] { 54, 40, 9 } }, frames = Click(1, 30).Concat(Click(1, 30)).Concat(Click(1, 30)).ToList() };
        yield return new BowCase { label = "audio-two-shots", seed = 21, slots = { new[] { 54, 40, 9 } }, frames = Click(1, 31).Concat(Click(1, 31)).ToList() };
        yield return new BowCase { label = "audio-hold", seed = 22, slots = { new[] { 54, 40, 9 } }, frames = Click(70, 3) };
        yield return new BowCase { label = "audio-pan-left", seed = 23, px = 600, slots = { new[] { 54, 40, 9 } }, frames = Click(1, 30, 120, 300) };
        yield return new BowCase { label = "audio-far-silent", seed = 24, px = 5200, slots = { new[] { 54, 40, 9 } }, frames = Click(1, 30) };
        yield return new BowCase { label = "audio-volume-zero", seed = 25, soundVolume = 0f, slots = { new[] { 54, 40, 9 } }, frames = Click(1, 30) };
        yield return new BowCase { label = "audio-half-volume", seed = 26, soundVolume = 0.5f, slots = { new[] { 54, 40, 9 } }, frames = Click(1, 30) };
        // end-to-end: the same frame's projectile phase; arrow into a green slime (NPCHit1, NPCKilled1, Dig at Kill)
        yield return new BowCase { label = "audio-e2e-hit", target = true, projSeed = 9, slots = { new[] { 54, 40, 4 } },
            frames = Enumerable.Range(0, 40).Select(i => i == 0 ? Use(900, 560, true) : Idle(true)).ToList() };
        yield return new BowCase { label = "audio-e2e-lethal", target = true, targetLife = 2, projSeed = 12, slots = { new[] { 54, 40, 4 } },
            frames = Enumerable.Range(0, 40).Select(i => i == 0 ? Use(900, 560, true) : Idle(true)).ToList() };
        yield return new BowCase { label = "audio-e2e-survive", target = true, targetLife = 200, projSeed = 19, slots = { new[] { 54, 40, 4 } },
            frames = Enumerable.Range(0, 40).Select(i => i == 0 ? Use(900, 560, true) : Idle(true)).ToList() };
        yield return new BowCase { label = "audio-e2e-two-hits", target = true, targetLife = 30, seed = 31, projSeed = 29, slots = { new[] { 54, 40, 4 } },
            frames = Enumerable.Range(0, 80).Select(i => i == 0 || i == 40 ? Use(900, 560, true) : Idle(true)).ToList() };
        yield return new BowCase { label = "audio-e2e-arc-dig", projSeed = 10, slots = { new[] { 54, 40, 4 } },
            frames = Enumerable.Range(0, 200).Select(i => i == 0 ? Use(900, 300, true) : Idle(true)).ToList() };
        yield return new BowCase { label = "audio-e2e-arc-far", px = 5200, projSeed = 11, slots = { new[] { 54, 40, 4 } },
            frames = Enumerable.Range(0, 200).Select(i => i == 0 ? Use(120, 300, true) : Idle(true)).ToList() };
    }
    static void Main(string[] args)
    {
        var root = AppDomain.CurrentDomain.BaseDirectory;
        AppDomain.CurrentDomain.AssemblyResolve += (o, e) =>
        {
            var n = new AssemblyName(e.Name).Name;
            // the patched FNA clone calls back into this probe assembly (renamed AudioMono.exe on disk)
            if (n == typeof(AudioProbe).Assembly.GetName().Name) return typeof(AudioProbe).Assembly;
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


        itemT0 = T("Terraria.Item");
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
        var only = args.Length > 1 ? args[1] : "";
        if (only.StartsWith("diag:")) { diag = true; only = only.Substring(5); }
        var cases = new List<object>();
        foreach (var c in Cases())
        {
            if (only != "" && !c.label.StartsWith(only)) continue;
            Console.WriteLine("case " + c.label);
            cases.Add(RunBow(c));
        }
        var rt = Type.GetType("Mono.Runtime");
        var dn = rt?.GetMethod("GetDisplayName", BindingFlags.NonPublic | BindingFlags.Static)?.Invoke(null, null);
        var doc = new O { ["runtime"] = (string)dn ?? "not-mono", ["terraria"] = game.FullName, ["cases"] = cases };
        if (diag) { doc["diagnosticOnly"] = true; doc["diagLog"] = diagLog; }
        var sb = new StringBuilder();
        Json(sb, doc);
        File.WriteAllText(args[0], sb.ToString());
        Console.WriteLine("captured " + cases.Count + " cases runtime=" + (dn ?? "not-mono"));
    }
}
