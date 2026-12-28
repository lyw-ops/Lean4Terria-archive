using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading;

// Mono 6.13 (.NET Framework 4.x profile) replacements for what the .NET 8 probes used:
//   System.Text.Json (writer for anonymous objects / dictionaries / arrays, mimicking JsonSerializer's default compact output and
//   default JavaScriptEncoder escaping so the bytes can equal the .NET 8 corpora; a read-only tree for A-native.json),
//   Math.Clamp, BitConverter.{SingleToUInt32Bits,DoubleToUInt64Bits,UInt32BitsToSingle}, Array.Clear(Array),
//   AssemblyLoadContext.Resolving (-> AppDomain.AssemblyResolve like leafkit's ProbeHost, with the embedded-resource fallback).
static class MonoCompat
{
    public static uint U(float v) => BitConverter.ToUInt32(BitConverter.GetBytes(v), 0);
    public static ulong UD(double v) => (ulong)BitConverter.DoubleToInt64Bits(v);
    public static float F32(uint b) => BitConverter.ToSingle(BitConverter.GetBytes(b), 0);
    public static float Clamp(float value, float min, float max)
    {
        if (min > max) throw new ArgumentException("min > max");
        if (value < min) return min;
        if (value > max) return max;
        return value;
    }
    public static void Clear(Array a) { Array.Clear(a, 0, a.Length); }

    public static string Root;
    public static string Setup(Func<Assembly> game)
    {
        Thread.CurrentThread.CurrentCulture = Thread.CurrentThread.CurrentUICulture = CultureInfo.GetCultureInfo("en-US");
        Root = AppDomain.CurrentDomain.BaseDirectory;
        AppDomain.CurrentDomain.AssemblyResolve += (o, e) =>
        {
            var n = new AssemblyName(e.Name).Name;
            var p = Path.Combine(Root, n + ".dll");
            if (File.Exists(p)) return Assembly.LoadFrom(p);
            var g = game();
            var res = g?.GetManifestResourceNames().FirstOrDefault(r => r.EndsWith("." + n + ".dll"));
            if (res == null) return null;
            using (var s = g.GetManifestResourceStream(res)) { var b = new byte[s.Length]; s.Read(b, 0, b.Length); return Assembly.Load(b); }
        };
        return Root;
    }

    // ---------------- JSON writer (System.Text.Json defaults: compact, UTF-8 without BOM, default encoder escaping) ----------------
    public static void WriteJson(string path, object v)
    {
        var sb = new StringBuilder(1 << 20);
        using (var f = new FileStream(path, FileMode.CreateNew))
        using (var w = new StreamWriter(f, new UTF8Encoding(false), 1 << 20))
        {
            W(w, sb, v);
            w.Write(sb.ToString()); sb.Clear();
        }
    }
    static void Flush(TextWriter w, StringBuilder sb) { if (sb.Length > (1 << 16)) { w.Write(sb.ToString()); sb.Clear(); } }
    static void Str(StringBuilder sb, string s)
    {
        sb.Append('"');
        foreach (var ch in s)
        {
            switch (ch)
            {
                case '\\': sb.Append("\\\\"); break;
                case '\n': sb.Append("\\n"); break;
                case '\r': sb.Append("\\r"); break;
                case '\t': sb.Append("\\t"); break;
                case '\b': sb.Append("\\b"); break;
                case '\f': sb.Append("\\f"); break;
                default:
                    if (ch < 0x20 || ch > 0x7e || ch == '"' || ch == '<' || ch == '>' || ch == '&' || ch == '\'' || ch == '+' || ch == '`')
                        sb.Append("\\u").Append(((int)ch).ToString("X4", CultureInfo.InvariantCulture));
                    else sb.Append(ch);
                    break;
            }
        }
        sb.Append('"');
    }
    static void W(TextWriter w, StringBuilder sb, object v)
    {
        Flush(w, sb);
        switch (v)
        {
            case null: sb.Append("null"); break;
            case bool b: sb.Append(b ? "true" : "false"); break;
            case string s: Str(sb, s); break;
            case float _: case double _: case decimal _: throw new InvalidDataException("raw floating value in corpus; use bits");
            case Enum en: sb.Append(Convert.ToInt64(en).ToString(CultureInfo.InvariantCulture)); break;
            case sbyte _: case byte _: case short _: case ushort _: case int _: case uint _: case long _: case ulong _:
                sb.Append(((IFormattable)v).ToString(null, CultureInfo.InvariantCulture)); break;
            case IDictionary d:
                {
                    sb.Append('{'); bool first = true;
                    foreach (DictionaryEntry kv in d) { if (!first) sb.Append(','); first = false; Str(sb, Convert.ToString(kv.Key, CultureInfo.InvariantCulture)); sb.Append(':'); W(w, sb, kv.Value); }
                    sb.Append('}'); break;
                }
            case IEnumerable e:
                {
                    sb.Append('['); bool first = true;
                    foreach (var x in e) { if (!first) sb.Append(','); first = false; W(w, sb, x); }
                    sb.Append(']'); break;
                }
            default:
                {
                    var t = v.GetType();
                    var props = t.GetProperties(BindingFlags.Public | BindingFlags.Instance).Where(p => p.GetIndexParameters().Length == 0).ToArray();
                    if (props.Length == 0) throw new InvalidDataException("cannot encode " + t);
                    sb.Append('{'); bool first = true;
                    foreach (var p in props) { if (!first) sb.Append(','); first = false; Str(sb, p.Name); sb.Append(':'); W(w, sb, p.GetValue(v, null)); }
                    sb.Append('}'); break;
                }
        }
        if (sb.Length > (1 << 16)) { w.Write(sb.ToString()); sb.Clear(); }
    }

    // ---------------- read-only JSON tree (the subset of JsonElement the natural mode uses) ----------------
    public sealed class JE
    {
        readonly object v;
        JE(object v) { this.v = v; }
        public static JE Parse(string text) { int p = 0; return new JE(Val(text, ref p)); }
        public JE GetProperty(string n) { var d = v as Dictionary<string, object>; if (d == null || !d.ContainsKey(n)) throw new KeyNotFoundException(n); return new JE(d[n]); }
        public IEnumerable<JE> EnumerateArray() { return ((List<object>)v).Select(x => new JE(x)); }
        public JE this[int i] { get { return new JE(((List<object>)v)[i]); } }
        public int GetInt32() { return checked((int)Convert.ToInt64(v, CultureInfo.InvariantCulture)); }
        public uint GetUInt32() { return checked((uint)Convert.ToInt64(v, CultureInfo.InvariantCulture)); }
        public bool GetBoolean() { return (bool)v; }
        public string GetString() { return (string)v; }

        static void Ws(string s, ref int p) { while (p < s.Length && char.IsWhiteSpace(s[p])) p++; }
        static object Val(string s, ref int p)
        {
            Ws(s, ref p);
            char c = s[p];
            if (c == '{')
            {
                p++; var d = new Dictionary<string, object>(); Ws(s, ref p);
                if (s[p] == '}') { p++; return d; }
                while (true) { Ws(s, ref p); var k = (string)Val(s, ref p); Ws(s, ref p); p++; d[k] = Val(s, ref p); Ws(s, ref p); if (s[p++] == '}') return d; }
            }
            if (c == '[')
            {
                p++; var l = new List<object>(); Ws(s, ref p);
                if (s[p] == ']') { p++; return l; }
                while (true) { l.Add(Val(s, ref p)); Ws(s, ref p); if (s[p++] == ']') return l; }
            }
            if (c == '"')
            {
                var sb = new StringBuilder(); p++;
                while (s[p] != '"')
                {
                    if (s[p] == '\\')
                    {
                        p++; char e = s[p++];
                        switch (e)
                        {
                            case 'n': sb.Append('\n'); break; case 't': sb.Append('\t'); break; case 'r': sb.Append('\r'); break;
                            case 'b': sb.Append('\b'); break; case 'f': sb.Append('\f'); break;
                            case 'u': sb.Append((char)Convert.ToInt32(s.Substring(p, 4), 16)); p += 4; break;
                            default: sb.Append(e); break;
                        }
                    }
                    else sb.Append(s[p++]);
                }
                p++; return sb.ToString();
            }
            if (string.CompareOrdinal(s, p, "true", 0, 4) == 0) { p += 4; return true; }
            if (string.CompareOrdinal(s, p, "false", 0, 5) == 0) { p += 5; return false; }
            if (string.CompareOrdinal(s, p, "null", 0, 4) == 0) { p += 4; return null; }
            int st = p; while (p < s.Length && "+-0123456789.eE".IndexOf(s[p]) >= 0) p++;
            var num = s.Substring(st, p - st);
            long l2; if (long.TryParse(num, NumberStyles.AllowLeadingSign, CultureInfo.InvariantCulture, out l2)) return l2;
            return double.Parse(num, CultureInfo.InvariantCulture);
        }
    }
}
