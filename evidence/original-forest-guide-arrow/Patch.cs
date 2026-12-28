using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class Patch
{
    public static void Main(string[] args)
    {
        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.GetDirectoryName(args[0]));
        resolver.AddSearchDirectory(Path.GetDirectoryName(args[1]));
        using var game = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
        using var probe = ModuleDefinition.ReadModule(args[1]);
        var hooks = probe.GetType("Probe");
        MethodReference Hook(string name) => game.ImportReference(hooks.Methods.Single(m => m.Name == name));

        var rng = game.GetType("Terraria.Utilities.UnifiedRandom");
        var sample = rng.Methods.Single(m => m.Name == "InternalSample");
        var next = rng.Methods.Single(m => m.Name == "Next" && m.Parameters.Count == 1);
        ObserveReturn(sample, Hook("RecordSample"), OpCodes.Ldarg_0);
        ObserveReturn(next, Hook("RecordNext"), OpCodes.Ldarg_1, OpCodes.Ldarg_0);

        var ai = game.GetType("Terraria.NPC").Methods.Single(m => m.Name == "AI_007_TownEntities");
        var il = ai.Body.GetILProcessor();
        void ObserveAiAt(int offset, string hook)
        {
            // Resolve the location against the untouched desktop method offsets.
            var location = ai.Body.Instructions.Single(i => i.Offset == offset);
            il.InsertBefore(location, il.Create(OpCodes.Ldarg_0));
            il.InsertBefore(location, il.Create(OpCodes.Call, Hook(hook)));
        }
        ObserveAiAt(0x693f, "BeforeBowAttempt");
        ObserveAiAt(0x462b, "AfterBowExit");
        var first = ai.Body.Instructions[0];
        il.InsertBefore(first, il.Create(OpCodes.Ldarg_0));
        il.InsertBefore(first, il.Create(OpCodes.Call, Hook("BeforeAi")));
        foreach (var ret in ai.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
        {
            ret.OpCode = OpCodes.Ldarg_0;
            var call = il.Create(OpCodes.Call, Hook("AfterAi"));
            il.InsertAfter(ret, call);
            il.InsertAfter(call, il.Create(OpCodes.Ret));
        }

        var shot = game.GetType("Terraria.Projectile").Methods.Single(m =>
            m.Name == "NewProjectile" && m.Parameters.Count == 13 && m.Parameters[1].ParameterType.Name == "Single");
        il = shot.Body.GetILProcessor();
        first = shot.Body.Instructions[0];
        foreach (var parameter in shot.Parameters.Take(12))
            il.InsertBefore(first, il.Create(OpCodes.Ldarg, parameter));
        il.InsertBefore(first, il.Create(OpCodes.Call, Hook("RecordSpawn")));

        void ObserveEntry(MethodDefinition method, MethodReference hook)
        {
            var code = method.Body.GetILProcessor();
            var entry = method.Body.Instructions[0];
            if (method.HasThis) code.InsertBefore(entry, code.Create(OpCodes.Ldarg_0));
            foreach (var parameter in method.Parameters)
                code.InsertBefore(entry, code.Create(OpCodes.Ldarg, parameter));
            code.InsertBefore(entry, code.Create(OpCodes.Call, hook));
        }
        var strike = game.GetType("Terraria.NPC").Methods.Single(m => m.Name == "StrikeNPC" && m.Parameters.Count == 6);
        ObserveEntry(strike, Hook("RecordStrike"));
        var kill = game.GetType("Terraria.Projectile").Methods.Single(m => m.Name == "Kill" && m.Parameters.Count == 0);
        ObserveEntry(kill, Hook("RecordKill"));
        var dust = game.GetType("Terraria.Dust").Methods.Single(m => m.Name == "NewDust" && m.Parameters.Count == 9);
        ObserveEntry(dust, Hook("RecordDust"));
        game.Write(args[2]);

        using var fna = ModuleDefinition.ReadModule(args[3]);
        var batch = fna.GetType("Microsoft.Xna.Framework.Graphics.SpriteBatch");
        var draw = batch.Methods.Single(m => m.Name == "Draw" && m.Parameters.Count == 9 &&
            m.Parameters[2].ParameterType.FullName == "System.Nullable`1<Microsoft.Xna.Framework.Rectangle>" &&
            m.Parameters[6].ParameterType.FullName == "Microsoft.Xna.Framework.Vector2");
        draw.Body.Instructions.Clear();
        draw.Body.ExceptionHandlers.Clear();
        draw.Body.Variables.Clear();
        var drawer = draw.Body.GetILProcessor();
        drawer.Append(drawer.Create(OpCodes.Ldarg_0));
        foreach (var parameter in draw.Parameters) drawer.Append(drawer.Create(OpCodes.Ldarg, parameter));
        drawer.Append(drawer.Create(OpCodes.Call, fna.ImportReference(hooks.Methods.Single(m => m.Name == "CaptureDraw"))));
        drawer.Append(drawer.Create(OpCodes.Ret));
        fna.Write(args[4]);
    }

    private static void ObserveReturn(MethodDefinition method, MethodReference hook, params OpCode[] argumentLoads)
    {
        var il = method.Body.GetILProcessor();
        foreach (var ret in method.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
        {
            ret.OpCode = OpCodes.Dup;
            var tail = ret;
            foreach (var load in argumentLoads)
            {
                var next = il.Create(load);
                il.InsertAfter(tail, next);
                tail = next;
            }
            var call = il.Create(OpCodes.Call, hook);
            il.InsertAfter(tail, call);
            il.InsertAfter(call, il.Create(OpCodes.Ret));
        }
    }
}
