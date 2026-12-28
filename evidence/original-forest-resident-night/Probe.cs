using System;
using System.Collections;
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
    const BindingFlags Members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static Assembly game, relogic;
    static Type main, npc, random, tileType;
    static object localPlayer, observedNpc, observedRng, aiBefore, aiAfter;
    static List<int> samples;
    static List<object> rolls, events;
    static readonly Vector2 GuideHome = new Vector2(2191, 2360);

    static Type Type(string name) => game.GetType(name, true);
    static FieldInfo Field(Type t, string name)
    {
        for (; t != null; t = t.BaseType)
        {
            var f = t.GetField(name, Members | BindingFlags.DeclaredOnly);
            if (f != null) return f;
        }
        throw new MissingFieldException(name);
    }
    static object Get(object owner, string field) => Field(owner.GetType(), field).GetValue(owner);
    static void Set(object owner, string field, object value) => Field(owner.GetType(), field).SetValue(owner, value);
    static void Set(Type owner, string field, object value) => Field(owner, field).SetValue(null, value);
    static object Get(Type owner, string field) => Field(owner, field).GetValue(null);
    static object New(Type kind, params object[] args) =>
        Activator.CreateInstance(kind, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic, null, args, null);
    static object Call(Type type, object owner, string name, params object[] args)
    {
        try { return type.InvokeMember(name, Members | BindingFlags.InvokeMethod, null, owner, args); }
        catch (TargetInvocationException error) when (error.InnerException != null)
        {
            System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(error.InnerException).Throw();
            throw;
        }
    }

    static uint U(float x) => BitConverter.SingleToUInt32Bits(x);
    static ulong U(double x) => BitConverter.DoubleToUInt64Bits(x);
    static uint[] Vec(Vector2 v) => new[] { U(v.X), U(v.Y) };
    static uint[] Vec(object v) => Vec((Vector2)v);
    static object Rng(object r) => new { index = Convert.ToUInt32(Get(r, "inext")), table = ((int[])Get(r, "SeedArray")).ToArray() };
    static Array Npcs => (Array)Get(main, "npc");

    public static void Sample(int value, object r)
    {
        if (ReferenceEquals(r, observedRng)) samples.Add(value);
    }
    public static void Range(int value, object r, int lower, int upper)
    {
        if (ReferenceEquals(r, observedRng)) rolls.Add(new { lower, upper, value, atSample = samples.Count });
    }
    public static void Roll(int value, object r, int upper) => Range(value, r, 0, upper);
    public static void Before(object n)
    {
        if (ReferenceEquals(n, observedNpc)) aiBefore = State(n);
    }
    public static void After(object n)
    {
        if (ReferenceEquals(n, observedNpc)) aiAfter = State(n);
    }
    public static void Rest(object n, int x, int y, ref int hx, ref int hy)
    {
        if (ReferenceEquals(n, observedNpc)) events.Add(new { kind = "rest", x, y, hx, hy });
    }
    public static void Teleport(object n, int x, int y)
    {
        if (ReferenceEquals(n, observedNpc)) events.Add(new { kind = "teleport", x, y, atSamples = samples.Count });
    }
    public static void Sit(object n, int x, int y)
    {
        if (ReferenceEquals(n, observedNpc)) events.Add(new { kind = "trySit", x, y, atSamples = samples.Count });
    }
    public static void Sat(object n, int x, int y)
    {
        if (ReferenceEquals(n, observedNpc)) events.Add(new { kind = "sitResult", x, y,
            atSamples = samples.Count, ai = ((float[])Get(n, "ai")).Select(U).ToArray() });
    }

    static object State(object n)
    {
        var frame = (Rectangle)Get(n, "frame");
        return new {
            type = (int)Get(n, "type"), active = (bool)Get(n, "active"),
            position = Vec(Get(n, "position")), velocity = Vec(Get(n, "velocity")),
            oldPosition = Vec(Get(n, "oldPosition")), oldVelocity = Vec(Get(n, "oldVelocity")),
            direction = (int)Get(n, "direction"), directionY = (int)Get(n, "directionY"),
            spriteDirection = (int)Get(n, "spriteDirection"), target = (int)Get(n, "target"),
            frame = new[] { frame.X, frame.Y, frame.Width, frame.Height },
            frameCounter = U((double)Get(n, "frameCounter")),
            ai = ((float[])Get(n, "ai")).Select(U).ToArray(),
            local = ((float[])Get(n, "localAI")).Select(U).ToArray(),
            home = new[] { (int)Get(n, "homeTileX"), (int)Get(n, "homeTileY") },
            homeless = (bool)Get(n, "homeless"), collideX = (bool)Get(n, "collideX"),
            collideY = (bool)Get(n, "collideY"), stairFall = (bool)Get(n, "stairFall"),
            gfxOffY = U((float)Get(n, "gfxOffY")), stepSpeed = U((float)Get(n, "stepSpeed")),
            life = (int)Get(n, "life"), wet = (bool)Get(n, "wet"), netUpdate = (bool)Get(n, "netUpdate")
        };
    }

    static void Fill(string field, Type kind)
    {
        var array = (Array)Get(main, field);
        for (int i = 0; i < array.Length; ++i) array.SetValue(New(kind), i);
    }

    static void Textures()
    {
        var entries = (Array)Get(Type("Terraria.GameContent.TextureAssets"), "Npc");
        foreach (var (id, w, h) in new[] { (22, 40, 1456), (37, 40, 1176) })
        {
            var tex = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
            GC.SuppressFinalize(tex);
            Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(tex, w);
            Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(tex, h);
            var asset = New(entries.GetType().GetElementType(), "Images/NPC_" + id);
            asset.GetType().GetProperty("Value", Members).SetValue(asset, tex);
            var state = asset.GetType().GetProperty("State", Members);
            state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
            entries.SetValue(asset, id);
        }
    }

    static object PlaceNpc(int type, int slot, Vector2 position, int homeX, int homeY, bool homeless)
    {
        var n = New(npc);
        Call(npc, n, "SetDefaults", type, New(Type("Terraria.NPCSpawnParams")));
        Set(n, "whoAmI", slot);
        Set(n, "position", position);
        Set(n, "homeTileX", homeX);
        Set(n, "homeTileY", homeY);
        Set(n, "homeless", homeless);
        Set(n, "direction", 1);
        Set(n, "frame", new Rectangle(0, 0, 40, 56));
        Npcs.SetValue(n, slot);
        return n;
    }

    sealed record Fixture(string Label, int Type, int Seed, int X, int HomeX = 137, int HomeY = 150,
        bool Homeless = true, int PlayerX = 2500, int ChairX = -1, int ChairFrameX = 0, int ChairFrameY = 0,
        int DungeonX = 137, int DungeonY = 150, bool Brick = false, int Activity = 0, float Timer = 0,
        float Vx = 0, float TurnTimer = 0, bool OccupiedChair = false, int RemoveChairAt = 0);

    static void MakeWorld(Fixture fixture)
    {
        const int width = 420, height = 290, floor = 150;
        Set(main, "maxTilesX", width);
        Set(main, "maxTilesY", height);
        Set(main, "rightWorld", (float)(width * 16));
        Set(main, "bottomWorld", (float)(height * 16));
        Set(main, "worldSurface", (double)floor);
        Set(main, "rockLayer", 240d);
        Set(main, "dungeonX", fixture.DungeonX);
        Set(main, "dungeonY", fixture.DungeonY);
        Set(main, "netMode", 0);
        Set(main, "dedServ", false);
        Set(main, "ignoreErrors", false);
        Set(main, "myPlayer", 0);
        Set(main, "screenPosition", new Vector2(1750, 1820));
        Set(main, "screenWidth", 1120);
        Set(main, "screenHeight", 704);
        Set(main, "eclipse", false);
        Set(main, "raining", false);
        Set(main, "slimeRain", false);
        Set(npc, "downedBoss3", false);
        ((bool[])Get(main, "tileSolid"))[0] = true;
        ((bool[])Get(main, "tileSolid"))[41] = true;
        ((bool[])Get(main, "tileDungeon"))[41] = true;
        var tiles = Array.CreateInstance(tileType, width, height);
        var activate = tileType.GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        for (int x = 0; x < width; ++x)
        for (int y = 0; y < height; ++y)
        {
            var tile = New(tileType);
            if (y >= floor)
            {
                activate.Invoke(tile, new object[] { true });
                if (fixture.Brick && Math.Abs(x - fixture.X / 16) <= 4)
                    Set(tile, "type", (ushort)41);
            }
            if (x == fixture.ChairX && (y == 148 || y == 149))
            {
                activate.Invoke(tile, new object[] { true });
                Set(tile, "type", (ushort)15);
                Set(tile, "frameX", (short)fixture.ChairFrameX);
                Set(tile, "frameY", (short)(fixture.ChairFrameY + (y - 148) * 18));
            }
            tiles.SetValue(tile, x, y);
        }
        Set(main, "tile", tiles);
        Fill("npc", npc);
        Fill("dust", Type("Terraria.Dust"));
        Fill("gore", Type("Terraria.Gore"));
        Set(localPlayer, "position", new Vector2(fixture.PlayerX, 2358));
    }

    static object RunFixture(Fixture f, (bool day, double start, int length)[] clock)
    {
        MakeWorld(f);
        var baseRng = New(random, f.Seed + 1);
        var stream = New(random, f.Seed);
        var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        streams["UpdateNPCs"] = stream;
        Set(main, "_rngs", streams);
        Set(main, "rand", baseRng);
        var actor = PlaceNpc(f.Type, 0, new Vector2(f.X, GuideHome.Y), f.HomeX, f.HomeY, f.Homeless);
        Set(actor, "velocity", new Vector2(f.Vx, 0));
        var ai = (float[])Get(actor, "ai");
        ai[0] = f.Activity;
        ai[1] = f.Timer;
        ((float[])Get(actor, "localAI"))[3] = f.TurnTimer;
        if (f.OccupiedChair)
        {
            var occupant = PlaceNpc(f.Type == 22 ? 37 : 22, 3,
                new Vector2(f.ChairX * 16 + 8 - 9, GuideHome.Y), f.ChairX, 150, false);
            ((float[])Get(occupant, "ai"))[0] = 5;
        }
        var trajectory = new List<object>();
        foreach (var (day, start, length) in clock)
        for (int offset = 0; offset < length; ++offset)
        {
            var time = start + offset;
            if (f.RemoveChairAt == trajectory.Count + 1)
            {
                var tiles = (Array)Get(main, "tile");
                for (int row = 148; row <= 149; ++row)
                    tiles.SetValue(New(tileType), f.ChairX, row);
            }
            Set(main, "dayTime", day);
            Set(main, "time", time);
            var before = State(actor);
            var rngBefore = Rng(stream);
            observedNpc = actor;
            observedRng = stream;
            aiBefore = aiAfter = null;
            events = new List<object>();
            samples = new List<int>();
            rolls = new List<object>();
            try
            {
                var sitting = Get(main, "sittingManager");
                Call(sitting.GetType(), sitting, "ClearNPCAnchors");
                using ((IDisposable)Call(main, null, "SwapRandom", "UpdateNPCs"))
                    Call(npc, actor, "UpdateNPC", 0);
            }
            catch (Exception error)
            {
                throw new InvalidDataException($"{f.Label}: town update {trajectory.Count + 1} at {time}, day={day}", error);
            }
            observedNpc = observedRng = null;
            if (aiBefore == null || aiAfter == null) throw new InvalidDataException(f.Label + " missed town AI");
            if (!ReferenceEquals(Get(main, "rand"), baseRng)) throw new InvalidDataException("NPC phase random did not restore");
            trajectory.Add(new { day, time, before, aiBefore, aiAfter, after = State(actor),
                rngBefore, rngAfter = Rng(stream), samples, rolls, events });
        }
        return new { fixture = f, trajectory };
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string[] args)
    {
        Set(Type("Terraria.Program"), "SavePath", Path.Combine(AppContext.BaseDirectory, "save"));
        main = Type("Terraria.Main");
        npc = Type("Terraria.NPC");
        random = Type("Terraria.Utilities.UnifiedRandom");
        tileType = Type("Terraria.Tile");
        Set(main, "rand", New(random, 103));
        Call(main, null, "Initialize_TileAndNPCData1");
        Fill("player", Type("Terraria.Player"));
        Fill("projectile", Type("Terraria.Projectile"));
        Fill("item", Type("Terraria.WorldItem"));
        localPlayer = ((Array)Get(main, "player")).GetValue(0);
        Set(localPlayer, "active", true);
        Set(localPlayer, "whoAmI", 0);
        Set(localPlayer, "statLife", 100);
        Textures();
        foreach (var helper in new[] { "sittingManager", "sleepingManager" })
            Set(main, helper, New(Field(main, helper).FieldType));
        var transitions = new[] { (true, 53996d, 4), (false, 0d, 180), (false, 16200d, 12),
            (false, 32396d, 4), (true, 0d, 36) };
        var shortTransitions = new[] { (true, 53998d, 2), (false, 0d, 12),
            (false, 16200d, 12), (false, 32397d, 3), (true, 0d, 12) };
        var onlyNight = new[] { (false, 16400d, 30) };
        var cases = new [] {
            RunFixture(new Fixture("guide-homeless-at-home", 22, 42, 2191, Timer: 45), transitions),
            RunFixture(new Fixture("guide-homeless-away", 22, 43, 2110, Timer: 80), transitions),
            RunFixture(new Fixture("old-dungeon-at-home", 37, 42, 2191, HomeX: 136, HomeY: 148, Timer: 45), transitions),
            RunFixture(new Fixture("old-dungeon-walk-back", 37, 42, 2242, Homeless: false, Timer: 120,
                Activity: 1, Vx: 0.5f, TurnTimer: 20), transitions),
            RunFixture(new Fixture("old-offscreen-dungeon-floor", 37, 44, 2290, Homeless: false, PlayerX: 4900,
                Brick: true, Timer: 64), shortTransitions),
            RunFixture(new Fixture("old-offscreen-night", 37, 45, 2290, Homeless: false, PlayerX: 4900,
                Timer: 64), shortTransitions),
            RunFixture(new Fixture("guide-homeless-offscreen", 22, 46, 2290, PlayerX: 4900,
                Timer: 64), shortTransitions),
            RunFixture(new Fixture("guide-chair-close", 22, 31, 2191, Homeless: false,
                ChairX: 137, ChairFrameX: 18, Timer: 64), shortTransitions),
            RunFixture(new Fixture("guide-homeless-chair", 22, 31, 2191,
                ChairX: 137, ChairFrameX: 18, Timer: 64), shortTransitions),
            RunFixture(new Fixture("guide-chair-offscreen", 22, 32, 2300, Homeless: false, PlayerX: 4900,
                ChairX: 138, ChairFrameX: 0, Timer: 64), shortTransitions),
            RunFixture(new Fixture("old-toilet", 37, 33, 2191, Homeless: false,
                ChairX: 137, ChairFrameY: 1080, Timer: 64), shortTransitions),
            RunFixture(new Fixture("guide-chair-removal", 22, 35, 2191, Homeless: false,
                ChairX: 137, Timer: 64, RemoveChairAt: 15), shortTransitions),
            RunFixture(new Fixture("guide-chair-timer", 22, 36, 2189, Homeless: false,
                ChairX: 137, Activity: 5, Timer: 1), onlyNight),
            RunFixture(new Fixture("old-source-visible", 37, 37, 2290, Homeless: false,
                PlayerX: 3310, Timer: 64), onlyNight),
            RunFixture(new Fixture("old-destination-visible", 37, 38, 2290, Homeless: false,
                PlayerX: 1200, Timer: 64), onlyNight),
            RunFixture(new Fixture("guide-unassigned-home", 22, 39, 2191, HomeX: -1, HomeY: -1,
                Timer: 64), onlyNight),
            RunFixture(new Fixture("guide-occupied-chair", 22, 34, 2191, Homeless: false,
                ChairX: 137, Timer: 64, OccupiedChair: true), onlyNight),
        };
        var config = new { sWidth = (int)Call(npc, null, "get_sWidth"), sHeight = (int)Call(npc, null, "get_sHeight"),
            safeX = (int)Get(npc, "safeRangeX"), safeY = (int)Get(npc, "safeRangeY"),
            sitterTiles = ((bool[])Get(Type("Terraria.ID.TileID+Sets"), "CanBeSatOnForNPCs"))
                .Select((enabled, id) => (enabled, id)).Where(pair => pair.enabled).Select(pair => pair.id).ToArray() };
        using var file = new FileStream(args[0], FileMode.CreateNew);
        JsonSerializer.Serialize(file, new { desktopSha256 = args[1], config, cases });
    }

    public static void Main(string[] args)
    {
        var dir = AppContext.BaseDirectory;
        AssemblyLoadContext.Default.Resolving += (context, asm) =>
        {
            var path = Path.Combine(dir, asm.Name + ".dll");
            return File.Exists(path) ? context.LoadFromAssemblyPath(path) : null;
        };
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir, "Terraria.exe"));
        relogic = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir, "ReLogic.dll"));
        Run(args);
    }
}
