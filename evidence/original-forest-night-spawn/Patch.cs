using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class Patch
{
    static Instruction Number(int value) => Instruction.Create(OpCodes.Ldc_I4, value);

    static void Main(string[] args)
    {
        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.GetDirectoryName(args[0]));
        using var module = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
        var main = module.GetType("Terraria.Main");
        var randomField = main.Fields.Single(f => f.Name == "rand");
        var rng = module.GetType("Terraria.Utilities.UnifiedRandom");
        var table = rng.Fields.Single(f => f.Name == "SeedArray");
        var index = rng.Fields.Single(f => f.Name == "inext");
        var write = rng.Methods.Single(m => m.Name == "Next" && m.Parameters.Count == 1)
            .Body.Instructions.Select(i => i.Operand).OfType<MethodReference>()
            .First(m => m.DeclaringType.FullName == "System.Console" && m.Parameters[0].ParameterType.FullName == "System.Object");
        var spawner = module.GetTypes().Single(t => t.Name == "Spawner" && t.Methods.Any(m => m.Name == "SpawnAnNPC"));

        Instruction[] Print() => new[] {
            Instruction.Create(OpCodes.Box, module.TypeSystem.Int32), Instruction.Create(OpCodes.Call, write)
        };
        Instruction[] PrintValue(Instruction load) => new[] {load}.Concat(Print()).ToArray();

        // Keep original targets attached to the original operation through a new
        // first instruction so branches entering a sampled leaf still log it.
        void Before(MethodDefinition method, Instruction original, params Instruction[] added)
        {
            var il = method.Body.GetILProcessor();
            foreach (var i in method.Body.Instructions.ToArray())
            {
                if (i.Operand is Instruction dest && dest == original) i.Operand = added[0];
                if (i.Operand is Instruction[] table)
                    for (int j = 0; j < table.Length; j++)
                        if (table[j] == original) table[j] = added[0];
            }
            foreach (var ins in added) il.InsertBefore(original, ins);
        }

        // Growing existing bodies requires promoting short jumps whose distance
        // would otherwise exceed an sbyte. Always promote the whole modified body.
        void Widen(MethodDefinition method)
        {
            foreach (var ins in method.Body.Instructions)
                ins.OpCode = ins.OpCode.Code switch {
                    Code.Br_S => OpCodes.Br, Code.Brfalse_S => OpCodes.Brfalse, Code.Brtrue_S => OpCodes.Brtrue,
                    Code.Beq_S => OpCodes.Beq, Code.Bge_S => OpCodes.Bge, Code.Bgt_S => OpCodes.Bgt,
                    Code.Ble_S => OpCodes.Ble, Code.Blt_S => OpCodes.Blt, Code.Bne_Un_S => OpCodes.Bne_Un,
                    Code.Bge_Un_S => OpCodes.Bge_Un, Code.Bgt_Un_S => OpCodes.Bgt_Un,
                    Code.Ble_Un_S => OpCodes.Ble_Un, Code.Blt_Un_S => OpCodes.Blt_Un,
                    Code.Leave_S => OpCodes.Leave, _ => ins.OpCode
                };
        }

        // Copy the real native index and all 56 entries without drawing a sample.
        var dump = new MethodDefinition("DumpNightSpawnRandom", MethodAttributes.Assembly | MethodAttributes.HideBySig,
                                        module.TypeSystem.Void);
        rng.Methods.Add(dump);
        var rngIl = dump.Body.GetILProcessor();
        void Emit(params Instruction[] instructions) { foreach (var ins in instructions) rngIl.Append(ins); }
        Emit(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, index));
        Emit(Print());
        for (int i = 0; i < 56; i++)
        {
            Emit(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, table),
                 Number(i), Instruction.Create(OpCodes.Ldelem_I4));
            Emit(Print());
        }
        Emit(Instruction.Create(OpCodes.Ret));
        Instruction[] Dump() => new[] { Instruction.Create(OpCodes.Ldsfld, randomField), Instruction.Create(OpCodes.Call, dump) };

        var phase = args[2] == "direct"
            ? module.GetType("Terraria.NPC").Methods.Single(m => m.Name == "SpawnNPC" && m.Parameters.Count == 0)
            : main.Methods.Single(m => m.Name == "UpdateWorld_SpawnNPCs");
        Before(phase, phase.Body.Instructions[0], PrintValue(Number(-410000)));
        foreach (var ret in phase.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
            Before(phase, ret, PrintValue(Number(-410001)));
        Widen(phase);
        var attempt = spawner.Methods.Single(m => m.Name == "TrySpawnAnNPC");
        var trialReturn = attempt.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray();
        foreach (var ret in trialReturn)
        {
            var origin = ret.Offset;
            Before(attempt, ret, PrintValue(Number(-410005)).Concat(PrintValue(Number(origin)))
                .Append(Instruction.Create(OpCodes.Dup)).Concat(Print()).ToArray());
        }
        Widen(attempt);

        var choose = spawner.Methods.Single(m => m.Name == "SpawnAnNPC");
        var instructions = choose.Body.Instructions.ToDictionary(i => i.Offset);
        if (instructions[0x0009].Operand is not MethodReference getSettings || getSettings.Name != "GetZombieSettings" ||
            instructions[0x98c6].Operand != instructions[0xaa39] || instructions[0xacda].Operand is not MethodReference eye ||
            eye.Name != "Next")
            throw new InvalidDataException("Unexpected 1.4.5.8 Spawner layout");
        var entry = PrintValue(Number(-410010)).AsEnumerable();
        foreach (var arg in choose.Parameters)
            entry = entry.Concat(PrintValue(Instruction.Create(OpCodes.Ldarg, arg)));
        foreach (var name in new[] {"playerHasStartingHealth", "numberOfActivePlayers", "waterTile",
                                    "surfaceSpawn", "raining", "ZoneGraveyard", "luck"})
        {
            var f = spawner.Fields.Single(f => f.Name == name);
            entry = entry.Append(Instruction.Create(OpCodes.Ldarg_0)).Append(Instruction.Create(OpCodes.Ldfld, f));
            if (name == "luck") entry = entry.Append(Instruction.Create(OpCodes.Conv_I4));
            entry = entry.Concat(Print());
        }
        Before(choose, instructions[0], entry.Concat(Dump()).ToArray());
        var settings = PrintValue(Number(-410011)).AsEnumerable();
        for (int i = 0; i < 4; i++)
            settings = settings.Concat(PrintValue(Instruction.Create(OpCodes.Ldloc, choose.Body.Variables[i])));
        Before(choose, instructions[0x000e], settings.Concat(Dump()).ToArray());
        Before(choose, instructions[0xaa39], PrintValue(Number(-410020)).Concat(Dump()).ToArray());
        foreach (var ret in instructions.Values.Where(i => i.OpCode == OpCodes.Ret).ToArray())
            Before(choose, ret, PrintValue(Number(-410030)).Concat(PrintValue(Number(ret.Offset))).Concat(Dump()).ToArray());
        Widen(choose);

        var spawn = spawner.Methods.Single(m => m.Name == "SpawnNPC" && m.Parameters.Count == 9);
        var start = PrintValue(Number(-410040)).AsEnumerable();
        foreach (var p in spawn.Parameters.Take(4))
            start = start.Concat(PrintValue(Instruction.Create(OpCodes.Ldarg, p)));
        Before(spawn, spawn.Body.Instructions[0], start.Concat(Dump()).ToArray());
        foreach (var ret in spawn.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
            Before(spawn, ret, PrintValue(Number(-410050))
                .Concat(PrintValue(Instruction.Create(OpCodes.Ldloc, spawn.Body.Variables[0])))
                .Concat(Dump()).ToArray());
        Widen(spawn);
        module.Write(args[1]);
    }
}
