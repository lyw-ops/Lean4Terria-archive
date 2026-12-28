using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

public static class Probe
{
    private const BindingFlags Members =
        BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
    private static Assembly game, relogic;
    private static Type main, npcType, projectileType, randomType;
    private static object observedGuide, observedRng, aiBefore, aiAfter, attempt, exit;
    private static List<int> samples;
    private static List<object> rolls, shots;

    public static void Main(string[] args)
    {
        var root = AppContext.BaseDirectory;
        AssemblyLoadContext.Default.Resolving += (context, assembly) =>
        {
            var path = Path.Combine(root, assembly.Name + ".dll");
            return File.Exists(path) ? context.LoadFromAssemblyPath(path) : null;
        };
        Run(args);
    }

    private static Type Type(string name) => game.GetType(name, true);
    private static FieldInfo Field(Type kind, string name)
    {
        for (; kind != null; kind = kind.BaseType)
        {
            var field = kind.GetField(name, Members | BindingFlags.DeclaredOnly);
            if (field != null) return field;
        }
        throw new MissingFieldException(name);
    }
    private static object Get(object owner, string name) => Field(owner.GetType(), name).GetValue(owner);
    private static void Set(object owner, string name, object value) => Field(owner.GetType(), name).SetValue(owner, value);
    private static void MainField(string name, object value) => Field(main, name).SetValue(null, value);
    private static object MainField(string name) => Field(main, name).GetValue(null);
    private static object New(Type kind, params object[] args) =>
        Activator.CreateInstance(kind, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic, null, args, null);
    private static uint Bits(float n) => BitConverter.SingleToUInt32Bits(n);
    private static ulong Bits(double n) => BitConverter.DoubleToUInt64Bits(n);
    private static uint[] Vec(Vector2 v) => new[] { Bits(v.X), Bits(v.Y) };
    private static object Rng(object rng) => new { index = Convert.ToUInt32(Get(rng, "inext")), table = ((int[])Get(rng, "SeedArray")).ToArray() };

    public static void RecordSample(int value, object rng)
    {
        if (ReferenceEquals(rng, observedRng)) samples.Add(value);
    }
    public static void RecordNext(int value, int bound, object rng)
    {
        if (ReferenceEquals(rng, observedRng)) rolls.Add(new { value, bound, atSample = samples.Count });
    }
    public static void BeforeAi(object who)
    {
        if (ReferenceEquals(who, observedGuide)) aiBefore = Npc(who);
    }
    public static void AfterAi(object who)
    {
        if (ReferenceEquals(who, observedGuide)) aiAfter = Npc(who);
    }
    public static void BeforeBowAttempt(object who)
    {
        if (ReferenceEquals(who, observedGuide)) attempt = new { state = Npc(who), samples = samples.Count };
    }
    public static void AfterBowExit(object who)
    {
        if (ReferenceEquals(who, observedGuide)) exit = new { state = Npc(who), samples = samples.Count };
    }
    public static void RecordSpawn(object source, float x, float y, float vx, float vy,
        int type, int damage, float knockback, int owner, float ai0, float ai1, float ai2)
    {
        if (observedGuide == null) return;
        shots.Add(new {
            source = source.GetType().Name, atSamples = samples.Count, position = Vec(new Vector2(x, y)),
            velocity = Vec(new Vector2(vx, vy)), type, damage, knockback = Bits(knockback), owner,
            ai = new[] { Bits(ai0), Bits(ai1), Bits(ai2) }
        });
    }

    private static object Npc(object npc)
    {
        var frame = (Rectangle)Get(npc, "frame");
        return new {
            position = Vec((Vector2)Get(npc, "position")), velocity = Vec((Vector2)Get(npc, "velocity")),
            oldPosition = Vec((Vector2)Get(npc, "oldPosition")), oldVelocity = Vec((Vector2)Get(npc, "oldVelocity")),
            ai = ((float[])Get(npc, "ai")).Select(Bits).ToArray(),
            local = ((float[])Get(npc, "localAI")).Select(Bits).ToArray(),
            direction = (int)Get(npc, "direction"), spriteDirection = (int)Get(npc, "spriteDirection"),
            target = (int)Get(npc, "target"), directionY = (int)Get(npc, "directionY"),
            row = frame.Y / 56, frame = new[] { frame.X, frame.Y, frame.Width, frame.Height },
            frameCounter = Bits((double)Get(npc, "frameCounter")),
            netUpdate = (bool)Get(npc, "netUpdate"), collideY = (bool)Get(npc, "collideY"),
            gfxOffY = Bits((float)Get(npc, "gfxOffY"))
        };
    }

    private static object Arrow(object p) => new {
        slot = (int)Get(p, "whoAmI"), position = Vec((Vector2)Get(p, "position")), velocity = Vec((Vector2)Get(p, "velocity")),
        width = (int)Get(p, "width"), height = (int)Get(p, "height"), type = (int)Get(p, "type"),
        damage = (int)Get(p, "damage"), knockback = Bits((float)Get(p, "knockBack")), owner = (int)Get(p, "owner"),
        ai = ((float[])Get(p, "ai")).Select(Bits).ToArray(), friendly = (bool)Get(p, "friendly"),
        hostile = (bool)Get(p, "hostile"), npcProj = (bool)Get(p, "npcProj"), noDropItem = (bool)Get(p, "noDropItem"),
        timeLeft = (int)Get(p, "timeLeft"), penetrate = (int)Get(p, "penetrate"),
        tileCollide = (bool)Get(p, "tileCollide"), aiStyle = (int)Get(p, "aiStyle")
    };

    private static void FillArray(string name, Type kind)
    {
        var array = (Array)MainField(name);
        for (int i = 0; i < array.Length; ++i) array.SetValue(New(kind), i);
    }

    private static void World()
    {
        const int width = 360, height = 290, floor = 150;
        MainField("maxTilesX", width);
        MainField("maxTilesY", height);
        MainField("rightWorld", (float)(width * 16));
        MainField("bottomWorld", (float)(height * 16));
        MainField("worldSurface", (double)floor);
        MainField("rockLayer", 235d);
        MainField("dayTime", true);
        MainField("time", 13500d);
        MainField("netMode", 0);
        MainField("dedServ", false);
        MainField("gameMenu", false);
        MainField("myPlayer", 0);
        ((bool[])MainField("tileSolid"))[0] = true;
        var tileType = Type("Terraria.Tile");
        var tiles = Array.CreateInstance(tileType, width, height);
        var active = tileType.GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        for (int x = 0; x < width; ++x)
        for (int y = 0; y < height; ++y)
        {
            var tile = New(tileType);
            if (y >= floor) active.Invoke(tile, new object[] { true });
            tiles.SetValue(tile, x, y);
        }
        MainField("tile", tiles);
        FillArray("npc", npcType);
        FillArray("projectile", projectileType);
        FillArray("player", Type("Terraria.Player"));
        var localPlayer = ((Array)MainField("player")).GetValue(0);
        Set(localPlayer, "position", new Vector2(2840, 2358));
        Set(localPlayer, "active", true);
        MainField("screenPosition", new Vector2(1750, 1820));
        MainField("screenWidth", 1120);
        MainField("screenHeight", 704);
    }

    private static void Texture(string dimensions)
    {
        var guide = File.ReadLines(dimensions).First().Split(' ');
        var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
        GC.SuppressFinalize(texture);
        Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(texture, int.Parse(guide[1]));
        Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(texture, int.Parse(guide[2]));
        var assetType = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(typeof(Texture2D));
        var asset = New(assetType, "Images/NPC_22");
        assetType.GetProperty("Value", Members).SetValue(asset, texture);
        var state = assetType.GetProperty("State", Members);
        state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
        var assets = (Array)Field(Type("Terraria.GameContent.TextureAssets"), "Npc").GetValue(null);
        assets.SetValue(asset, 22);
    }

    private static object Defaults(int kind, int slot)
    {
        var npc = New(npcType);
        var spawnParams = Type("Terraria.NPCSpawnParams");
        npcType.GetMethod("SetDefaults", Members, null, new[] { typeof(int), spawnParams }, null)
            .Invoke(npc, new[] { (object)kind, Activator.CreateInstance(spawnParams) });
        ((Array)MainField("npc")).SetValue(npc, slot);
        Set(npc, "whoAmI", slot);
        return npc;
    }

    private static object Range(string label, int seed, int kind, float dx, float dy, bool removeTarget)
    {
        var guide = Defaults(22, 1);
        Set(guide, "position", new Vector2(2192, 2360));
        Set(guide, "homeTileX", 137);
        Set(guide, "homeTileY", 150);
        Set(guide, "homeless", true);
        Set(guide, "direction", dx > 0 ? -1 : 1);
        Set(guide, "spriteDirection", dx > 0 ? -1 : 1);
        var slime = Defaults(kind, 2);
        var size = new Vector2((int)Get(slime, "width"), (int)Get(slime, "height"));
        Set(slime, "position", new Vector2(2201 + dx, 2380 + dy) - new Vector2((int)size.X / 2, (int)size.Y / 2));
        var target = new {
            netId = (int)Get(slime, "netID"), type = (int)Get(slime, "type"),
            width = (int)size.X, height = (int)size.Y,
            position = Vec((Vector2)Get(slime, "position")), damage = (int)Get(slime, "damage")
        };
        FillArray("projectile", projectileType);
        var rng = New(randomType, seed);
        MainField("rand", rng);
        var update = npcType.GetMethod("UpdateNPC", Members);
        var timeline = new List<object>();
        bool entered = false;
        int fired = 0;
        for (int frame = 1; frame <= 200; ++frame)
        {
            if (removeTarget && entered) Set(slime, "active", false);
            var targetActive = (bool)Get(slime, "active");
            var before = Npc(guide);
            var rngBefore = Rng(rng);
            samples = new List<int>();
            rolls = new List<object>();
            shots = new List<object>();
            observedGuide = guide;
            observedRng = rng;
            aiBefore = aiAfter = attempt = exit = null;
            update.Invoke(guide, new object[] { 1 });
            observedGuide = observedRng = null;
            if (aiBefore == null || aiAfter == null) throw new InvalidDataException("Guide missed its town AI");
            var after = Npc(guide);
            var firstArrows = shots.Count == 0 ? new object[0]
                : ((Array)MainField("projectile")).Cast<object>().Where(p => (bool)Get(p, "active")).Select(Arrow).ToArray();
            timeline.Add(new {
                frame, before, aiBefore, aiAfter, after, attempt, exit, rngBefore, rngAfter = Rng(rng),
                samples, rolls, shots, firstArrows, targetActive
            });
            fired += shots.Count;
            var attack = ((float[])Get(guide, "ai"))[0] == 12;
            if (entered && !attack) break;
            entered |= attack;
        }
        if (!entered || fired != 1 || ((float[])Get(guide, "ai"))[0] == 12)
            throw new InvalidDataException($"{label}, seed {seed}: entered {entered}, fired {fired}");
        return new { label, seed, target, trajectory = timeline };
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Run(string[] args)
    {
        var root = AppContext.BaseDirectory;
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "Terraria.exe"));
        relogic = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "ReLogic.dll"));
        Field(Type("Terraria.Program"), "SavePath").SetValue(null, Path.Combine(root, "save"));
        main = Type("Terraria.Main");
        npcType = Type("Terraria.NPC");
        projectileType = Type("Terraria.Projectile");
        randomType = Type("Terraria.Utilities.UnifiedRandom");
        MainField("rand", New(randomType, 1212));
        main.GetMethod("Initialize_TileAndNPCData1", Members).Invoke(null, null);
        World();
        Texture(args[1]);
        var sets = Type("Terraria.ID.NPCID+Sets");
        int NpcSet(string name) => ((int[])Field(sets, name).GetValue(null))[22];
        var config = new {
            attackTime = NpcSet("AttackTime"), attackType = NpcSet("AttackType"),
            attackChance = NpcSet("AttackAverageChance"), attackFrames = NpcSet("AttackFrameCount"),
            dangerDetectRange = NpcSet("DangerDetectRange")
        };
        int seed = args.Length > 2 ? int.Parse(args[2]) : 42;
        var green = Range("green-right", seed, -3, 64, 12, false);
        var blue = Range("blue-left-raised", seed, 1, -64, -20, false);
        var lost = Range("lost-before-release", seed, -3, 64, 12, true);
        var tiles = (Array)MainField("tile");
        var activate = Type("Terraria.Tile").GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        for (int y = 146; y < 150; ++y) activate.Invoke(tiles.GetValue(136, y), new object[] { true });
        var scenarios = new[] {
            green, blue, lost, Range("cornered-right", seed, -3, 64, 12, false)
        };
        File.WriteAllText(args[0], JsonSerializer.Serialize(new { config, scenarios }));
    }
}
