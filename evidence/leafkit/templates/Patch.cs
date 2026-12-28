using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// leafkit Cecil patcher skeleton (optional; set "patch": "Patch.cs" in leaf.json). Run under the .NET 8 dotnet as:
//   Patch <vanilla Terraria.exe> <out Terraria.exe> <LeafProbe.exe>
// Rule: RECORDING HOOKS ONLY. Every original body keeps running unchanged; a hook is a call inserted at method entry
// that passes the arguments to a public static recorder in the probe (e.g. Probe.OnPlaySound). Replacing a body is
// allowed only for side effects outside the leaf's scope (audio, achievements, network) and must be listed in REPORT.
static class Patch
{
    static MethodDefinition One(ModuleDefinition m, string type, string name, Func<MethodDefinition, bool> pick)
    {
        var t = m.GetType(type) ?? throw new Exception("no type " + type);
        var l = t.Methods.Where(x => x.Name == name && pick(x)).ToList();
        if (l.Count != 1) throw new Exception(type + "::" + name + " matches " + l.Count);
        return l[0];
    }

    // Insert `ldarg 0..n-1 ; call hook` (and optionally `ret`) before the first instruction.
    static void EntryHook(ModuleDefinition m, MethodDefinition target, MethodReference hook, int args, bool skipBody = false)
    {
        var il = target.Body.GetILProcessor(); var first = target.Body.Instructions[0];
        for (int i = 0; i < args; i++) il.InsertBefore(first, il.Create(OpCodes.Ldarg, i));
        il.InsertBefore(first, il.Create(OpCodes.Call, m.ImportReference(hook)));
        if (skipBody) il.InsertBefore(first, il.Create(OpCodes.Ret));
    }

    static void Main(string[] a)
    {
        var resolver = new DefaultAssemblyResolver();          // FNA.dll, mscorlib etc. live next to the output
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[1])));
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[0])));
        using var game = ModuleDefinition.ReadModule(a[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        using var probe = ModuleDefinition.ReadModule(a[2]);
        MethodDefinition Hook(string name) => probe.GetType("Probe").Methods.Single(x => x.Name == name);
        // ---- leaf hooks, e.g.:
        // var sound = One(game, "Terraria.Audio.SoundEngine", "PlaySound", x => x.Parameters.Count == 4);
        // EntryHook(game, sound, Hook("OnPlaySound"), 4);
        using var output = new System.IO.FileStream(a[1], System.IO.FileMode.CreateNew);
        game.Write(output);
    }
}
