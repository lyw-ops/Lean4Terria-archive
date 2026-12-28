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
    private const BindingFlags Fields = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
    private static Assembly game;
    private static Assembly relogic;
    private static Type main, playerType, ambientType, managerType, skyEntityType, fastType;
    private static Dictionary<Texture2D, string> atlasNames = new();
    private static List<object> draws = new();
    private record BirdTick(float Wind, bool Day, float Cloud, bool Eclipse, int DayRate);
    private record BirdRequest(int Seed, Vector2 Player, double Surface, BirdTick[] Ticks);
    private static BirdRequest birdRequest;

    public static void Main(string[] args)
    {
        string root = AppContext.BaseDirectory;
        AssemblyLoadContext.Default.Resolving += (ctx, name) =>
        {
            foreach (var suffix in new[] { ".dll", ".exe" })
            {
                var path = Path.Combine(root, name.Name + suffix);
                if (File.Exists(path)) return ctx.LoadFromAssemblyPath(path);
            }
            return null;
        };
        Run(args);
    }

    private static Type G(string name) => game.GetType(name, true);
    private static FieldInfo Field(Type type, string name)
    {
        while (type != null)
        {
            var f = type.GetField(name, Fields | BindingFlags.DeclaredOnly);
            if (f != null) return f;
            type = type.BaseType;
        }
        throw new MissingFieldException(name);
    }
    private static void Set(object owner, string name, object value) =>
        Field(owner.GetType(), name).SetValue(owner, value);
    private static object Get(object owner, string name) => Field(owner.GetType(), name).GetValue(owner);
    private static object GetMain(string name) => Field(main, name).GetValue(null);
    private static void SetMain(string name, object value) => Field(main, name).SetValue(null, value);
    private static object New(Type type, params object[] args) =>
        Activator.CreateInstance(type, Fields, null, args, null);
    private static MethodInfo Method(Type type, string name, params Type[] parameters) =>
        type.GetMethod(name, Fields, null, parameters, null) ?? throw new MissingMethodException(type.FullName, name);
    private static object Call(object owner, string name, Type[] types, params object[] args) =>
        Method(owner.GetType(), name, types).Invoke(owner, args);
    private static uint Bits(float x) => BitConverter.SingleToUInt32Bits(x);
    private static uint[] Vec(Vector2 x) => new[] { Bits(x.X), Bits(x.Y) };
    private static int[] Rect(Rectangle value) => new[] { value.X, value.Y, value.Width, value.Height };

    public static void CaptureDraw(SpriteBatch batch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, float scale, SpriteEffects effects, float depth)
    {
        draws.Add(new {
            texture = atlasNames[texture], position = Vec(position), source = Rect(source.Value),
            rgba = new int[] { color.R, color.G, color.B, color.A },
            rotation = Bits(rotation), origin = Vec(origin), scale = Bits(scale), effects = (int)effects, depth = Bits(depth)
        });
    }

    private static void InstallAssets(string atlasFile)
    {
        var repositoryType = relogic.GetType("ReLogic.Content.AssetRepository", true);
        var assetType = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(typeof(Texture2D));
        var repository = RuntimeHelpers.GetUninitializedObject(repositoryType);
        var assets = (IDictionary)Activator.CreateInstance(Field(repositoryType, "_assets").FieldType);
        Set(repository, "_requestLock", new object());
        Set(repository, "_assets", assets);
        var nameKey = relogic.GetType("ReLogic.Content.AssetPathHelper", true);
        foreach (var line in File.ReadAllLines(atlasFile))
        {
            var value = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
            string name = "Images/" + value[0];
            var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
            GC.SuppressFinalize(texture);
            Set(texture, "<Width>k__BackingField", int.Parse(value[1]));
            Set(texture, "<Height>k__BackingField", int.Parse(value[2]));
            var asset = New(assetType, name);
            assetType.GetProperty("Value", Fields).SetValue(asset, texture);
            var state = assetType.GetProperty("State", Fields);
            state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
            var key = (string)Method(nameKey, "CleanPath", typeof(string)).Invoke(null, new object[] { name });
            assets.Add(key, asset);
            atlasNames.Add(texture, value[0].Split('/').Last());
        }
        SetMain("Assets", repository);
    }

    private static object FastRolls(int kind, int seed)
    {
        var rng = New(fastType, seed);
        object Track(string method, params int[] bounds)
        {
            var value = Call(rng, method, bounds.Select(_ => typeof(int)).ToArray(), bounds.Cast<object>().ToArray());
            return value is float f ? (object)Bits(f) : value;
        }
        var values = new List<object>();
        void Take(string method, params int[] bounds) => values.Add(Track(method, bounds));
        if (kind == 3)
        {
            Take("Next", 2);
            Take("NextFloat");
            Take("Next", 50, 81);
            Take("NextFloat");
            Take("Next", 2);
            Take("Next", 5);
            Take("Next", 20, 51);
        }
        else
        {
            Take("NextFloat");
            Take("NextFloat");
            if (kind == 8) Take("Next", 2);
            Take("Next", 60, 121);
        }
        return new { values, final = fastType.GetProperty("Seed", Fields).GetValue(rng) };
    }

    private static IEnumerable<object> Entities(object sky)
    {
        var slots = Get(sky, "_entities");
        foreach (var entry in (IEnumerable)slots) yield return Get(entry, "Value");
    }

    private static object Entity(object e)
    {
        var frame = Get(e, "Frame");
        var frameType = frame.GetType();
        var textureAsset = Get(e, "Texture");
        var texture = (Texture2D)textureAsset.GetType().GetProperty("Value", Fields).GetValue(textureAsset);
        var rect = (Rectangle)e.GetType().GetProperty("SourceRectangle", Fields).GetValue(e);
        return new {
            texture = atlasNames[texture],
            position = Vec((Vector2)Get(e, "Position")), velocity = Vec((Vector2)Get(e, "Velocity")),
            depth = Bits((float)Get(e, "Depth")), opacity = Bits((float)Get(e, "Opacity")),
            row = (byte)frameType.GetProperty("CurrentRow", Fields).GetValue(frame),
            rows = (byte)Get(frame, "RowCount"), source = Rect(rect),
            effect = (int)Convert.ChangeType(Get(e, "Effects"), typeof(int)),
            start = (int)Get(e, "TimeEntitySpawnedIn"), life = (int)Get(e, "LifeTime"),
            active = (bool)Get(e, "IsActive")
        };
    }

    private static void Ocean(float line, float alpha)
    {
        var cacheType = G("Terraria.GameContent.Ambience.AmbientSkyDrawCache");
        var cache = Field(cacheType, "Instance").GetValue(null);
        var f = Field(cacheType, "OceanLineInfo");
        var data = f.GetValue(cache);
        Set(data, "YScreenPosition", line);
        Set(data, "OceanOpacity", alpha);
        f.SetValue(cache, data);
    }

    private static void Spawn(object sky, object player, int kind, int seed) =>
        Call(sky, "Spawn", new[] { playerType, skyEntityType, typeof(int) }, player, Enum.ToObject(skyEntityType, kind), seed);

    private static BirdRequest ReadBirdRequest(string path)
    {
        using var capture = JsonDocument.Parse(File.ReadAllBytes(path));
        var frames = capture.RootElement.GetProperty("frames");
        const int packetFrame = 4913;
        for (int frame = 0; frame < packetFrame - 1; ++frame)
            if (frames[frame].GetProperty("packets").GetArrayLength() != 0)
                throw new InvalidDataException("A packet precedes the first production request");
        var first = frames[packetFrame - 1];
        var packet = first.GetProperty("packets").EnumerateArray().Single();
        int seed = packet.GetProperty("seed").GetInt32();
        if (seed != 1261703904 || packet.GetProperty("kind").GetInt32() != 0 ||
            packet.GetProperty("player").GetInt32() != 1)
            throw new InvalidDataException("The production BirdsV request changed");
        var position = first.GetProperty("player").GetProperty("position");
        float FloatBits(JsonElement value) => BitConverter.UInt32BitsToSingle(value.GetUInt32());
        var player = new Vector2(FloatBits(position[0]), FloatBits(position[1]));
        var ticks = frames.EnumerateArray().Skip(packetFrame - 1).Select(row =>
        {
            var input = row.GetProperty("inputs");
            return new BirdTick(FloatBits(row.GetProperty("windCurrent")), input.GetProperty("dayTime").GetBoolean(),
                input.GetProperty("cloudAlpha").GetSingle(), input.GetProperty("eclipse").GetBoolean(),
                input.GetProperty("dayRate").GetInt32());
        }).ToArray();
        return new BirdRequest(seed, player, first.GetProperty("inputs").GetProperty("worldSurface").GetDouble(), ticks);
    }

    private static List<object> DrawProductionBirds(object manager, SpriteBatch batch)
    {
        var signature = new[] { typeof(SpriteBatch), typeof(float) };
        Call(manager, "ResetDepthTracker", Type.EmptyTypes);
        draws = new List<object>();
        Call(manager, "DrawToDepth", signature, batch, 1f / 0.15f);
        if (draws.Count != 0) throw new Exception("BirdsV drew before far mountains");
        Call(manager, "DrawToDepth", signature, batch, 5f);
        var birdDraws = draws;
        draws = new List<object>();
        Call(manager, "DrawRemainingDepth", new[] { typeof(SpriteBatch) }, batch);
        if (draws.Count != 0) throw new Exception("BirdsV drew again in a foreground pass");
        return birdDraws;
    }

    private static object Scenario(string label, int kind, int seed, int frames, float startWind)
    {
        var manager = Field(managerType, "Instance").GetValue(null);
        Call(Get(manager, "_activeSkies"), "Clear", Type.EmptyTypes);
        var sky = New(ambientType);
        var blocker = New(ambientType);
        var skyIndex = managerType.GetProperty("Item", Fields);
        skyIndex.SetValue(manager, sky, new object[] { "Ambience" });
        skyIndex.SetValue(manager, blocker, new object[] { "MonolithMoonLord" });
        skyIndex.SetValue(manager, New(ambientType), new object[] { "MoonLord" });
        var player = RuntimeHelpers.GetUninitializedObject(playerType);
        var playerPosition = kind == 0 ? birdRequest.Player : new Vector2(33630, 4870);
        var playerCenter = playerPosition + new Vector2(10, 21);
        var screenSize = kind == 0 ? new Vector2(1120, 704) : new Vector2(1920, 1200);
        var initialCamera = playerCenter - screenSize * 0.5f;
        var surface = kind == 0 ? birdRequest.Surface : 323d;
        Set(player, "position", playerPosition);
        Set(player, "width", 20);
        Set(player, "height", 42);
        var batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        var constructor = new {
            center = Vec(playerCenter), camera = Vec(initialCamera),
            surface, kind, seed, width = (int)screenSize.X, height = (int)screenSize.Y,
            virtualSize = Vec(new Vector2(1920, 1200))
        };
        SetMain("netMode", 0);
        SetMain("gameMenu", false);
        SetMain("worldSurface", surface);
        SetMain("screenWidth", (int)screenSize.X);
        SetMain("screenHeight", (int)screenSize.Y);
        SetMain("maxScreenW", 1920);
        SetMain("maxScreenH", 1200);
        SetMain("screenPosition", initialCamera);
        SetMain("ColorOfTheSkies", new Color(132, 157, 211, 255));
        SetMain("atmo", 0.91f);
        SetMain("cloudAlpha", 0f);
        SetMain("windSpeedCurrent", startWind);
        SetMain("dayTime", true);
        SetMain("eclipse", false);
        SetMain("dayRate", 1);
        SetMain("gamePaused", false);
        Ocean(300, 0f);
        Set(sky, "_frameCounter", kind == 3 ? 6988 : kind == 8 ? 1206 : 0);
        var beforeTick = Convert.ToInt32(Get(sky, "_frameCounter"));
        bool productionBirds = label == "birds-v-production";
        bool eclipseBirds = label == "birds-v-eclipse";
        bool variedDraws = label == "balloon-rain" || eclipseBirds;
        var originalRandom = New(G("Terraria.Utilities.UnifiedRandom"), 1212);
        SetMain("rand", originalRandom);
        var rngBefore = ((int[])Get(originalRandom, "SeedArray")).ToArray();
        Spawn(sky, player, kind, seed);
        var initial = Entities(sky).Select(Entity).ToArray();
        draws = new List<object>();
        var initialMin = productionBirds ? 5f : 0f;
        var initialMax = productionBirds ? 1f / 0.15f : 10f;
        if (productionBirds)
            draws = DrawProductionBirds(manager, batch);
        else
            Call(manager, "DrawDepthRange", new[] { typeof(SpriteBatch), typeof(float), typeof(float) },
                batch, initialMin, initialMax);
        var initialDraws = draws;
        var rows = new List<object>();
        var gameTime = new GameTime();
        for (int tick = 1; tick <= frames; ++tick)
        {
            var recorded = productionBirds ? birdRequest.Ticks[tick - 1] : null;
            float wind = recorded?.Wind ?? (label == "balloon-natural" || label == "butterflies-natural" ? startWind
                : (tick < 44 ? startWind : tick < 113 ? 0.32f : -0.44f));
            float cloud = recorded?.Cloud ?? (label == "balloon-rain" && tick >= 121 ? 0.42f : 0f);
            bool day = recorded?.Day ?? (label != "butterflies-night" || tick < 126);
            bool eclipse = recorded?.Eclipse ?? (eclipseBirds && tick >= 126);
            bool paused = variedDraws && (tick == 16 || tick == 17);
            bool conflict = label == "balloon-conflict" && tick >= 16 && tick < 21;
            bool menu = label == "balloon-menu" && tick == 22;
            var nextSpawn = label == "balloon-conflict" && tick == 25 ? new { kind = 3, seed = 45 }
                : label == "balloon-reuse" && tick == 10 ? new { kind = 8, seed = 24459380 }
                : label == "balloon-reuse" && tick == 1442 ? new { kind = 3, seed = 525559125 }
                : null;
            int dayRate = recorded?.DayRate ?? (variedDraws && tick == 88 ? 4 : 1);
            var camera = eclipseBirds && tick > 65 ? initialCamera + new Vector2(147, -2700)
                : label == "balloon-rain" && tick > 65 ? new Vector2(32827, 4372) : initialCamera;
            var color = variedDraws && tick > 90 ? new Color(28, 50, 116, 215) : new Color(132, 157, 211, 255);
            float atmo = variedDraws && tick > 90 ? 0.72f : 0.91f;
            float waterLine = variedDraws && tick >= 95 ? 490 : 300;
            float ocean = variedDraws && tick >= 95 ? 0.59f : 0;
            float minDepth = initialMin, maxDepth = initialMax;
            Set(blocker, "_isActive", conflict);
            SetMain("dayRate", dayRate);
            SetMain("windSpeedCurrent", wind);
            SetMain("cloudAlpha", cloud);
            SetMain("dayTime", day);
            SetMain("eclipse", eclipse);
            SetMain("gamePaused", paused);
            SetMain("screenPosition", camera);
            SetMain("ColorOfTheSkies", color);
            SetMain("atmo", atmo);
            Ocean(waterLine, ocean);
            if (nextSpawn != null) Spawn(sky, player, nextSpawn.kind, nextSpawn.seed);
            Call(manager, "Update", new[] { typeof(GameTime) }, gameTime);
            var drawnEntity = Entities(sky).FirstOrDefault();
            if (variedDraws && drawnEntity != null)
            {
                var depth = (float)Get(drawnEntity, "Depth");
                if (tick % 21 == 0) minDepth = depth;
                if (tick % 21 == 1) maxDepth = depth;
                if (ocean > 0)
                {
                    var at = (Vector2)Call(drawnEntity, "GetDrawPositionByDepth", Type.EmptyTypes);
                    var rect = (Rectangle)drawnEntity.GetType().GetProperty("SourceRectangle", Fields).GetValue(drawnEntity);
                    waterLine = (at.Y - camera.Y + rect.Height / 2) + 5;
                    Ocean(waterLine, ocean);
                }
            }
            SetMain("gameMenu", menu);
            draws = new List<object>();
            if (productionBirds)
                draws = DrawProductionBirds(manager, batch);
            else
                Call(manager, "DrawDepthRange", new[] { typeof(SpriteBatch), typeof(float), typeof(float) },
                    batch, minDepth, maxDepth);
            SetMain("gameMenu", false);
            var entities = Entities(sky).Select(Entity).ToArray();
            rows.Add(new {
                tick, wind = Bits(wind), dry = !(bool)Method(main, "get_IsItRaining").Invoke(null, null),
                day, eclipse, paused, conflict, menu, nextSpawn, dayRate,
                camera = Vec(camera), color = new int[] { color.R, color.G, color.B, color.A },
                atmo = Bits(atmo), waterLine = Bits(waterLine), ocean = Bits(ocean),
                minDepth = Bits(minDepth), maxDepth = Bits(maxDepth), entities, draws,
                frame = Convert.ToInt32(Get(sky, "_frameCounter")), isActive = (bool)Get(sky, "_isActive")
            });
            if (entities.Length == 0 || (label == "balloon-conflict" && tick == frames)) break;
        }
        var rngAfter = (int[])Get(originalRandom, "SeedArray");
        if (!rngAfter.SequenceEqual(rngBefore) || Convert.ToInt32(Get(originalRandom, "inext")) != 0)
            throw new Exception("Client sky changed Main.rand");
        return new { label, constructor, beforeTick, startWind = Bits(startWind), initial, initialDraws,
                     initialMin = Bits(initialMin), initialMax = Bits(initialMax),
                     random = FastRolls(kind, seed), frames = rows };
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Run(string[] args)
    {
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory, "Terraria.exe"));
        relogic = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory, "ReLogic.dll"));
        main = G("Terraria.Main");
        playerType = G("Terraria.Player");
        managerType = G("Terraria.Graphics.Effects.SkyManager");
        ambientType = G("Terraria.GameContent.Skies.AmbientSky");
        skyEntityType = G("Terraria.GameContent.Ambience.SkyEntityType");
        fastType = G("Terraria.Utilities.FastRandom");
        Field(G("Terraria.Program"), "SavePath").SetValue(null, Path.Combine(AppContext.BaseDirectory, "save"));
        InstallAssets(args[0]);
        if (args.Skip(3).Any(label => label.StartsWith("birds-v-")))
            birdRequest = ReadBirdRequest(args[2]);
        var tests = new List<object>();
        foreach (var label in args.Skip(3))
        {
            tests.Add(label switch {
                "balloon-natural" => Scenario(label, 3, 525559125, 3100, -0.12096747010946274f),
                "balloon-rain" => Scenario(label, 3, 50235, 500, -0.18296748399734497f),
                "balloon-conflict" => Scenario(label, 3, 525559125, 44, -0.18296748399734497f),
                "balloon-menu" => Scenario(label, 3, 525559125, 35, -0.18296748399734497f),
                "balloon-reuse" => Scenario(label, 3, 50235, 1443, -0.18296748399734497f),
                "butterflies-natural" => Scenario(label, 8, 24459380, 7300, -0.18296748399734497f),
                "butterflies-night" => Scenario(label, 8, 42, 1500, 0.15f),
                "birds-v-production" => Scenario(label, 0, birdRequest.Seed,
                    Math.Min(birdRequest.Ticks.Length - 1, 6000), birdRequest.Ticks[0].Wind),
                "birds-v-eclipse" => Scenario(label, 0, birdRequest.Seed, 1250, 0.15f),
                _ => throw new ArgumentException(label),
            });
        }
        File.WriteAllText(args[1], JsonSerializer.Serialize(tests));
    }
}
