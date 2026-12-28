using System;
using System.IO;
using System.Linq;
using Mono.Cecil;

// leafkit il: IlDump <Terraria.exe> <Full.Type.Name> <Method|*> <out.txt>   (all overloads, nested types via '/')
static class IlDump
{
    static void Main(string[] a)
    {
        using var m = ModuleDefinition.ReadModule(a[0]);
        var t = m.GetTypes().FirstOrDefault(x => x.FullName == a[1]) ?? throw new Exception("no type " + a[1]);
        using var w = new StreamWriter(a[3]);
        foreach (var md in t.Methods.Where(x => a[2] == "*" || x.Name == a[2]))
        {
            w.WriteLine("// " + md.FullName + "  token 0x" + md.MetadataToken.ToUInt32().ToString("x8"));
            if (!md.HasBody) { w.WriteLine("// (no body)"); continue; }
            foreach (var v in md.Body.Variables) w.WriteLine("//   local V_" + v.Index + " : " + v.VariableType.FullName);
            foreach (var i in md.Body.Instructions) w.WriteLine(i.ToString());
            foreach (var h in md.Body.ExceptionHandlers) w.WriteLine("// handler " + h.HandlerType + " " + h.TryStart.Offset + ".." + h.HandlerEnd?.Offset);
            w.WriteLine();
        }
    }
}
