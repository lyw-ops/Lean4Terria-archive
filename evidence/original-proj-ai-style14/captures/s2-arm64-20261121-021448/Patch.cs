using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// leafkit Cecil patcher for the Projectile.AI aiStyle-14 leaf (Glowstick). Run under the .NET 8 dotnet as:
//   Patch <vanilla Terraria.exe> <out Terraria.exe> <LeafProbe.exe>
// RECORDING HOOKS ONLY; the original Projectile.AI body runs unchanged.
//   Projectile.AI()               entry/exit : Probe.OnAiEnter(proj) / Probe.OnAiExit(proj)   (state before/after every call)
//                                 (AI has many `ret`s: each becomes `br <exit hook>`; branches that targeted a ret are
//                                  unaffected because the ret instruction object itself is kept, only its opcode changes)
//   UnifiedRandom.InternalSample  entry      : Probe.OnRaw(this)                              (raw draw counter)
//   Lighting.AddLight(int,int,float,float,float) body replaced by a no-op recorder (lighting engine absent headless)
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

    // Append `ldarg.0 ; call hook ; ret` and turn every original `ret` into `br <that ldarg.0>`.
    static void ExitHookAllRets(ModuleDefinition m, MethodDefinition target, MethodReference hook)
    {
        var body = target.Body; var il = body.GetILProcessor();
        var rets = body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToList();
        if (rets.Count == 0) throw new Exception(target.FullName + " has no ret");
        if (body.ExceptionHandlers.Any(h => rets.Any(r => r.Offset >= h.TryStart.Offset && r.Offset < h.HandlerEnd.Offset)))
            throw new Exception("ret inside a protected region");
        var ld = il.Create(OpCodes.Ldarg_0); var call = il.Create(OpCodes.Call, m.ImportReference(hook)); var ret = il.Create(OpCodes.Ret);
        il.Append(ld); il.Append(call); il.Append(ret);
        foreach (var r in rets) { r.OpCode = OpCodes.Br; r.Operand = ld; }
        Console.WriteLine("AI exit hook: " + rets.Count + " rets redirected");
    }

    // Replace the whole body by `ldarg 0..n-1 ; call hook ; ret` (graphics-side sinks whose original body needs the lighting engine).
    static void ReplaceBody(ModuleDefinition m, MethodDefinition target, MethodReference hook, int args)
    {
        var body = target.Body; var il = body.GetILProcessor();
        body.Instructions.Clear(); body.ExceptionHandlers.Clear(); body.Variables.Clear();
        for (int i = 0; i < args; i++) il.Append(il.Create(OpCodes.Ldarg, i));
        il.Append(il.Create(OpCodes.Call, m.ImportReference(hook)));
        il.Append(il.Create(OpCodes.Ret));
    }

    static void Main(string[] a)
    {
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[1])));
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[0])));
        using var game = ModuleDefinition.ReadModule(a[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        using var probe = ModuleDefinition.ReadModule(a[2]);
        MethodDefinition Hook(string name) => probe.GetType("Probe").Methods.Single(x => x.Name == name);
        var ai = One(game, "Terraria.Projectile", "AI", x => x.Parameters.Count == 0);
        EntryHook(game, ai, Hook("OnAiEnter"), 1);
        ExitHookAllRets(game, ai, Hook("OnAiExit"));
        var raw = One(game, "Terraria.Utilities.UnifiedRandom", "InternalSample", x => x.Parameters.Count == 0);
        EntryHook(game, raw, Hook("OnRaw"), 1);
        // Lighting.AddLight(i, j, r, g, b) (the light sink every AddLight overload ends in) needs the lighting engine, absent headless;
        // the light is visual only (no modeled field reads it), so the body is replaced by a no-op (declared in REPORT/leaf.json).
        var light = One(game, "Terraria.Lighting", "AddLight", x => x.Parameters.Count == 5 && x.Parameters[0].ParameterType.Name == "Int32");
        ReplaceBody(game, light, Hook("OnAddLight"), 5);
        using var output = new System.IO.FileStream(a[1], System.IO.FileMode.CreateNew);
        game.Write(output);
    }
}
