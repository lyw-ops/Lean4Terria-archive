using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// leafkit Cecil patcher for the worldgen leaf Wavy Caves + Generate Ice Biome. Run under the .NET 8 dotnet as:
//   Patch <vanilla Terraria.exe> <out Terraria.exe> <LeafProbe.exe>
// RECORDING HOOKS ONLY; every original body keeps running unchanged:
//   WorldGen.WavyCaverer            : its single `call WorldGen.KillTile(int,int,bool,bool,bool)` is retargeted to Probe.OnKill (same
//                                     signature), which records (x, y) and the genRand samples the call consumed, then calls the real KillTile.
//   UnifiedRandom.InternalSample    : entry hook Probe.OnRaw(this) counts raw samples.
static class Patch
{
    static MethodDefinition One(ModuleDefinition m, string type, string name, Func<MethodDefinition, bool> pick)
    {
        var t = m.GetType(type) ?? throw new Exception("no type " + type);
        var l = t.Methods.Where(x => x.Name == name && pick(x)).ToList();
        if (l.Count != 1) throw new Exception(type + "::" + name + " matches " + l.Count);
        return l[0];
    }

    static void EntryHook(ModuleDefinition m, MethodDefinition target, MethodReference hook, int args)
    {
        var il = target.Body.GetILProcessor(); var first = target.Body.Instructions[0];
        for (int i = 0; i < args; i++) il.InsertBefore(first, il.Create(OpCodes.Ldarg, i));
        il.InsertBefore(first, il.Create(OpCodes.Call, m.ImportReference(hook)));
    }

    static void Main(string[] a)
    {
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[1])));
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[0])));
        using var game = ModuleDefinition.ReadModule(a[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        using var probe = ModuleDefinition.ReadModule(a[2]);
        MethodDefinition Hook(string name) => probe.GetType("Probe").Methods.Single(x => x.Name == name);
        var wavy = One(game, "Terraria.WorldGen", "WavyCaverer", x => x.Parameters.Count == 6);
        var kills = wavy.Body.Instructions.Where(i => i.OpCode == OpCodes.Call && i.Operand is MethodReference r && r.Name == "KillTile" && r.DeclaringType.Name == "WorldGen").ToList();
        if (kills.Count != 1) throw new Exception("WavyCaverer has " + kills.Count + " KillTile calls");
        kills[0].Operand = game.ImportReference(Hook("OnKill"));
        var raw = One(game, "Terraria.Utilities.UnifiedRandom", "InternalSample", x => x.Parameters.Count == 0);
        EntryHook(game, raw, Hook("OnRaw"), 1);
        using var output = new System.IO.FileStream(a[1], System.IO.FileMode.CreateNew);
        game.Write(output);
    }
}
