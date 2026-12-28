using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class Patch
{
    static void Validate(string path, string root, bool exists)
    {
        if (Path.GetFullPath(path) != path || Path.GetDirectoryName(path) != root)
            throw new IOException("File is outside the private run: " + path);
        for (var dir = new DirectoryInfo(root); dir != null; dir = dir.Parent)
            if (!dir.Exists || dir.LinkTarget != null) throw new IOException("Unsafe run directory: " + dir);
        var file = new FileInfo(path);
        if (file.LinkTarget != null || file.Exists != exists) throw new IOException("Unsafe file: " + path);
    }

    static void WidenBranches(MethodDefinition method)
    {
        foreach (var instruction in method.Body.Instructions)
        {
            if (instruction.OpCode.OperandType != OperandType.ShortInlineBrTarget) continue;
            var name = instruction.OpCode.Code.ToString();
            var field = typeof(OpCodes).GetField(name.Substring(0, name.Length - 2));
            instruction.OpCode = (OpCode)field.GetValue(null);
        }
    }

    static void Entry(MethodDefinition method, MethodReference hook, int count)
    {
        var il = method.Body.GetILProcessor();
        var first = method.Body.Instructions[0];
        for (int i = 0; i < count; ++i)
        {
            if (i == 0) il.InsertBefore(first, il.Create(OpCodes.Ldarg_0));
            else il.InsertBefore(first, il.Create(OpCodes.Ldarg_S, method.Parameters[i - 1]));
        }
        il.InsertBefore(first, il.Create(OpCodes.Call, hook));
    }

    static void AtReturns(MethodDefinition method, MethodReference hook, bool result, params int[] args)
    {
        var il = method.Body.GetILProcessor();
        foreach (var ret in method.Body.Instructions.Where(op => op.OpCode == OpCodes.Ret).ToArray())
        {
            ret.OpCode = result ? OpCodes.Dup : OpCodes.Nop;
            var after = ret;
            foreach (var arg in args)
            {
                var load = arg == 0 ? il.Create(OpCodes.Ldarg_0) : il.Create(OpCodes.Ldarg_S, method.Parameters[arg - 1]);
                il.InsertAfter(after, load);
                after = load;
            }
            var call = il.Create(OpCodes.Call, hook);
            il.InsertAfter(after, call);
            il.InsertAfter(call, il.Create(OpCodes.Ret));
        }
    }

    static void Main(string[] args)
    {
        var root = args[0];
        foreach (var path in args.Skip(1).Take(2)) Validate(path, root, true);
        Validate(args[3], root, false);
        using var game = AssemblyDefinition.ReadAssembly(args[1], new ReaderParameters { InMemory = true });
        using var probe = AssemblyDefinition.ReadAssembly(args[2], new ReaderParameters { InMemory = true });
        var module = game.MainModule;
        MethodReference Hook(string name) => module.ImportReference(probe.MainModule.GetType("Probe")
            .Methods.Single(m => m.Name == name));
        var rnd = module.GetType("Terraria.Utilities.UnifiedRandom").Methods;
        AtReturns(rnd.Single(m => m.Name == "InternalSample"), Hook("Sample"), true, 0);
        AtReturns(rnd.Single(m => m.Name == "Next" && m.Parameters.Count == 1), Hook("Roll"), true, 0, 1);
        AtReturns(rnd.Single(m => m.Name == "Next" && m.Parameters.Count == 2), Hook("Range"), true, 0, 1, 2);
        var npc = module.GetType("Terraria.NPC").Methods;
        var town = npc.Single(m => m.Name == "AI_007_TownEntities");
        foreach (var method in npc.Where(m => m.Name == "AI_007_TownEntities" || m.Name == "AI_007_FindGoodRestingSpot"
            || m.Name == "AI_007_TryForcingSitting" || m.Name == "AI_007_TownEntities_TeleportToHome"))
            WidenBranches(method);
        foreach (var method in rnd.Where(m => m.HasBody && (m.Name == "InternalSample" || m.Name == "Next")))
            WidenBranches(method);
        Entry(town, Hook("Before"), 1);
        AtReturns(town, Hook("After"), false, 0);
        AtReturns(npc.Single(m => m.Name == "AI_007_FindGoodRestingSpot"), Hook("Rest"), false, 0, 1, 2, 3, 4);
        Entry(npc.Single(m => m.Name == "AI_007_TownEntities_TeleportToHome"), Hook("Teleport"), 3);
        var sit = npc.Single(m => m.Name == "AI_007_TryForcingSitting");
        Entry(sit, Hook("Sit"), 3);
        AtReturns(sit, Hook("Sat"), false, 0, 1, 2);
        using var output = new FileStream(args[3], FileMode.CreateNew);
        game.Write(output);
    }
}
