using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using Microsoft.Xna.Framework;

// Zombie family probe (desktop 1.4.5.8, shipped Mono). Case kinds (cases.ndjson from gen_cases.py):
//   defaults {net}                       one NPC.SetDefaults(net) on a fresh NPC
//   natural  {scn, seed, burn, x, ...}   one Spawner.SpawnAnNPC (prepared by SetSpawnFlags/SetSpawnFlagsForChosenTile, as
//                                        TrySpawnAnNPC does); the scenario keeps the NPC of the requested netID
//   spawn    {scn, net, terrain, seed, npcX, playerX}  one NPC.NewNPC birth on a declared terrain
//   run      {scn, frames, [events]}     NPC.UpdateNPC(slot) calls on the scenario's live NPC (diffs per frame). The full state is recorded once at the
//                                        birth record (complete NPC object, player 0, Main.rand); declared events change it before
//                                        a frame. The replay carries NPC, terrain and Main.rand itself across all frames.
//   scan     {seedFrom, seedTo, net, x}  seed search only (many SpawnAnNPC calls; separate capture, not replayed)
// World: 512 x 600, dirt (type 0) from row 150 down, worldSurface 200, rockLayer 300, night, Main.dedServ false,
// audio not initialised (SoundEngine.IsAudioSupported false: no sound draws).
static partial class Probe
{
    const bool NeedsWorldInit = false;
    const int W = 512, H = 600, Floor = 150;
    static bool inited;
    static Type main, npcT, rnd, playerT, spawnerT, tileT;
    static readonly Dictionary<string, int> slots = new Dictionary<string, int>();
    static readonly Dictionary<string, string> terrains = new Dictionary<string, string>();

    static IEnumerable<Dictionary<string, object>> Generate() { yield break; }

    static object C(Type t, object o, string n, params object[] a) =>
        t.InvokeMember(n, F | BindingFlags.InvokeMethod | BindingFlags.OptionalParamBinding, null, o, a);
    static Array A(string n) => (Array)Field(main, n).GetValue(null);
    static void Fill(string n) { var a = A(n); for (int i = 0; i < a.Length; i++) a.SetValue(New(a.GetType().GetElementType()), i); }
    static object V(Vector2 v) => new object[] { Bits(v.X), Bits(v.Y) };

    static void Init()
    {
        if (inited) return; inited = true;
        main = T("Terraria.Main"); npcT = T("Terraria.NPC"); rnd = T("Terraria.Utilities.UnifiedRandom");
        playerT = T("Terraria.Player"); spawnerT = T("Terraria.NPC+Spawner"); tileT = T("Terraria.Tile");
        Field(T("Terraria.Program"), "SavePath").SetValue(null, System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "save"));
        var inst = FormatterServices.GetUninitializedObject(main); GC.SuppressFinalize(inst); Field(main, "instance").SetValue(null, inst);
        Field(main, "dedServ").SetValue(null, true); Field(main, "rand").SetValue(null, New(rnd, 42));
        main.GetMethod("Initialize_TileAndNPCData1", F).Invoke(null, null); main.GetMethod("Initialize_TileAndNPCData2", F).Invoke(null, null);
        SF("Terraria.Main", "maxTilesX", W); SF("Terraria.Main", "maxTilesY", H);
        SF("Terraria.Main", "leftWorld", 0f); SF("Terraria.Main", "rightWorld", W * 16f); SF("Terraria.Main", "topWorld", 0f); SF("Terraria.Main", "bottomWorld", H * 16f);
        SF("Terraria.Main", "worldSurface", 200d); SF("Terraria.Main", "rockLayer", 300d);
        SF("Terraria.Main", "netMode", 0); SF("Terraria.Main", "gameMenu", false); SF("Terraria.Main", "myPlayer", 0);
        SF("Terraria.Main", "screenPosition", new Vector2(3400, 1900)); SF("Terraria.Main", "screenWidth", 1120); SF("Terraria.Main", "screenHeight", 704);
        SF("Terraria.Main", "dayTime", false); SF("Terraria.Main", "time", 10000d);
        var tiles = Array.CreateInstance(tileT, W, H);
        for (int x = 0; x < W; x++) for (int y = 0; y < H; y++) tiles.SetValue(New(tileT), x, y);
        SF("Terraria.Main", "tile", tiles);
        SF("Terraria.Main", "Map", New(T("Terraria.Map.WorldMap"), W, H));   // TileFrame queues map updates (door hits)
        foreach (var n in new[] { "player", "npc", "projectile", "dust", "item", "gore", "combatText" }) Fill(n);
        for (int i = 0; i < A("dust").Length; i++) S(A("dust").GetValue(i), "dustIndex", i);
        for (int i = 0; i < A("npc").Length; i++) S(A("npc").GetValue(i), "whoAmI", i);
        for (int i = 0; i < A("player").Length; i++) S(A("player").GetValue(i), "whoAmI", i);
        SF("Terraria.NPC", "savedBartender", true); SF("Terraria.NPC", "savedAngler", true);
        // static initialisers that load textures unless Main.dedServ: run them once while dedServ is still true
        System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle);
        SF("Terraria.Main", "dedServ", false);
    }

    /// Declared terrain (identical generator in the Lean replay): dirt from row 150; "step" two blocks at 248-249/149;
    /// "wall" column 248 rows 142-149; "cliff" no ground at 247-259 for rows 150-179; "door" closed door (type 10) at 248 rows 147-149.
    static void Terrain(string name)
    {
        var tiles = (Array)SF("Terraria.Main", "tile");
        for (int x = 0; x < W; x++) for (int y = 100; y < 200; y++)
        {
            var t = tiles.GetValue(x, y);
            bool solid = y >= Floor && !(name == "cliff" && x >= 247 && x < 260 && y < 180)
                || name == "wall" && x == 248 && y >= 142 && y < 150
                || name == "step" && x >= 248 && x < 250 && y == 149;
            C(tileT, t, "active", solid); S(t, "type", (ushort)0); S(t, "frameX", (short)0); S(t, "frameY", (short)0);
            S(t, "liquid", (byte)0); C(tileT, t, "halfBrick", false); C(tileT, t, "slope", (byte)0); S(t, "wall", (ushort)0);
            if (name == "door" && x == 248 && y >= 146 && y < 150)
            {
                C(tileT, t, "active", true);
                if (y >= 147) { S(t, "type", (ushort)10); S(t, "frameY", (short)((y - 147) * 18)); }
            }
        }
    }

    static object Rng()
    {
        var r = SF("Terraria.Main", "rand");
        return new Dictionary<string, object> { ["table"] = ((int[])G(r, "SeedArray")).ToArray(), ["index"] = G(r, "inext") };
    }

    static readonly HashSet<string> Observed = new HashSet<string>(new[] {
        "type","netID","active","position","velocity","oldPosition","oldVelocity","width","height","direction","directionY","oldDirection",
        "oldDirectionY","spriteDirection","target","oldTarget","targetRect","ai","localAI","collideX","collideY","wet","life","lifeMax","damage",
        "defDamage","defense","defDefense","color","value","knockBackResist","alpha","npcSlots","timeLeft","scale","rotation","gfxOffY","stepSpeed",
        "stairFall","soundDelay","aiAction","justHit","netUpdate","despawnEncouraged","frame","frameCounter","lastInteraction","noGravity",
        "noTileCollide","wetCount","lavaWet","honeyWet","shimmerWet","immune","aiStyle","friendly","boss","townNPC" });
    static object Body(object n, bool full = false)
    {
        var d = new Dictionary<string, object>();
        foreach (var f in n.GetType().GetFields(F).Where(f => !f.IsStatic && (full || Observed.Contains(f.Name))))
        {
            object v = f.GetValue(n);
            if (v is float x) d[f.Name] = Bits(x);
            else if (v is double y) d[f.Name] = Bits(y);
            else if (v is Vector2 p) d[f.Name] = V(p);
            else if (v is Rectangle z) d[f.Name] = new object[] { z.X, z.Y, z.Width, z.Height };
            else if (v is Color c) d[f.Name] = new object[] { (int)c.R, (int)c.G, (int)c.B, (int)c.A };
            else if (v is float[] af) d[f.Name] = af.Select(q => (object)Bits(q)).ToArray();
            else if (v is int[] ai) d[f.Name] = ai.Select(q => (object)q).ToArray();
            else if (v is bool[] ab) d[f.Name] = ab.Select(q => (object)q).ToArray();
            else if (v is int || v is bool || v is byte || v is short || v is ushort || v is string) d[f.Name] = v;
        }
        return d;
    }

    static object PlayerState(object p) => new Dictionary<string, object>
    {
        ["active"] = G(p, "active"), ["dead"] = G(p, "dead"), ["ghost"] = G(p, "ghost"), ["position"] = V((Vector2)G(p, "position")),
        ["width"] = G(p, "width"), ["height"] = G(p, "height"), ["aggro"] = G(p, "aggro"), ["itemAnimation"] = G(p, "itemAnimation"),
        ["npcTypeNoAggro"] = null
    };

    static object ResetPlayer(int px)
    {
        var p = A("player").GetValue(0);
        S(p, "active", true); S(p, "dead", false); S(p, "ghost", false); S(p, "width", 20); S(p, "height", 42);
        S(p, "position", new Vector2(px, Floor * 16 - 42)); S(p, "statLife", 100); S(p, "statLifeMax", 100); S(p, "statLifeMax2", 100);
        return p;
    }

    static void ClearNpcs()
    {
        Array.Clear((int[])SF("Terraria.NPC", "spawnSlotProtected"), 0, ((int[])SF("Terraria.NPC", "spawnSlotProtected")).Length);
        foreach (var n in A("npc")) S(n, "active", false);
        foreach (var d in A("dust")) S(d, "active", false);
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        if (Environment.GetEnvironmentVariable("ZV_DEBUG") == null && c.ContainsKey("debug")) { try { return Case2(c); } catch (Exception e) { return new Dictionary<string, object> { ["error"] = e.ToString() }; } }
        return Case2(c);
    }
    static Dictionary<string, object> Case2(Dictionary<string, object> c)
    {
        Init();
        string kind = (string)c["kind"];
        if (kind == "defaults")
        {
            var n = New(npcT); C(npcT, n, "SetDefaults", I(c["net"]));
            var hit = G(n, "HitSound"); var death = G(n, "DeathSound");
            return new Dictionary<string, object> { ["body"] = Body(n, true), ["banner"] = C(npcT, n, "BannerID"),
                ["hitSound"] = hit == null ? null : new object[] { G(hit, "SoundId"), hit.GetType().GetProperty("Style", F).GetValue(hit) },
                ["deathSound"] = death == null ? null : new object[] { G(death, "SoundId"), death.GetType().GetProperty("Style", F).GetValue(death) } };
        }
        if (kind == "textures")
        {
            // Texture metadata only (no GPU): Asset<Texture2D> in Loaded state whose Value has the shipped XNB width/height
            // (sizes and XNB sha256 from tools/XnbSize.cs, npc-textures.json). FindFrame reads Height / npcFrameCount.
            var ta = T("Terraria.GameContent.TextureAssets"); var field = Field(ta, "Npc"); var arr = (Array)field.GetValue(null);
            if (arr == null) { arr = Array.CreateInstance(field.FieldType.GetElementType(), I(SF("Terraria.ID.NPCID", "Count"))); field.SetValue(null, arr); }
            var assetType = field.FieldType.GetElementType(); var installed = new List<object>();
            foreach (var kv in (Dictionary<string, object>)c["npc"])
            {
                int id = int.Parse(kv.Key); var wh = (List<object>)kv.Value;
                var tex = (Microsoft.Xna.Framework.Graphics.Texture2D)FormatterServices.GetUninitializedObject(typeof(Microsoft.Xna.Framework.Graphics.Texture2D)); GC.SuppressFinalize(tex);
                S(tex, "<Width>k__BackingField", I(wh[0])); S(tex, "<Height>k__BackingField", I(wh[1]));
                var a = New(assetType, "Images/NPC_" + id); assetType.GetProperty("Value", F).SetValue(a, tex);
                var st = assetType.GetProperty("State", F); st.SetValue(a, Enum.Parse(st.PropertyType, "Loaded")); arr.SetValue(a, id);
                installed.Add(new object[] { id, tex.Width, tex.Height, ((int[])SF("Terraria.Main", "npcFrameCount"))[id] });
            }
            return new Dictionary<string, object> { ["installed"] = installed };
        }
        if (kind == "spawn")
        {
            string scn = (string)c["scn"], terrain = (string)c["terrain"];
            ClearNpcs(); Terrain(terrain); terrains[scn] = terrain; SF("Terraria.Main", "dayTime", false);
            ResetPlayer(I(c["playerX"]));
            SF("Terraria.Main", "rand", New(rnd, I(c["seed"])));
            int slot = (int)C(npcT, null, "NewNPC", null, I(c["npcX"]), Floor * 16, I(c["net"]), 0, 0f, 0f, 0f, 0f, 255);
            slots[scn] = slot;
            return new Dictionary<string, object> { ["slot"] = slot, ["body"] = Body(A("npc").GetValue(slot), true), ["player"] = PlayerState(A("player").GetValue(0)), ["rng"] = Rng() };
        }
        if (kind == "natural" || kind == "scan")
        {
            Terrain("flat"); SF("Terraria.Main", "dayTime", false); SF("Terraria.Main", "time", 3600d);
            SF("Terraria.NPC", "fireFlyChance", I(c["fireFlyChance"])); SF("Terraria.NPC", "fireFlyMultiple", I(c["fireFlyMultiple"]));
            int px = I(c["playerX"]); var p = ResetPlayer(px);
            int x = I(c["x"]); int gy = Floor; var tile = ((Array)SF("Terraria.Main", "tile")).GetValue(x, gy);
            S(tile, "type", (ushort)2);   // grass under the spawn
            int from = kind == "scan" ? I(c["seedFrom"]) : I(c["seed"]), to = kind == "scan" ? I(c["seedTo"]) : I(c["seed"]) + 1;
            var found = new List<object>(); var hist = new Dictionary<string, int>(); Dictionary<string, object> result = null;
            for (int seed = from; seed < to; seed++)
            {
                ClearNpcs();
                SF("Terraria.Main", "rand", New(rnd, seed));
                var sp = New(spawnerT);
                C(spawnerT, sp, "SetSpawnFlags", p); C(spawnerT, sp, "SetSpawnFlagsForChosenTile", x, gy, gy, 2, 0); S(sp, "spawnFriendly", false);
                var entry = Rng();
                C(spawnerT, sp, "SpawnAnNPC", x, gy, 2, 0, false, 0);
                var births = new List<object>(); int wanted = -1;
                for (int i = 0; i < A("npc").Length; i++)
                {
                    var n = A("npc").GetValue(i); if (!(bool)G(n, "active")) continue;
                    births.Add(new object[] { i, G(n, "type"), G(n, "netID") });
                    if ((int)G(n, "netID") == I(c["net"])) wanted = i;
                }
                if (kind == "scan") { if (wanted >= 0) found.Add(seed); foreach (object[] b in births) { var k = b[2].ToString(); hist[k] = hist.ContainsKey(k) ? hist[k] + 1 : 1; } continue; }
                if (wanted < 0) throw new InvalidOperationException("no NPC of the requested netID was born");
                string scn = (string)c["scn"]; slots[scn] = wanted; terrains[scn] = "flat";
                Terrain("flat");   // grass tile back to dirt so the frames run on the declared terrain
                result = new Dictionary<string, object> { ["entry"] = entry, ["births"] = births, ["slot"] = wanted,
                    ["body"] = Body(A("npc").GetValue(wanted), true), ["player"] = PlayerState(p), ["rng"] = Rng(), ["spawnTile"] = new object[] { x, gy } };
            }
            return kind == "scan" ? new Dictionary<string, object> { ["seeds"] = found, ["births"] = hist.ToDictionary(k => k.Key, k => (object)k.Value) } : result;
        }
        if (kind == "run")
        {
            // frames NPC.UpdateNPC(slot) calls on the scenario's live NPC. Per frame: "b" = the observed fields whose JSON
            // changed since the previous frame (first frame: all observed fields), "ri" = Main.rand inext, "rs" = table
            // checksum (s = s*31 + (uint)SeedArray[i], i = 0..55), "d" = active dust count; the full table every 100 frames
            // and on the last frame ("rt"). Declared events (tick -> name) change the world before that frame.
            string scn = (string)c["scn"]; int slot = slots[scn]; var n = A("npc").GetValue(slot); var p = A("player").GetValue(0);
            var events = c.ContainsKey("events") ? (Dictionary<string, object>)c["events"] : new Dictionary<string, object>();
            int frames = I(c["frames"]); var outFrames = new List<object>(); var prev = new Dictionary<string, string>();
            for (int t = 0; t < frames; t++)
            {
                if (events.ContainsKey(t.ToString()))
                    switch ((string)events[t.ToString()])
                    {
                        case "day": SF("Terraria.Main", "dayTime", true); break;
                        case "night": SF("Terraria.Main", "dayTime", false); break;
                        case "hit": S(n, "justHit", true); S(n, "velocity", new Vector2(-3, -2)); S(n, "life", 30); break;
                        case "playerAway": S(p, "position", new Vector2(500, 500)); break;
                        case "playerDead": S(p, "dead", true); break;
                        default: throw new ArgumentException("event");
                    }
                C(npcT, n, "UpdateNPC", slot);
                var body = (Dictionary<string, object>)Body(n); var diff = new Dictionary<string, object>();
                foreach (var kv in body) { var j = Json.Write(kv.Value); string old; if (!prev.TryGetValue(kv.Key, out old) || old != j) { diff[kv.Key] = kv.Value; prev[kv.Key] = j; } }
                var r = SF("Terraria.Main", "rand"); var table = (int[])G(r, "SeedArray"); uint sum = 0; foreach (var v in table) sum = unchecked(sum * 31 + (uint)v);
                int dust = 0; foreach (var d in A("dust")) if ((bool)G(d, "active")) dust++;
                var f = new Dictionary<string, object> { ["b"] = diff, ["ri"] = G(r, "inext"), ["rs"] = (long)sum, ["d"] = dust };
                if (t % 100 == 99 || t == frames - 1) f["rt"] = table.ToArray();
                outFrames.Add(f);
            }
            return new Dictionary<string, object> { ["frames"] = outFrames };
        }
        throw new ArgumentException("kind " + kind);
    }
}
