using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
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
    private static Type main, managerType;
    private static object mainInstance, manager;
    private static SpriteBatch batch;
    private static MethodInfo setBackColor, applyTiles, updateAtmosphere, backMountains;
    private static object backColorInfo;
    private static List<object> draws = new();

    private record Sample(string Label, double Time, int MoonPhase, int WorldWidth, double Surface,
        float ScreenX, float ScreenY, int ScreenHeight, float PreviousAtmo,
        float Wind, float CloudBGAlpha, int NumClouds);

    public static void Main(string[] args)
    {
        var root = AppContext.BaseDirectory;
        AssemblyLoadContext.Default.Resolving += (context, assembly) =>
        {
            string path = Path.Combine(root, assembly.Name + ".dll");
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
    private static void MainField(string name, object value) => Field(main, name).SetValue(null, value);
    private static object MainField(string name) => Field(main, name).GetValue(null);
    private static object New(Type kind, params object[] args) =>
        Activator.CreateInstance(kind, Members, null, args, null);
    private static uint Bits(float n) => BitConverter.SingleToUInt32Bits(n);
    private static ulong Bits(double n) => BitConverter.DoubleToUInt64Bits(n);
    private static int[] Rgba(Color color) => new int[] { color.R, color.G, color.B, color.A };

    public static void CaptureDraw(SpriteBatch spriteBatch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, float scale, SpriteEffects effects, float depth)
    {
        draws.Add(new {
            rgba = Rgba(color),
            inputColor = Rgba((Color)MainField("ColorOfTheSkies")),
            atmo = Bits((float)MainField("atmo")),
            position = new[] { Bits(position.X), Bits(position.Y) }
        });
    }

    private static void InstallBirdsTexture(string dimsPath)
    {
        var repositoryType = relogic.GetType("ReLogic.Content.AssetRepository", true);
        var assetType = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(typeof(Texture2D));
        var repository = RuntimeHelpers.GetUninitializedObject(repositoryType);
        var assetsField = Field(repositoryType, "_assets");
        var assets = (IDictionary)Activator.CreateInstance(assetsField.FieldType);
        assetsField.SetValue(repository, assets);
        Field(repositoryType, "_requestLock").SetValue(repository, new object());
        var parts = File.ReadAllText(dimsPath).Split((char[])null, StringSplitOptions.RemoveEmptyEntries);
        var name = "Images/" + parts[0];
        var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
        GC.SuppressFinalize(texture);
        Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(texture, int.Parse(parts[1]));
        Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(texture, int.Parse(parts[2]));
        var asset = New(assetType, name);
        assetType.GetProperty("Value", Members).SetValue(asset, texture);
        var state = assetType.GetProperty("State", Members);
        state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
        var path = relogic.GetType("ReLogic.Content.AssetPathHelper", true);
        var key = (string)path.GetMethod("CleanPath", Members).Invoke(null, new object[] { name });
        assets.Add(key, asset);
        MainField("Assets", repository);
    }

    private static void RegisterSky(string label, object sky) =>
        managerType.GetProperty("Item", Members).SetValue(manager, sky, new object[] { label });

    private static void InstallBirds()
    {
        var ambientType = Type("Terraria.GameContent.Skies.AmbientSky");
        var sky = New(ambientType);
        RegisterSky("Ambience", sky);
        RegisterSky("MonolithMoonLord", New(ambientType));
        RegisterSky("MoonLord", New(ambientType));
        var playerType = Type("Terraria.Player");
        var player = RuntimeHelpers.GetUninitializedObject(playerType);
        Field(playerType, "position").SetValue(player, new Vector2(33630, 4870));
        Field(playerType, "width").SetValue(player, 20);
        Field(playerType, "height").SetValue(player, 42);
        var kind = Enum.ToObject(Type("Terraria.GameContent.Ambience.SkyEntityType"), 0);
        ambientType.GetMethod("Spawn", Members).Invoke(sky, new object[] { player, kind, 1261703904 });
        var slots = (IEnumerable)Field(ambientType, "_entities").GetValue(sky);
        var entry = slots.Cast<object>().Single();
        var bird = Field(entry.GetType(), "Value").GetValue(entry);
        Field(bird.GetType(), "Opacity").SetValue(bird, 1f);
        batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        MainField("spriteBatch", batch);
        Array.Clear((Array)MainField("bgAlphaFarBackLayer"));
    }

    private static (object Row, float Atmo) Measure(Sample sample, bool measureDraw = false)
    {
        MainField("time", sample.Time);
        MainField("moonPhase", sample.MoonPhase);
        MainField("maxTilesX", sample.WorldWidth);
        MainField("worldSurface", sample.Surface);
        MainField("screenPosition", new Vector2(sample.ScreenX, sample.ScreenY));
        MainField("screenHeight", sample.ScreenHeight);
        MainField("atmo", sample.PreviousAtmo);
        MainField("windSpeedCurrent", sample.Wind);
        MainField("windSpeedTarget", -sample.Wind);
        MainField("cloudBGAlpha", sample.CloudBGAlpha);
        MainField("numClouds", sample.NumClouds);

        object[] backArgs = { backColorInfo, Color.White, Color.White };
        setBackColor.Invoke(null, backArgs);
        var before = (Color)MainField("ColorOfTheSkies");
        applyTiles.Invoke(null, null);
        if (!before.Equals((Color)MainField("ColorOfTheSkies")))
            throw new InvalidDataException("Tile color stage changed the sky");
        var centerY = sample.ScreenY + sample.ScreenHeight / 2;
        updateAtmosphere.Invoke(null, new object[] { centerY });
        var color = (Color)MainField("ColorOfTheSkies");
        var atmo = (float)MainField("atmo");
        draws = new List<object>();
        if (measureDraw)
        {
            MainField("ColorOfSurfaceBackgroundsBase", color);
            managerType.GetMethod("ResetDepthTracker", Members).Invoke(manager, null);
            backMountains.Invoke(mainInstance, new object[] { 0f, 1f, 0 });
            if (draws.Count != 1 || !color.Equals((Color)MainField("ColorOfTheSkies")))
                throw new InvalidDataException("Expected one Bird draw with unchanged sky color in the mountain pass");
        }
        var row = new {
            label = sample.Label, time = Bits(sample.Time), moonPhase = sample.MoonPhase,
            worldWidth = sample.WorldWidth, surface = Bits(sample.Surface),
            screenX = Bits(sample.ScreenX), screenY = Bits(sample.ScreenY),
            screenHeight = sample.ScreenHeight, previousAtmo = Bits(sample.PreviousAtmo),
            wind = Bits(sample.Wind), cloudBGAlpha = Bits(sample.CloudBGAlpha), clouds = sample.NumClouds,
            before = Rgba(before), color = Rgba(color), atmosphere = Bits(atmo), draws
        };
        return (row, atmo);
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Run(string[] args)
    {
        string root = AppContext.BaseDirectory;
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "Terraria.exe"));
        relogic = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "ReLogic.dll"));
        Field(Type("Terraria.Program"), "SavePath").SetValue(null, Path.Combine(root, "save"));
        main = Type("Terraria.Main");
        mainInstance = RuntimeHelpers.GetUninitializedObject(main);
        GC.SuppressFinalize(mainInstance);
        MainField("instance", mainInstance);
        Field(main, "HorizonRenderer").SetValue(mainInstance, New(Type("Terraria.GameContent.Drawing.NextHorizonRenderer")));
        MainField("netMode", 0);
        MainField("gameMenu", false);
        MainField("dayTime", true);
        MainField("mapFullscreen", false);
        MainField("screenWidth", 1120);
        MainField("screenHeight", 704);
        MainField("maxScreenW", 1920);
        MainField("maxScreenH", 1200);
        MainField("worldSurface", 323d);
        MainField("screenPosition", new Vector2(33080, 4539));
        MainField("windSpeedCurrent", -0.1409674882888794f);
        MainField("cloudAlpha", 0f);
        managerType = Type("Terraria.Graphics.Effects.SkyManager");
        manager = Field(managerType, "Instance").GetValue(null);
        RegisterSky("Aurora", New(Type("Terraria.GameContent.Skies.AuroraSky")));
        setBackColor = main.GetMethod("SetBackColor", Members);
        applyTiles = main.GetMethod("ApplyColorOfTheSkiesToTiles", Members);
        updateAtmosphere = main.GetMethod("UpdateAtmosphereTransparencyToSkyColor", Members);
        backMountains = main.GetMethod("DrawSurfaceBG_BackMountainsStep1", Members);
        backColorInfo = Activator.CreateInstance(setBackColor.GetParameters()[0].ParameterType);
        InstallBirdsTexture(args[1]);
        InstallBirds();

        var gradientType = Type("Terraria.GameContent.Drawing.SunGradients");
        int[][] Swatches(string field) => ((IEnumerable)Field(gradientType, field).GetValue(null))
            .Cast<Color[]>().Select(use => Rgba(use[use.Length / 2])).ToArray();
        var gradients = new { sunrise = Swatches("Sunrises"), sunset = Swatches("Sunsets") };
        var cases = new List<object>();
        double[] times = { 0, 1, 740.125, 2699.5, 2700, 2700.5, 3599.5, 3600, 3600.5,
            8000, 10799.5, 10800, 10800.5, 13499.5, 13500, 13500.5, 18413, 27000, 37799.5,
            37800, 37800.5, 43199.5, 43200, 43200.5, 44321.125, 45899.5, 45900, 45900.5,
            50399.5, 50400, 50400.5, 52201, 53999, 54000 };
        var views = new (int Width, double Surface, float Y, int Height)[] {
            (4200, 323, 0, 704), (4200, 323, 848, 704), (4200, 323, 858, 704),
            (4200, 323, 858.336f, 704), (4200, 323, 858.4f, 704), (4200, 323, 859, 704),
            (4200, 323, 1260.0625f, 705), (4200, 323, 1665, 704), (4200, 323, 1882, 704),
            (4200, 323, 1883, 704), (4200, 323, 4539, 704),
            (6400, 315.875, 1300.03125f, 801), (8400, 382.5, 1800.125f, 901)
        };
        foreach (var time in times)
        foreach (var phase in Enumerable.Range(0, 8))
        foreach (var previous in new[] { 0f, 0.375f, 1f })
        foreach (var view in views)
            cases.Add(Measure(new Sample("day-grid", time, phase, view.Width, view.Surface, 33080,
                view.Y, view.Height, previous, (float)(0.8 - phase * 0.2), phase / 7f, 10 + phase * 16)).Row);

        var weatherCase = new Sample("dry-weather", 5001.125, 2, 4200, 323, 33080, 1411, 705, 0.85f, 0f, 0f, 0);
        cases.Add(Measure(weatherCase).Row);
        cases.Add(Measure(weatherCase with { Wind = 0.91f, CloudBGAlpha = 1f, NumClouds = 200 }).Row);
        cases.Add(Measure(weatherCase with { Wind = -0.8f, CloudBGAlpha = 0.28f, NumClouds = 85 }).Row);

        var header = File.ReadAllLines(args[3]);
        int width = int.Parse(header[0]);
        double surface = double.Parse(header[1], CultureInfo.InvariantCulture);
        int moonPhase = int.Parse(header[2]);
        using var capture = JsonDocument.Parse(File.ReadAllBytes(args[2]));
        var timeSeries = capture.RootElement.GetProperty("frames");
        float last = 1f;
        for (int index = 0; index < timeSeries.GetArrayLength(); ++index)
        {
            var row = timeSeries[index];
            var input = row.GetProperty("inputs");
            if (!input.GetProperty("dayTime").GetBoolean() || input.GetProperty("IsItRaining").GetBoolean() ||
                input.GetProperty("eclipse").GetBoolean() || input.GetProperty("dayRate").GetInt32() != 1 ||
                input.GetProperty("worldSurface").GetDouble() != surface)
                throw new InvalidDataException("The production time series left the dry daytime fixture");
            var position = row.GetProperty("player").GetProperty("position");
            var sample = new Sample($"production-{index + 1}", input.GetProperty("time").GetDouble() + 1,
                moonPhase, width, surface,
                (int)BitConverter.UInt32BitsToSingle(position[0].GetUInt32()) + 10 - 560,
                (int)BitConverter.UInt32BitsToSingle(position[1].GetUInt32()) + 21 - 352,
                704, last, BitConverter.UInt32BitsToSingle(row.GetProperty("windCurrent").GetUInt32()), 0f, 0);
            var result = Measure(sample, measureDraw: index == 4912);
            last = result.Atmo;
            cases.Add(result.Row);
        }
        var observedDraw = weatherCase with { Label = "mountain-sunrise", ScreenY = 1464 };
        cases.Add(Measure(observedDraw, measureDraw: true).Row);
        cases.Add(Measure(observedDraw with { Label = "mountain-dusk", Time = 50101.125 }, measureDraw: true).Row);
        File.WriteAllText(args[0], JsonSerializer.Serialize(new { gradients, cases }));
    }
}
