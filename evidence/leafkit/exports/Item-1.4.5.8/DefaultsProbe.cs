using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;

// leafkit export-defaults probe: for every id of Item / NPC / Projectile, construct a fresh instance, call the original
// SetDefaults (NPC negative ids: SetDefaultsFromNetId), and record every public instance field of primitive / enum /
// string type (floats as bits). The last launcher argument selects the table: "Item", "NPC", "Projectile", optionally
// with an id range "Item:0:100" (inclusive start, exclusive end). The first record is the field schema.
static partial class Probe
{
    const bool NeedsWorldInit = true;

    static string Spec => Environment.GetCommandLineArgs().Last();

    static IEnumerable<Dictionary<string, object>> Generate()
    {
        var parts = Spec.Split(':');
        var kind = parts[0];
        yield return new Dictionary<string, object> { ["schema"] = kind };
        int lo, hi;
        if (parts.Length == 3) { lo = int.Parse(parts[1]); hi = int.Parse(parts[2]); }
        else
        {
            var count = Convert.ToInt32(Field(T("Terraria.ID." + kind + "ID"), "Count").GetValue(null));
            lo = kind == "NPC" ? -65 : 0; hi = count;
        }
        for (int id = lo; id < hi; id++)
            yield return new Dictionary<string, object> { ["type"] = kind, ["id"] = (long)id };
    }

    static Type Cls(string kind) => T("Terraria." + kind);

    static IEnumerable<FieldInfo> Fields(Type t) =>
        t.GetFields(BindingFlags.Public | BindingFlags.Instance)
         .Where(f => f.FieldType.IsPrimitive || f.FieldType.IsEnum || f.FieldType == typeof(string))
         .OrderBy(f => f.Name, StringComparer.Ordinal);

    static string TypeName(Type t) => t.IsEnum ? "enum:" + Enum.GetUnderlyingType(t).Name : t.Name;

    static object Encode(object v)
    {
        switch (v)
        {
            case float f: return (long)Bits(f);
            case double d: return (long)Bits(d);
            case bool b: return b;
            case string s: return s;
            case char c: return (long)c;
            case ulong u: return u <= long.MaxValue ? (object)(long)u : u;
            case null: return null;
            default: return v.GetType().IsEnum ? Convert.ToInt64(v) : Convert.ToInt64(v);
        }
    }

    static MethodInfo SetDefaults(Type t, string name)
    {
        return t.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)
            .Where(m => m.Name == name && m.GetParameters().Length > 0 && m.GetParameters()[0].ParameterType == typeof(int))
            .OrderBy(m => m.GetParameters().Skip(1).Count(p => !p.IsOptional)).ThenBy(m => m.GetParameters().Length).First();
    }

    static object[] Args(MethodInfo m, int id) =>
        new object[] { id }.Concat(m.GetParameters().Skip(1).Select(p =>
            p.IsOptional && !(p.DefaultValue is DBNull) && !(p.DefaultValue == null && p.ParameterType.IsValueType) ? p.DefaultValue
            : p.ParameterType.IsValueType ? Activator.CreateInstance(p.ParameterType) : null)).ToArray();

    // Some SetDefaults read the local player (e.g. clothing colours). The bare host has none: give it a default-
    // constructed Player in slot Main.myPlayer (recorded in the schema record as "localPlayer").
    static string EnsurePlayer()
    {
        var arr = (Array)SF("Terraria.Main", "player");
        var my = Convert.ToInt32(SF("Terraria.Main", "myPlayer"));
        if (arr.GetValue(my) != null) return "present";
        try { arr.SetValue(New(T("Terraria.Player")), my); return "new Player()"; }
        catch (Exception e) { return "none (" + (e.InnerException ?? e).GetType().Name + ")"; }
    }

    static Dictionary<string, object> Case(Dictionary<string, object> c)
    {
        if (c.ContainsKey("schema"))
        {
            var t = Cls((string)c["schema"]);
            var sd = SetDefaults(t, "SetDefaults");
            var player = EnsurePlayer();
            return new Dictionary<string, object>
            {
                ["localPlayer"] = player,
                ["fields"] = Fields(t).ToDictionary(f => f.Name, f => (object)TypeName(f.FieldType)),
                ["method"] = sd.ToString(),
                ["gameMode"] = Convert.ToInt64(T("Terraria.Main").GetProperty("GameMode", F).GetValue(null)),
            };
        }
        var kind = (string)c["type"]; var id = Convert.ToInt32(c["id"]);
        var cls = Cls(kind);
        var o = New(cls);
        var m = SetDefaults(cls, kind == "NPC" && id < 0 ? "SetDefaultsFromNetId" : "SetDefaults");
        m.Invoke(o, Args(m, id));
        var f = new Dictionary<string, object>();
        foreach (var fi in Fields(cls)) f[fi.Name] = Encode(fi.GetValue(o));
        return new Dictionary<string, object> { ["f"] = f };
    }
}
