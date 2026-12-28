using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class Patch
{
    static void Check(string path, string root, bool exists)
    {
        if (Path.GetFullPath(path) != path || Path.GetDirectoryName(path) != root)
            throw new IOException("File is outside the private run: " + path);
        for (var dir = new DirectoryInfo(root); dir != null; dir = dir.Parent)
            if (!dir.Exists || dir.LinkTarget != null) throw new IOException("Unsafe run directory: " + dir);
        var file = new FileInfo(path);
        if (file.LinkTarget != null || file.Exists != exists) throw new IOException("Unsafe file: " + path);
    }

    static void Skip(MethodDefinition method)
    {
        var body = method.Body;
        var il = body.GetILProcessor();
        body.Instructions.Clear();
        body.ExceptionHandlers.Clear();
        body.Variables.Clear();
        if (method.ReturnType.FullName != "System.Void")
        {
            if (!method.ReturnType.IsValueType)
                il.Append(il.Create(OpCodes.Ldnull));
            else
            {
                var empty = new VariableDefinition(method.ReturnType);
                body.Variables.Add(empty);
                il.Append(il.Create(OpCodes.Ldloca, empty));
                il.Append(il.Create(OpCodes.Initobj, method.ReturnType));
                il.Append(il.Create(OpCodes.Ldloc, empty));
            }
        }
        il.Append(il.Create(OpCodes.Ret));
    }

    static void Main(string[] args)
    {
        foreach (var path in args.Skip(1).Take(2)) Check(path, args[0], true);
        Check(args[3], args[0], false);
        using var game = AssemblyDefinition.ReadAssembly(args[1], new ReaderParameters { InMemory = true });
        using var probe = AssemblyDefinition.ReadAssembly(args[2], new ReaderParameters { InMemory = true });
        var module = game.MainModule;
        var hooks = probe.MainModule.GetType("CombatProbe");
        var hook = module.ImportReference(hooks.Methods.Single(m => m.Name == "RecordSample"));
        var rng = module.GetType("Terraria.Utilities.UnifiedRandom");
        var sample = rng.Methods.Single(m => m.Name == "InternalSample");
        var il = sample.Body.GetILProcessor();
        foreach (var ret in sample.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
        {
            ret.OpCode = OpCodes.Dup;
            var load = il.Create(OpCodes.Ldarg_0);
            il.InsertAfter(ret, load);
            var call = il.Create(OpCodes.Call, hook);
            il.InsertAfter(load, call);
            il.InsertAfter(call, il.Create(OpCodes.Ret));
        }
        var drop = module.GetType("Terraria.GameContent.ItemDropRules.CommonDrop").Methods
            .Single(m => m.Name == "TryDroppingItem");
        var dropHook = module.ImportReference(hooks.Methods.Single(m => m.Name == "RecordDropRule"));
        var first = drop.Body.Instructions[0];
        var dropIl = drop.Body.GetILProcessor();
        dropIl.InsertBefore(first, dropIl.Create(OpCodes.Ldarg_0));
        dropIl.InsertBefore(first, dropIl.Create(OpCodes.Call, dropHook));
        var main = module.GetType("Terraria.Main");
        Skip(main.Methods.Single(m => m.Name == "LoadNPC" && m.Parameters.Count == 1));
        foreach (var method in module.GetType("Terraria.Chat.ChatHelper").Methods.Where(m => m.Name == "BroadcastChatMessage"))
            Skip(method);
        Skip(module.GetType("Terraria.GameContent.Achievements.AchievementsHelper").Methods.Single(m => m.Name == "TryGrantingBestiary100PercentAchievement"));
        MethodReference Hook(string name) => module.ImportReference(hooks.Methods.Single(m => m.Name == name));
        var lighting = module.GetType("Terraria.Lighting");
        var light = lighting.Methods.Single(m => m.Name == "AddLight" && m.Parameters.Count == 5 &&
            m.Parameters[0].ParameterType.FullName == "System.Int32" &&
            m.Parameters[2].ParameterType.FullName == "System.Single");
        Skip(light);
        var code = light.Body.GetILProcessor();
        var exit = light.Body.Instructions.Last();
        foreach (var p in light.Parameters) code.InsertBefore(exit, code.Create(OpCodes.Ldarg, p));
        code.InsertBefore(exit, code.Create(OpCodes.Call, Hook("RecordLight")));
        var lightColor = lighting.Methods.Single(m => m.Name == "GetColor" && m.Parameters.Count == 2 &&
            m.Parameters.All(p => p.ParameterType.FullName == "System.Int32"));
        Skip(lightColor);
        lightColor.Body.Instructions.Clear();
        code = lightColor.Body.GetILProcessor();
        foreach (var p in lightColor.Parameters) code.Append(code.Create(OpCodes.Ldarg, p));
        code.Append(code.Create(OpCodes.Call, Hook("FixtureLight")));
        code.Append(code.Create(OpCodes.Ret));
        var drawer = main.Methods.Single(m => m.Name == "DrawNPCDirect" && m.Parameters.Count == 4);
        foreach (var call in drawer.Body.Instructions)
            if (call.Operand is MethodReference target && target.DeclaringType.FullName == "Microsoft.Xna.Framework.Graphics.SpriteBatch" &&
                target.Name == "Draw" && target.Parameters.Count == 9 && target.Parameters[6].ParameterType.FullName == "System.Single")
            {
                call.OpCode = OpCodes.Call;
                call.Operand = Hook("CaptureSprite");
            }
        // Town-combat stage hooks: the watched NPC's state and Main.rand at CheckLifeRegen entry
        // (after AI, immune countdown and gravity) and at UpdateCollision entry (after GetHurtByOtherNPCs).
        var stageHook = hooks.Methods.SingleOrDefault(m => m.Name == "RecordStage");
        if (stageHook != null)
        {
            var stage = module.ImportReference(stageHook);
            var npcType = module.GetType("Terraria.NPC");
            foreach (var (name, id) in new[] { ("CheckLifeRegen", 1), ("UpdateCollision", 2) })
            {
                var method = npcType.Methods.Single(m => m.Name == name && m.Parameters.Count == 0);
                var stageIl = method.Body.GetILProcessor();
                var entry = method.Body.Instructions[0];
                stageIl.InsertBefore(entry, stageIl.Create(OpCodes.Ldarg_0));
                stageIl.InsertBefore(entry, stageIl.Create(OpCodes.Ldc_I4, id));
                stageIl.InsertBefore(entry, stageIl.Create(OpCodes.Call, stage));
            }
        }
        using var output = new FileStream(args[3], FileMode.CreateNew);
        game.Write(output);
    }
}
