#nullable enable
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using System.Text.Json;

static class MaskProbe
{
    const BindingFlags F = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static Assembly Game = null!;
    static object Scanner = null!;
    static Type TileType = null!, MainType = null!, ScannerType = null!;

    static FieldInfo Field(Type t, string name)
    {
        for (var c = t; c != null; c = c.BaseType)
        {
            var f = c.GetField(name, F | BindingFlags.DeclaredOnly);
            if (f != null) return f;
        }
        throw new MissingFieldException(t.FullName, name);
    }

    static object? Get(Type t, string name) => Field(t, name).GetValue(null);
    static object? Get(object o, string name) => Field(o.GetType(), name).GetValue(o);
    static void Set(Type t, string name, object? value) => Field(t, name).SetValue(null, ConvertArgument(value, Field(t, name).FieldType));
    static void Set(object o, string name, object? value) => Field(o.GetType(), name).SetValue(o, ConvertArgument(value, Field(o.GetType(), name).FieldType));

    static MethodInfo Method(Type t, string name, int count)
    {
        for (var c = t; c != null; c = c.BaseType)
            foreach (var m in c.GetMethods(F | BindingFlags.DeclaredOnly))
                if (m.Name.Equals(name, StringComparison.OrdinalIgnoreCase) && m.GetParameters().Length == count)
                    return m;
        throw new MissingMethodException(t.FullName, name);
    }

    static object? ConvertArgument(object? value, Type target)
    {
        if (value == null) return null;
        if (target.IsInstanceOfType(value)) return value;
        if (target.IsEnum) return Enum.ToObject(target, Convert.ToInt32(value));
        return Convert.ChangeType(value, Nullable.GetUnderlyingType(target) ?? target);
    }

    static object? Call(object? receiver, Type type, string name, params object?[] supplied)
    {
        var m = Method(type, name, supplied.Length);
        var p = m.GetParameters();
        var a = supplied.Select((v, i) => ConvertArgument(v, p[i].ParameterType)).ToArray();
        try { return m.Invoke(receiver, a); }
        catch (TargetInvocationException e) { throw e.InnerException ?? e; }
    }

    static object New(Type t) => Activator.CreateInstance(t, true)!;
    static string Error(Exception e) => (e as TargetInvocationException)?.InnerException?.GetType().Name ?? e.GetType().Name;
    static bool Bool(object o, string name) => Convert.ToBoolean(Call(o, o.GetType(), name));
    static int Number(object o, string name) => Convert.ToInt32(Call(o, o.GetType(), name));

    static string Identity(MethodInfo m) => $"{m.DeclaringType!.Assembly.ManifestModule.ModuleVersionId:D}:{m.MetadataToken}";

    static Dictionary<string, object?> Result(object? value, Exception? error)
    {
        return new Dictionary<string, object?> {
            ["value"] = error == null ? value : null,
            ["error"] = error == null ? null : Error(error)
        };
    }

    static Dictionary<string, object?> TileDto(object t)
    {
        var liquid = Convert.ToInt32(Get(t, "liquid"));
        var kind = Number(t, "liquidType");
        return new Dictionary<string, object?> {
            ["active"] = Bool(t, "active"),
            ["typeId"] = Convert.ToInt32(Get(t, "type")),
            ["invisibleBlock"] = Bool(t, "invisibleBlock"),
            ["inActive"] = Bool(t, "inActive"),
            ["slope"] = Number(t, "slope"),
            ["liquid"] = liquid,
            ["lava"] = Bool(t, "lava"),
            ["honey"] = Bool(t, "honey"),
            ["liquidType"] = kind
        };
    }

    static object Row(int id, string label, bool draw, bool? nullTile, bool active,
                      bool invisible, bool inactive, int slope, int amount, int kind)
    {
        Set(Scanner, "_drawInvisibleWalls", draw);
        object? tile = null;
        if (!nullTile.Value)
        {
            tile = New(TileType);
            Set(tile, "type", id);
            Call(tile, TileType, "active", active);
            Call(tile, TileType, "invisibleBlock", invisible);
            Call(tile, TileType, "inActive", inactive);
            Call(tile, TileType, "slope", slope);
            Set(tile, "liquid", ConvertArgument(amount, Field(TileType, "liquid").FieldType));
            Call(tile, TileType, "liquidType", kind);
        }

        Dictionary<string, object?> blocked;
        Dictionary<string, object?> mask;
        try { blocked = Result(Call(Scanner, ScannerType, "LightIsBlocked", tile), null); }
        catch (Exception e) { blocked = Result(null, e); }
        try
        {
            var raw = Call(Scanner, ScannerType, "GetTileMask", tile);
            mask = Result(Convert.ToInt32(raw), null);
        }
        catch (Exception e) { mask = Result(null, e); }

        return new Dictionary<string, object?> {
            ["id"] = id,
            ["case"] = label,
            ["drawInvisibleWalls"] = draw,
            ["tile"] = nullTile.Value ? null : TileDto(tile!),
            ["blocked"] = blocked,
            ["mask"] = mask
        };
    }

    static void Bootstrap(string root)
    {
        AssemblyLoadContext.Default.Resolving += (context, name) => {
            var path = Path.Combine(root, name.Name + ".dll");
            if (File.Exists(path)) return context.LoadFromAssemblyPath(path);
            if (Game != null) {
                var resource = Game.GetManifestResourceNames().FirstOrDefault(r => r.EndsWith("." + name.Name + ".dll"));
                if (resource != null) { using var stream = Game.GetManifestResourceStream(resource)!; return context.LoadFromStream(stream); }
            }
            return null;
        };
        Game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "Terraria.exe"));
        TileType = Game.GetType("Terraria.Tile", true)!;
        MainType = Game.GetType("Terraria.Main", true)!;
        ScannerType = Game.GetType("Terraria.Graphics.Light.TileLightScanner", true)!;

        var program = Game.GetType("Terraria.Program", true)!;
        Set(program, "SavePath", Path.Combine(root, "save"));

        var instance = RuntimeHelpers.GetUninitializedObject(MainType);
        GC.SuppressFinalize(instance);
        Set(MainType, "instance", instance);
        var randomType = Game.GetType("Terraria.Utilities.UnifiedRandom", true)!;
        Set(MainType, "rand", Activator.CreateInstance(randomType, new object[] { 42 }));
        Call(null, MainType, "Initialize_TileAndNPCData1");
        Call(null, MainType, "Initialize_TileAndNPCData2");
        Scanner = New(ScannerType);
    }

    // Real GetMaskMode grid reads, including global-null and signed coordinate faults.
    static List<object> GridRows()
    {
        var grid = Array.CreateInstance(TileType, 2, 3);
        var solid = New(TileType);
        Set(solid, "type", 1); Call(solid, TileType, "active", true);
        grid.SetValue(solid, 0, 1);
        var water = New(TileType);
        Set(water, "liquid", 255); Call(water, TileType, "liquidType", 0);
        grid.SetValue(water, 1, 2);
        var rows = new List<object>();
        foreach (var q in new[] { ("solid",0,1,false), ("water",1,2,false),
            ("null-cell",0,0,false), ("negative-x",-1,0,false), ("negative-y",0,-1,false),
            ("high-x",2,1,false), ("high-y",1,3,false), ("min-x",int.MinValue,0,false),
            ("max-y",0,int.MaxValue,false), ("null-grid",0,0,true), ("null-grid-negative",-1,0,true) })
        {
            Set(MainType, "tile", q.Item4 ? null : grid);
            Set(Scanner, "_drawInvisibleWalls", false);
            object? tile = null; string? providerError = null;
            try { tile = ((Array)Get(MainType, "tile")!).GetValue(q.Item2, q.Item3); }
            catch (Exception e) { providerError = Error(e); }
            Dictionary<string, object?> mask;
            try { mask = Result(Convert.ToInt32(Call(Scanner, ScannerType, "GetMaskMode", q.Item2, q.Item3)), null); }
            catch (Exception e) { mask = Result(null, e); }
            rows.Add(new { label = q.Item1, x = q.Item2, y = q.Item3,
                drawInvisibleWalls = false, tile = tile == null ? null : TileDto(tile),
                providerError, mask });
        }
        return rows;
    }

    static bool Same(bool[] a, bool[] b) => a.Length == b.Length && a.SequenceEqual(b);

    public static void Main(string[] args)
    {
        if (args.Length < 1) { Console.Error.WriteLine("output JSON path required"); Environment.ExitCode = 2; return; }
        try
        {
            var root = AppContext.BaseDirectory;
            Bootstrap(root);

            var beforeBlock = ((bool[])Get(MainType, "tileBlockLight")!).ToArray();
            var sets = Game.GetType("Terraria.ID.TileID+Sets", true)!;
            var beforeCracked = ((bool[])Get(sets, "CrackedBricks")!).ToArray();
            if (beforeBlock == null || beforeCracked == null) throw new InvalidOperationException("native tables are null");

            var cracked = Array.FindIndex(beforeCracked, x => x);
            var nonblocking = Array.FindIndex(beforeBlock, x => !x);
            if (cracked < 0 || nonblocking < 0) throw new InvalidOperationException("required native IDs not found");

            var rows = new List<object>();
            void Add(int id, string label, bool draw, bool active, bool invisible, bool inactive, int slope, int amount, int kind)
                => rows.Add(Row(id, label, draw, false, active, invisible, inactive, slope, amount, kind));

            for (int id = 0; id < beforeBlock.Length; id++)
                Add(id, "ordinary-all-native-ids", false, true, false, false, 0, 0, 0);

            foreach (var draw in new[] { false, true })
            {
                Add(cracked, "cracked-ordinary", draw, true, false, false, 0, 0, 0);
                Add(nonblocking, "nonblocking-ordinary", draw, true, false, false, 0, 0, 0);
                Add(cracked, "cracked-invisible", draw, true, true, false, 0, 0, 0);
                Add(cracked, "cracked-inactive", draw, true, false, true, 0, 0, 0);
                Add(cracked, "cracked-slope1", draw, true, false, false, 1, 0, 0);
                Add(cracked, "cracked-slope4", draw, true, false, false, 4, 0, 0);
                Add(nonblocking, "nonblocking-invisible", draw, true, true, false, 0, 0, 0);
                Add(nonblocking, "nonblocking-inactive", draw, true, false, true, 0, 0, 0);
                Add(nonblocking, "nonblocking-slope1", draw, true, false, false, 1, 0, 0);
                Add(nonblocking, "nonblocking-slope4", draw, true, false, false, 4, 0, 0);
            }

            foreach (var id in new[] { cracked, nonblocking })
                foreach (var amount in new[] { 0, 128, 129, 255 })
                    foreach (var kind in new[] { 0, 1, 2, 3 })
                    {
                        Add(id, $"liquid-active-{amount}-{kind}", false, true, false, false, 0, amount, kind);
                        Add(id, $"liquid-inactive-{amount}-{kind}", true, false, false, false, 0, amount, kind);
                        Add(id, $"liquid-sloped-{amount}-{kind}", false, true, false, false, 1, amount, kind);
                    }

            Add(131, "solid-precedence", false, true, false, false, 0, 255, 3);
            rows.Add(Row(0, "null-tile", false, true, false, false, false, 0, 0, 0));
            rows.Add(Row(65535, "ushort65535-active", false, false, true, false, false, 0, 0, 3));
            rows.Add(Row(65535, "ushort65535-inactive", true, false, false, false, false, 0, 255, 3));

            Add(65535, "lookup-fault-before-actuator", false, true, false, true, 0, 255, 0);
            Add(65535, "lookup-fault-before-slope", false, true, false, false, 1, 255, 0);
            Add(65535, "lookup-fault-before-invisibility", false, true, true, false, 0, 255, 0);

            var afterBlock = ((bool[])Get(MainType, "tileBlockLight")!).ToArray();
            var afterCracked = ((bool[])Get(sets, "CrackedBricks")!).ToArray();
            if (!Same(beforeBlock, afterBlock) || !Same(beforeCracked, afterCracked))
                throw new InvalidOperationException("native tables changed");

            var scanner = ScannerType.GetMethod("LightIsBlocked", F) !;
            var mask = ScannerType.GetMethod("GetTileMask", F) !;
            var output = new Dictionary<string, object?> {
                ["schema"] = "tile-light-mask-probe-v2",
                ["runtime"] = RuntimeInformation.FrameworkDescription,
                ["methods"] = new Dictionary<string, string> {
                    ["LightIsBlocked"] = Identity(scanner),
                    ["GetTileMask"] = Identity(mask),
                    ["GetMaskMode"] = Identity(Method(ScannerType, "GetMaskMode", 2))
                },
                ["tables"] = new Dictionary<string, object?> {
                    ["tileBlockLight"] = beforeBlock,
                    ["crackedBricks"] = beforeCracked
                },
                ["rows"] = rows,
                ["gridRows"] = GridRows()
            };

            using var fs = new FileStream(args[0], FileMode.CreateNew, FileAccess.Write, FileShare.None);
            JsonSerializer.Serialize(fs, output);
            Console.WriteLine("mask probe complete");
        }
        catch (Exception e)
        {
            Console.Error.WriteLine(e);
            Environment.ExitCode = 1;
        }
    }
}
