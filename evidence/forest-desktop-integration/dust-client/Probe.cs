using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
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
    private static List<object> effects, spriteDraws;
    private static List<string> sampleSites;
    private static object mainInstance, observedArrow;
    private static MethodInfo updateProjectiles, swapRandom, drawArrow;
    private static bool recordingProjectiles, captureDraws;

    private static string Caller() => new StackTrace().GetFrames()
        .Select(frame => frame.GetMethod()).Where(method => method.DeclaringType?.Assembly == game)
        .Take(7).Select(method => method.DeclaringType.Name + "." + method.Name)
        .Aggregate("", (chain, method) => chain.Length == 0 ? method : chain + " → " + method);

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
        if (!ReferenceEquals(rng, observedRng)) return;
        samples.Add(value);
        if (recordingProjectiles) sampleSites.Add(Caller());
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

    public static void RecordStrike(object npc, int value, float knockback, int direction, bool critical, bool noEffect, int from)
    {
        if (recordingProjectiles)
            effects.Add(new { kind = "strike", atSamples = samples.Count, slot = (int)Get(npc, "whoAmI"),
                value, knockback = Bits(knockback), direction, critical, noEffect, from });
    }

    public static void RecordKill(object arrow)
    {
        if (recordingProjectiles && ReferenceEquals(arrow, observedArrow) && (bool)Get(arrow, "active"))
            effects.Add(new { kind = "kill", atSamples = samples.Count, before = Arrow(arrow), caller = Caller() });
    }

    public static void RecordDust(Vector2 position, int width, int height, int type, float speedX, float speedY,
        int alpha, Color color, float scale)
    {
        if (recordingProjectiles)
            effects.Add(new { kind = "dust", atSamples = samples.Count, type, position = Vec(position), width, height,
                speed = Vec(new Vector2(speedX, speedY)), alpha, scale = Bits(scale), caller = Caller() });
    }

    public static void CaptureDraw(SpriteBatch batch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, Vector2 scale, SpriteEffects effects, float depth)
    {
        if (spriteDraws == null) return;
        var rect = source.GetValueOrDefault(new Rectangle(0, 0, texture.Width, texture.Height));
        spriteDraws.Add(new { position = Vec(position), rotation = Bits(rotation), origin = Vec(origin),
            source = new[] { rect.X, rect.Y, rect.Width, rect.Height }, rgba = new int[] { color.R, color.G, color.B, color.A },
            scale = Vec(scale), effects = (int)effects, depth = Bits(depth) });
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
        active = (bool)Get(p, "active"), slot = (int)Get(p, "whoAmI"),
        position = Vec((Vector2)Get(p, "position")), velocity = Vec((Vector2)Get(p, "velocity")),
        oldPosition = Vec((Vector2)Get(p, "oldPosition")), direction = (int)Get(p, "direction"),
        oldDirection = (int)Get(p, "oldDirection"), spriteDirection = (int)Get(p, "spriteDirection"),
        rotation = Bits((float)Get(p, "rotation")), frame = (int)Get(p, "frame"),
        frameCounter = (int)Get(p, "frameCounter"), alpha = (int)Get(p, "alpha"),
        width = (int)Get(p, "width"), height = (int)Get(p, "height"), type = (int)Get(p, "type"),
        damage = (int)Get(p, "damage"), knockback = Bits((float)Get(p, "knockBack")), owner = (int)Get(p, "owner"),
        ai = ((float[])Get(p, "ai")).Select(Bits).ToArray(), friendly = (bool)Get(p, "friendly"),
        hostile = (bool)Get(p, "hostile"), npcProj = (bool)Get(p, "npcProj"), noDropItem = (bool)Get(p, "noDropItem"),
        timeLeft = (int)Get(p, "timeLeft"), penetrate = (int)Get(p, "penetrate"),
        tileCollide = (bool)Get(p, "tileCollide"), aiStyle = (int)Get(p, "aiStyle"),
        correctSlopeCollision = (bool)Get(p, "correctSlopeCollision"), ignoreWater = (bool)Get(p, "ignoreWater"),
        local = ((float[])Get(p, "localAI")).Select(Bits).ToArray()
    };

    private static object Slime(object n) => new {
        active = (bool)Get(n, "active"), position = Vec((Vector2)Get(n, "position")), velocity = Vec((Vector2)Get(n, "velocity")),
        life = (int)Get(n, "life"), lifeMax = (int)Get(n, "lifeMax"), defense = (int)Get(n, "defense"),
        knockbackResist = Bits((float)Get(n, "knockBackResist")), immune = ((int[])Get(n, "immune"))[0],
        justHit = (bool)Get(n, "justHit")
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
        MainField("ignoreErrors", false);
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
        FillArray("dust", Type("Terraria.Dust"));
        FillArray("combatText", Type("Terraria.CombatText"));
        FillArray("item", Type("Terraria.WorldItem"));
        FillArray("player", Type("Terraria.Player"));
        var localPlayer = ((Array)MainField("player")).GetValue(0);
        Set(localPlayer, "position", new Vector2(2840, 2358));
        Set(localPlayer, "active", true);
        MainField("screenPosition", new Vector2(1750, 1820));
        MainField("screenWidth", 1120);
        MainField("screenHeight", 704);
    }

    private static object Projectiles(object rng, object target, object arrow, bool draw)
    {
        observedArrow = arrow;
        effects = new List<object>();
        observedRng = rng;
        recordingProjectiles = true;
        samples = new List<int>();
        rolls = new List<object>();
        sampleSites = new List<string>();
        shots = new List<object>();
        var before = Arrow(arrow);
        var targetBefore = Slime(target);
        var rngBefore = Rng(rng);
        using ((IDisposable)swapRandom.Invoke(null, new object[] { "UpdateProjectiles" }))
            updateProjectiles.Invoke(mainInstance, null);
        recordingProjectiles = false;
        observedRng = observedArrow = null;
        var after = Arrow(arrow);
        var targetAfter = Slime(target);
        var rngAfter = Rng(rng);
        var phaseDraws = new List<object>();
        if (draw && (bool)Get(arrow, "active"))
        {
            spriteDraws = phaseDraws;
            drawArrow.Invoke(mainInstance, new[] { arrow, null });
            spriteDraws = null;
        }
        var particles = ((Array)MainField("dust")).Cast<object>().Take(6000)
            .Select((dust, slot) => (dust, slot)).Where(entry => (bool)Get(entry.dust, "active"))
            .Select(entry =>
            {
                var (dust, slot) = entry;
                var frame = (Rectangle)Get(dust, "frame");
                return new { slot, position = Vec((Vector2)Get(dust, "position")),
                    velocity = Vec((Vector2)Get(dust, "velocity")),
                    source = new[] { frame.X, frame.Y, frame.Width, frame.Height },
                    scale = Bits((float)Get(dust, "scale")) };
            }).ToArray();
        int liveDust = particles.Length;
        var itemType = Type("Terraria.WorldItem");
        object ItemProperty(object item, string name) => itemType.GetProperty(name, Members).GetValue(item);
        var spawnedItems = ((Array)MainField("item")).Cast<object>()
            .Where(item => (bool)ItemProperty(item, "active"))
            .Select(item => new { type = (int)ItemProperty(item, "type"), stack = (int)ItemProperty(item, "stack") }).ToArray();
        return new { before, after, targetBefore, targetAfter, rngBefore, rngAfter, samples, rolls, sampleSites,
            effects, draws = phaseDraws, liveDust, particles, spawnedItems };
    }

    private static void Textures(string dimensions)
    {
        var assetType = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(typeof(Texture2D));
        foreach (var line in File.ReadLines(dimensions))
        {
            var parts = line.Split(' ');
            var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
            GC.SuppressFinalize(texture);
            Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(texture, int.Parse(parts[1]));
            Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(texture, int.Parse(parts[2]));
            var asset = New(assetType, "Images/" + parts[0]);
            assetType.GetProperty("Value", Members).SetValue(asset, texture);
            var state = assetType.GetProperty("State", Members);
            state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
            var field = parts[0] == "NPC_22" ? "Npc" : "Projectile";
            var assets = (Array)Field(Type("Terraria.GameContent.TextureAssets"), field).GetValue(null);
            assets.SetValue(asset, parts[0] == "NPC_22" ? 22 : 1);
        }
        var batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        MainField("spriteBatch", batch);
    }

    private static void CombatFont()
    {
        var fontType = relogic.GetType("ReLogic.Graphics.DynamicSpriteFont", true);
        var font = New(fontType, 0f, 14, '0');
        var glyphType = Field(fontType, "_defaultCharacterData").FieldType;
        Set(font, "_defaultCharacterData", RuntimeHelpers.GetUninitializedObject(glyphType));
        Set(font, "_spriteCharacters", Array.CreateInstance(glyphType, 0));
        var entries = (Array)Field(Type("Terraria.GameContent.FontAssets"), "CombatText").GetValue(null);
        var assetType = entries.GetType().GetElementType();
        var asset = New(assetType, "FixtureCombatText");
        assetType.GetProperty("Value", Members).SetValue(asset, font);
        for (int index = 0; index < entries.Length; ++index) entries.SetValue(asset, index);
    }

    private static void Tiles(int x, int top, int bottom, bool enabled)
    {
        var tiles = (Array)MainField("tile");
        var activate = Type("Terraria.Tile").GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        for (int y = top; y < bottom; ++y) activate.Invoke(tiles.GetValue(x, y), new object[] { enabled });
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

    private static object Range(string label, int seed, int kind, float dx, float dy, bool removeTarget,
        bool withWall = false, bool immuneTarget = false, bool expires = false, bool lethal = false, int shotSeed = 42)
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
        FillArray("dust", Type("Terraria.Dust"));
        FillArray("combatText", Type("Terraria.CombatText"));
        FillArray("item", Type("Terraria.WorldItem"));
        var rng = New(randomType, seed);
        var projectileRng = New(randomType, shotSeed);
        var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        streams.Add("UpdateProjectiles", projectileRng);
        MainField("_rngs", streams);
        MainField("rand", rng);
        var update = npcType.GetMethod("UpdateNPC", Members);
        var timeline = new List<object>();
        bool entered = false;
        int fired = 0;
        object arrow = null;
        var projectileTimeline = new List<object>();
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
            if (shots.Count != 0)
            {
                arrow = ((Array)MainField("projectile")).Cast<object>().Single(p => (bool)Get(p, "active"));
                if (withWall) Tiles(139, 145, 150, true);
                if (immuneTarget) ((int[])Get(slime, "immune"))[0] = 7;
                if (expires) Set(arrow, "timeLeft", 1);
                if (lethal) Set(slime, "life", 1);
            }
            if (arrow != null && (bool)Get(arrow, "active"))
            {
                var projectile = Projectiles(projectileRng, slime, arrow, draw: captureDraws);
                projectileTimeline.Add(new { frame, projectile });
                if (!ReferenceEquals(MainField("rand"), rng)) throw new Exception("NPC stream was not restored");
            }
            var attack = ((float[])Get(guide, "ai"))[0] == 12;
            if (entered && !attack && (arrow == null || !(bool)Get(arrow, "active"))) break;
            entered |= attack;
        }
        if (!entered || fired != 1 || ((float[])Get(guide, "ai"))[0] == 12 ||
            arrow == null || (bool)Get(arrow, "active"))
            throw new InvalidDataException($"{label}, seed {seed}: entered {entered}, fired {fired}");
        if (withWall) Tiles(139, 145, 150, false);
        return new { label, seed, shotSeed, target, trajectory = timeline, projectiles = projectileTimeline };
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
        mainInstance = RuntimeHelpers.GetUninitializedObject(main);
        GC.SuppressFinalize(mainInstance);
        MainField("instance", mainInstance);
        foreach (var helper in new[] { "SpelunkerProjectileHelper", "ChumBucketProjectileHelper" })
        {
            var field = Field(main, helper);
            field.SetValue(mainInstance, New(field.FieldType));
        }
        updateProjectiles = main.GetMethod("UpdateWorld_Projectiles", Members);
        swapRandom = main.GetMethod("SwapRandom", Members);
        drawArrow = main.GetMethod("DrawProjDirect", Members);
        MainField("rand", New(randomType, 1212));
        main.GetMethod("Initialize_TileAndNPCData1", Members).Invoke(null, null);
        World();
        var viewType = Type("Terraria.Graphics.SpriteViewMatrix");
        var view = New(viewType, new object[] { null });
        viewType.GetMethod("SetViewportOverride", Members).Invoke(view, new object[] { new Viewport(0, 0, 1120, 704) });
        MainField("GameViewMatrix", view);
        var lighting = Type("Terraria.Lighting");
        var lightEngine = Field(lighting, "NewEngine").GetValue(null);
        lightEngine.GetType().GetMethod("Rebuild", Members).Invoke(lightEngine, null);
        Field(lighting, "_activeEngine").SetValue(null, lightEngine);
        Textures(args[1]);
        CombatFont();
        var dropDatabase = New(Type("Terraria.GameContent.ItemDropRules.ItemDropDatabase"));
        dropDatabase.GetType().GetMethod("Populate", Members).Invoke(dropDatabase, null);
        MainField("ItemDropSolver", New(Type("Terraria.GameContent.ItemDropRules.ItemDropResolver"), dropDatabase));
        var sets = Type("Terraria.ID.NPCID+Sets");
        int NpcSet(string name) => ((int[])Field(sets, name).GetValue(null))[22];
        var config = new {
            attackTime = NpcSet("AttackTime"), attackType = NpcSet("AttackType"),
            attackChance = NpcSet("AttackAverageChance"), attackFrames = NpcSet("AttackFrameCount"),
            dangerDetectRange = NpcSet("DangerDetectRange")
        };
        captureDraws = !args.Contains("--physics-only");
        int seed = args.Length > 2 && int.TryParse(args[2], out int requestedSeed) ? requestedSeed : 42;
        var dustType = Type("Terraria.Dust");
        var spawn = dustType.GetMethod("NewDust", Members, null, new[] { typeof(Vector2), typeof(int), typeof(int),
            typeof(int), typeof(float), typeof(float), typeof(int), typeof(Color), typeof(float) }, null);
        var update = dustType.GetMethod("UpdateDust", Members);
        MainField("maxDustToDraw", 6000);
        var rng = New(randomType, 42);
        MainField("rand", rng);
        foreach (var kind in new[] { 4, 7, 4, 7 })
        {
            var pos = kind == 4 ? new Vector2(2200, 2340) : new Vector2(2220, 2380);
            spawn.Invoke(null, new object[] { pos, 10, 10, kind, 1f, -1f,
                kind == 4 ? 175 : 0, Color.Transparent, 1f });
        }
        var dusts = (Array)MainField("dust");
        var frames = new List<object>();
        for (int i = 0; i <= 100; ++i)
        {
            var record = dusts.Cast<object>().Take(4).Select((p, slot) => new {
                active = (bool)Get(p, "active"), type = (int)Get(p, "type"), slot,
                position = Vec((Vector2)Get(p, "position")), velocity = Vec((Vector2)Get(p, "velocity")),
                scale = Bits((float)Get(p, "scale")), rotation = Bits((float)Get(p, "rotation")),
                noGravity = (bool)Get(p, "noGravity"), alpha = (int)Get(p, "alpha")
            }).ToArray();
            frames.Add(new { frame = i, rng = Rng(rng), dust = record });
            update.Invoke(null, null);
        }
        File.WriteAllText(args[0], JsonSerializer.Serialize(frames));
    }
}
