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
    private static Type main, sceneType;
    private static object mainInstance, backColorInfo;
    private static MethodInfo setBackColor, applyTiles, updateAtmosphere, drawSunAndMoon;
    private static readonly Dictionary<Texture2D, string> TextureNames = new(ReferenceEqualityComparer.Instance);
    private static List<object> draws = new();

    private record Sample(string Label, bool DayTime, double Time, int Phase, int MoonType,
        int WorldWidth, double Surface, float X, float Y, int Width, int Height, float PreviousAtmo);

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

    private static Type GameType(string name) => game.GetType(name, true);
    private static FieldInfo Field(Type type, string name)
    {
        for (; type != null; type = type.BaseType)
        {
            var field = type.GetField(name, Members | BindingFlags.DeclaredOnly);
            if (field != null) return field;
        }
        throw new MissingFieldException(name);
    }
    private static void Set(string name, object value)
    {
        var field = Field(main, name);
        if (value.GetType() != field.FieldType && value is IConvertible)
            value = Convert.ChangeType(value, field.FieldType);
        field.SetValue(null, value);
    }
    private static object Get(string name) => Field(main, name).GetValue(null);
    private static object New(Type kind, params object[] args) =>
        Activator.CreateInstance(kind, Members, null, args, null);
    private static uint Bits(float value) => BitConverter.SingleToUInt32Bits(value);
    private static ulong Bits(double value) => BitConverter.DoubleToUInt64Bits(value);
    private static uint[] VectorBits(Vector2 v) => new[] { Bits(v.X), Bits(v.Y) };
    private static int[] Rgba(Color color) => new[] { (int)color.R, color.G, color.B, color.A };

    public static void CaptureDraw(SpriteBatch batch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, float scale, SpriteEffects effects, float depth)
    {
        draws.Add(new {
            texture = TextureNames[texture],
            position = VectorBits(position),
            source = source is Rectangle r ? new[] { r.X, r.Y, r.Width, r.Height } : null,
            rgba = Rgba(color), rotation = Bits(rotation), origin = VectorBits(origin),
            scale = Bits(scale), effects = (int)effects, depth = Bits(depth)
        });
    }

    private static object Texture(Type assetType, string name, int width, int height)
    {
        var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
        GC.SuppressFinalize(texture);
        Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(texture, width);
        Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(texture, height);
        TextureNames.Add(texture, name);
        var asset = New(assetType, "Images/" + name);
        assetType.GetProperty("Value", Members).SetValue(asset, texture);
        var state = assetType.GetProperty("State", Members);
        state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
        return asset;
    }

    private static void InstallTextures(string path)
    {
        var dims = File.ReadAllLines(path).Select(line => line.Split(' ')).ToDictionary(a => a[0]);
        var atlas = GameType("Terraria.GameContent.TextureAssets");
        var assetType = relogic.GetType("ReLogic.Content.Asset`1", true).MakeGenericType(typeof(Texture2D));
        object FromXnb(string name) => Texture(assetType, name, int.Parse(dims[name][1]), int.Parse(dims[name][2]));
        var moons = Array.CreateInstance(assetType, 9);
        for (int i = 0; i < moons.Length; ++i)
            moons.SetValue(FromXnb("Moon_" + i), i);
        Field(atlas, "Moon").SetValue(null, moons);
        Field(atlas, "Sun").SetValue(null, FromXnb("Sun"));
    }

    private static (object Row, float Atmo) Measure(Sample s)
    {
        Set("time", s.Time);
        Set("dayTime", s.DayTime);
        Set("moonPhase", s.Phase);
        Set("moonType", s.MoonType);
        Set("moonModY", (short)0);
        Set("maxTilesX", s.WorldWidth);
        Set("worldSurface", s.Surface);
        Set("screenPosition", new Vector2(s.X, s.Y));
        Set("screenWidth", s.Width);
        Set("screenHeight", s.Height);
        Set("atmo", s.PreviousAtmo);

        object[] args = { backColorInfo, Color.White, Color.White };
        setBackColor.Invoke(null, args);
        var before = (Color)Get("ColorOfTheSkies");
        var moonTint = (Color)args[2];
        applyTiles.Invoke(null, null);
        if (!before.Equals((Color)Get("ColorOfTheSkies")))
            throw new InvalidDataException("Tile-light stage changed the sky color");
        updateAtmosphere.Invoke(null, new object[] { s.Y + s.Height / 2 });
        var color = (Color)Get("ColorOfTheSkies");
        var atmo = (float)Get("atmo");

        // Mirror DoDraw IL_0a4a–IL_0ac0 and the celestial call gate IL_0c8d–IL_0cb8.
        int bgTopY = (int)((-s.Y / ((float)s.Surface * 16f - 600f)) * 200f);
        draws = new List<object>();
        uint[] lastCelestialPosition = null;
        if (!s.DayTime && s.Y / 16f < s.Surface + 2d)
        {
            var scene = Activator.CreateInstance(sceneType);
            Field(sceneType, "bgTopY").SetValue(scene, bgTopY);
            Field(sceneType, "totalHeight").SetValue(scene, (float)s.Height);
            Field(sceneType, "totalWidth").SetValue(scene, (float)s.Width);
            drawSunAndMoon.Invoke(mainInstance, new object[] { scene, moonTint, (Color)args[1], 0f });
            if (draws.Count != 1)
                throw new InvalidDataException("Expected one ordinary moon draw, got " + draws.Count);
            lastCelestialPosition = VectorBits((Vector2)Get("LastCelestialBodyPosition"));
        }
        return (new {
            label = s.Label, time = Bits(s.Time), dayTime = s.DayTime, moonPhase = s.Phase, moonType = s.MoonType,
            worldWidth = s.WorldWidth, surface = Bits(s.Surface), screenX = Bits(s.X), screenY = Bits(s.Y),
            screenWidth = s.Width, screenHeight = s.Height, previousAtmo = Bits(s.PreviousAtmo), bgTopY,
            before = Rgba(before), color = Rgba(color), atmosphere = Bits(atmo), moonTint = Rgba(moonTint),
            draws, lastCelestialPosition
        }, atmo);
    }

    private static void AddTimeline(List<object> cases, string label, string path)
    {
        using var native = JsonDocument.Parse(File.ReadAllBytes(path));
        float last = 1;
        foreach (var row in native.RootElement.GetProperty("frames").EnumerateArray())
        {
            var clock = row.GetProperty("clockAfter");
            if (clock.GetProperty("raining").GetBoolean() || clock.GetProperty("eclipse").GetBoolean() ||
                clock.GetProperty("bloodMoon").GetBoolean())
                throw new InvalidDataException("Timeline left the dry ordinary world");
            var position = row.GetProperty("player").GetProperty("position");
            float x = (int)BitConverter.UInt32BitsToSingle(position[0].GetUInt32()) + 10 - 560;
            float y = (int)BitConverter.UInt32BitsToSingle(position[1].GetUInt32()) + 21 - 352;
            var sample = new Sample(label + "-" + row.GetProperty("tick").GetInt32(),
                clock.GetProperty("dayTime").GetBoolean(), clock.GetProperty("time").GetDouble(),
                clock.GetProperty("moonPhase").GetInt32(), 0, 4200, 323, x, y, 1120, 704, last);
            var measured = Measure(sample);
            cases.Add(measured.Row);
            last = measured.Atmo;
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Run(string[] args)
    {
        var root = AppContext.BaseDirectory;
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "Terraria.exe"));
        relogic = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "ReLogic.dll"));
        Field(GameType("Terraria.Program"), "SavePath").SetValue(null, args[1]);
        main = GameType("Terraria.Main");
        mainInstance = RuntimeHelpers.GetUninitializedObject(main);
        GC.SuppressFinalize(mainInstance);
        Set("instance", mainInstance);
        Field(main, "HorizonRenderer").SetValue(mainInstance, New(GameType("Terraria.GameContent.Drawing.NextHorizonRenderer")));
        Set("netMode", 0);
        Set("gameMenu", false);
        Set("mapFullscreen", false);
        Set("maxScreenW", 1920);
        Set("maxScreenH", 1200);
        Set("cloudAlpha", 0f);
        var managerType = GameType("Terraria.Graphics.Effects.SkyManager");
        var manager = Field(managerType, "Instance").GetValue(null);
        managerType.GetProperty("Item", Members).SetValue(manager,
            New(GameType("Terraria.GameContent.Skies.AuroraSky")), new object[] { "Aurora" });
        setBackColor = main.GetMethod("SetBackColor", Members);
        applyTiles = main.GetMethod("ApplyColorOfTheSkiesToTiles", Members);
        updateAtmosphere = main.GetMethod("UpdateAtmosphereTransparencyToSkyColor", Members);
        drawSunAndMoon = main.GetMethod("DrawSunAndMoon", Members);
        sceneType = drawSunAndMoon.GetParameters()[0].ParameterType;
        backColorInfo = Activator.CreateInstance(setBackColor.GetParameters()[0].ParameterType);
        InstallTextures(args[2]);
        var batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        Set("spriteBatch", batch);

        var seed = new Sample("seed42", false, 0, 0, 0, 4200, 323, 33080, 4539, 1120, 704, 1);
        var wide = seed with { Label = "odd-view", X = 32872, Y = 4459, Width = 1537, Height = 865 };
        var cases = new List<object>();
        double[] nightTimes = { 0, 1, 10.125, 729.25, 2700, 4050, 8100, 12345.625,
            16199, 16199.5, 16200, 16200.5, 16201, 20250, 24300, 30375.125, 32399, 32400 };
        foreach (var view in new[] { seed, wide })
        foreach (var time in nightTimes)
        foreach (var phase in Enumerable.Range(0, 8))
        foreach (var texture in Enumerable.Range(0, 10).Append(255))
            cases.Add(Measure(view with { Time = time, Phase = phase, MoonType = texture }).Row);

        foreach (var y in new[] { 0f, 848f, 858.336f, 858.4f, 859f, 1464.0625f, 1883f, 5199f, 5200f })
        foreach (var atmo in new[] { 0f, 0.375f, 1f })
        foreach (var phase in Enumerable.Range(0, 8))
        foreach (var time in new[] { 0d, 7000.125d, 16200d, 22000.125d, 32400d })
            cases.Add(Measure(seed with { Label = "sky-elevation", Y = y, PreviousAtmo = atmo, Time = time, Phase = phase }).Row);

        foreach (var phase in Enumerable.Range(0, 8))
        foreach (var time in new[] { 0d, 1d, 2700d, 5001.125d, 10800d, 43200d, 50001.125d, 53999d, 54000d })
            cases.Add(Measure(wide with { Label = "day-edge", DayTime = true, Phase = phase, Time = time,
                Y = 1464.0625f, PreviousAtmo = 0.875f }).Row);

        AddTimeline(cases, "opening-dusk", args[3]);
        AddTimeline(cases, "opening-dawn", args[4]);
        File.WriteAllText(args[0], JsonSerializer.Serialize(new { cases }));
    }
}
