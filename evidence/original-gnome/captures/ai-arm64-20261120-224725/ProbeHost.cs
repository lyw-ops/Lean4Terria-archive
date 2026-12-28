using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using System.Threading;

// leafkit probe HOST part (shared; do not copy or edit — compiled together with the leaf's Probe.cs).
// leafkit probe. Runs inside the SHIPPED macOS Mono on an unmodified (or Cecil-patched) clone of
// Terraria.exe. Launcher args: <corpus.ndjson> <cases.ndjson | -> [extra...]. One output line per case:
//   {"i":n,"in":<case>,"out":{...}}   or   {"i":n,"in":<case>,"throws":"System.X"}
// Rules: never write raw float/double (use Bits(f) / Bits(d)); one real original call per case; state you set
// up must be in "in" so the Lean replay can rebuild it. The leaf's Probe.cs supplies NeedsWorldInit, Generate(), Case().
static partial class Probe
{

    public const BindingFlags F = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    public static Assembly Game;
    public static Type T(string n) => Game.GetType(n, true);
    public static FieldInfo Field(Type t, string n)
    {
        for (var c = t; c != null; c = c.BaseType) { var f = c.GetField(n, F | BindingFlags.DeclaredOnly); if (f != null) return f; }
        throw new MissingFieldException(t.FullName, n);
    }
    public static object SF(string type, string n) => Field(T(type), n).GetValue(null);
    public static void SF(string type, string n, object v) => Field(T(type), n).SetValue(null, v);
    public static object G(object o, string n) => Field(o.GetType(), n).GetValue(o);
    public static void S(object o, string n, object v) => Field(o.GetType(), n).SetValue(o, v);
    public static MethodInfo M(string type, string n, params Type[] sig) =>
        sig.Length == 0 ? T(type).GetMethods(F).Single(m => m.Name == n) : T(type).GetMethod(n, F, null, sig, null);
    public static object New(Type t, params object[] a) => Activator.CreateInstance(t, F & ~BindingFlags.Static, null, a, null);
    public static uint Bits(float v) => BitConverter.ToUInt32(BitConverter.GetBytes(v), 0);
    public static ulong Bits(double v) => (ulong)BitConverter.DoubleToInt64Bits(v);
    public static float F32(object bits) => BitConverter.ToSingle(BitConverter.GetBytes((uint)Convert.ToInt64(bits)), 0);
    public static double F64(object bits) => BitConverter.Int64BitsToDouble((long)Convert.ToUInt64(bits));
    public static int I(object v) => Convert.ToInt32(v);
    public static long L(object v) => Convert.ToInt64(v);
    public static bool B(object v) => (bool)v;

    static void InitWorld(string runDir)
    {
        var main = T("Terraria.Main");
        Field(T("Terraria.Program"), "SavePath").SetValue(null, Path.Combine(runDir, "save"));
        var inst = FormatterServices.GetUninitializedObject(main);
        GC.SuppressFinalize(inst);
        Field(main, "instance").SetValue(null, inst);
        Field(main, "rand").SetValue(null, New(T("Terraria.Utilities.UnifiedRandom"), 0));
        main.GetMethod("Initialize_TileAndNPCData1", F).Invoke(null, null);
        Field(main, "netMode").SetValue(null, 0);
        Field(main, "dedServ").SetValue(null, false);
        var lm = T("Terraria.Localization.LanguageManager");
        var instance = Field(lm, "Instance").GetValue(null);
        lm.GetMethod("SetLanguage", F, null, new[] { typeof(int) }, null).Invoke(instance, new object[] { 1 }); // en-US
    }

    static void Main(string[] args)
    {
        Thread.CurrentThread.CurrentCulture = Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("en-US");
        var root = AppDomain.CurrentDomain.BaseDirectory;
        AppDomain.CurrentDomain.AssemblyResolve += (o, e) =>
        {
            var n = new AssemblyName(e.Name).Name;
            var p = Path.Combine(root, n + ".dll");
            if (File.Exists(p)) return Assembly.LoadFrom(p);
            var res = Game?.GetManifestResourceNames().FirstOrDefault(r => r.EndsWith("." + n + ".dll"));
            if (res == null) return null;
            using (var s = Game.GetManifestResourceStream(res)) { var b = new byte[s.Length]; s.Read(b, 0, b.Length); return Assembly.Load(b); }
        };
        Game = Assembly.LoadFrom(Path.Combine(root, "Terraria.exe"));
        Run(args);
    }

    static void Run(string[] args)
    {
        if (NeedsWorldInit) InitWorld(Path.GetDirectoryName(Path.GetFullPath(args[0])));
        var cases = args[1] == "-" ? Generate() : File.ReadLines(args[1]).Where(l => l.Trim().Length > 0)
            .Select(l => (Dictionary<string, object>)new Json(l).Value());
        using (var w = new StreamWriter(args[0], false, new UTF8Encoding(false)))
        {
            int i = 0;
            foreach (var c in cases)
            {
                var rec = new Dictionary<string, object> { ["i"] = i++, ["in"] = c };
                try { rec["out"] = Case(c); }
                catch (TargetInvocationException e) { rec["throws"] = e.InnerException.GetType().FullName; rec["throwsAt"] = string.Join(" | ", (e.InnerException.StackTrace ?? "").Split(new[] { (char)10 }, StringSplitOptions.RemoveEmptyEntries).Take(4).Select(s => s.Trim())); }
                w.Write(Json.Write(rec)); w.Write('\n');
            }
        }
        Console.WriteLine("PROBE OK");
    }

    // ---------------- minimal JSON (ints/strings/bools/null/arrays/objects; floats only as bits) ----------------
    sealed class Json
    {
        readonly string s; int p;
        public Json(string s) { this.s = s; }
        void Ws() { while (p < s.Length && char.IsWhiteSpace(s[p])) p++; }
        public object Value()
        {
            Ws();
            char c = s[p];
            if (c == '{')
            {
                p++; var d = new Dictionary<string, object>(); Ws();
                if (s[p] == '}') { p++; return d; }
                while (true) { Ws(); var k = (string)Value(); Ws(); p++; d[k] = Value(); Ws(); if (s[p++] == '}') return d; }
            }
            if (c == '[')
            {
                p++; var l = new List<object>(); Ws();
                if (s[p] == ']') { p++; return l; }
                while (true) { l.Add(Value()); Ws(); if (s[p++] == ']') return l; }
            }
            if (c == '"')
            {
                var sb = new StringBuilder(); p++;
                while (s[p] != '"')
                {
                    if (s[p] == '\\') { p++; char e = s[p++]; sb.Append(e == 'n' ? '\n' : e == 't' ? '\t' : e == 'u' ? (char)Convert.ToInt32(s.Substring((p += 4) - 4, 4), 16) : e); }
                    else sb.Append(s[p++]);
                }
                p++; return sb.ToString();
            }
            if (s.Substring(p).StartsWith("true")) { p += 4; return true; }
            if (s.Substring(p).StartsWith("false")) { p += 5; return false; }
            if (s.Substring(p).StartsWith("null")) { p += 4; return null; }
            int st = p; while (p < s.Length && "-0123456789".IndexOf(s[p]) >= 0) p++;
            if (p < s.Length && ".eE".IndexOf(s[p]) >= 0) throw new InvalidDataException("raw float in cases; use bits");
            var num = s.Substring(st, p - st);
            return num.StartsWith("-") ? (object)long.Parse(num, CultureInfo.InvariantCulture) : ulong.Parse(num, CultureInfo.InvariantCulture) <= long.MaxValue ? (object)long.Parse(num, CultureInfo.InvariantCulture) : ulong.Parse(num, CultureInfo.InvariantCulture);
        }
        public static string Write(object v) { var sb = new StringBuilder(); W(sb, v); return sb.ToString(); }
        static void W(StringBuilder sb, object v)
        {
            switch (v)
            {
                case null: sb.Append("null"); break;
                case bool b: sb.Append(b ? "true" : "false"); break;
                case string str:
                    sb.Append('"');
                    foreach (var ch in str) { if (ch == '"' || ch == '\\') sb.Append('\\').Append(ch); else if (ch < 0x20) sb.Append("\\u").Append(((int)ch).ToString("x4")); else sb.Append(ch); }
                    sb.Append('"'); break;
                case float _: case double _: throw new InvalidDataException("raw float in output; use Bits()");
                case IDictionary<string, object> m:
                    sb.Append('{'); bool first = true;
                    foreach (var kv in m) { if (!first) sb.Append(','); first = false; W(sb, kv.Key); sb.Append(':'); W(sb, kv.Value); }
                    sb.Append('}'); break;
                case System.Collections.IEnumerable e:
                    sb.Append('['); bool f1 = true;
                    foreach (var x in e) { if (!f1) sb.Append(','); f1 = false; W(sb, x); }
                    sb.Append(']'); break;
                case Enum en: sb.Append(Convert.ToInt64(en).ToString(CultureInfo.InvariantCulture)); break;
                case IFormattable n: sb.Append(n.ToString(null, CultureInfo.InvariantCulture)); break;
                default: throw new InvalidDataException("cannot encode " + v.GetType());
            }
        }
    }
}
